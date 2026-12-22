"""The leader comparison of check 7 in the node's own arithmetic.

`checks.entitled_to_lead` decides `p < 1 - (1 - f)^sigma` exactly. The Haskell node does
not: it works in decimal fixed point with 34 digits after the point, and its logarithm
stops when two steps differ by less than 1e-24. At the boundary the two can disagree.

This module is a new implementation in Python, written after reading these files of
IntersectMBO/cardano-ledger at commit 03f4706 (Apache-2.0). No code was copied.
- libs/non-integral/src/Cardano/Ledger/NonIntegral.hs: `ln'`, `exp'`, `taylorExpCmp`, `eps`
- libs/cardano-ledger-core/src/Cardano/Ledger/BaseTypes.hs: `E34`, `fpPrecision`,
  `mkActiveSlotCoeff`, `activeSlotLog`
- libs/cardano-protocol/src/Cardano/Protocol/TPraos/BlockHeader.hs: `checkLeaderNatValue`

A number is held as a Python integer `raw`, meaning `raw / 10^34`. The rounding is the
one of Haskell's `Data.Fixed`: products and quotients are rounded down, towards minus
infinity (ghc/ghc, branch ghc-9.6, libraries/base/Data/Fixed.hs, lines 166 to 183; a
branch, not a pinned commit; which compiler the node is built with was not checked).
Amaru's `leader-thresholds.tsv` prints the node's intermediate raw values, so
`thresholds.py` tests this rounding on every row, not only the final answer.
"""
from fractions import Fraction

RES = 10 ** 34
ONE = RES


def mul(a, b):
    return (a * b) // RES


def div(a, b):
    return (a * RES) // b


def from_int(i):
    return i * RES


def from_rational(r):
    r = Fraction(r)
    return (r.numerator * RES) // r.denominator


def ceiling(a):
    return -((-a) // RES)


EPS = div(ONE, from_int(10 ** 24))      # 1 / 10^24


# ----------------------------------------------------------------- powers


def _ipow_pos(x, n):
    if n == 0:
        return ONE
    d, m = divmod(n, 2)
    if m == 0:
        y = _ipow_pos(x, d)
        return mul(y, y)
    return mul(x, _ipow_pos(x, n - 1))


def ipow(x, n):
    if n < 0:
        return div(ONE, _ipow_pos(x, -n))
    return _ipow_pos(x, n)


# ----------------------------------------------------------------- exponential


def _taylor_exp(max_n, x):
    n, last, acc, divisor = 1, ONE, ONE, ONE
    while True:
        if n == max_n:
            return acc
        nxt = div(mul(last, x), divisor)
        if abs(nxt) < EPS:
            return acc
        n, last, acc, divisor = n + 1, nxt, acc + nxt, divisor + ONE


def exp(x):
    if x < 0:
        return div(ONE, exp(-x))
    n = ceiling(x)
    scaled = div(x, from_int(n))
    return ipow(_taylor_exp(1000, scaled), n)


_EXP1 = None


def exp1():
    global _EXP1
    if _EXP1 is None:
        _EXP1 = exp(ONE)
    return _EXP1


# ----------------------------------------------------------------- logarithm


def _find_e(e, x):
    """The integer n with e^n <= x < e^(n+1), found by doubling and then halving bounds."""
    lower, upper, lo, hi = div(ONE, e), e, -1, 1
    while not (lower <= x <= upper):
        lower, upper, lo, hi = mul(lower, lower), mul(upper, upper), 2 * lo, 2 * hi
    while lo + 1 != hi:
        mid = lo + (hi - lo) // 2
        if x < ipow(e, mid):
            hi = mid
        else:
            lo = mid
    return lo


def _ln_continued_fraction(max_n, x):
    """ln(1 + x) for x >= 0 as a continued fraction, stopped at max_n steps or when two
    successive values differ by less than EPS."""
    if x < 0:
        raise ValueError("x is not inside the domain [0, ..)")

    def numerators():
        yield x
        k = ONE
        while True:
            term = mul(mul(k, k), x)
            yield term
            yield term
            k += ONE

    a_prev2, b_prev2, a_prev1, b_prev1 = ONE, 0, 0, ONE
    n, last, bn = 0, None, ONE
    for an in numerators():
        a_n = mul(bn, a_prev1) + mul(an, a_prev2)
        b_n = mul(bn, b_prev1) + mul(an, b_prev2)
        value = div(a_n, b_n)
        if n == max_n:
            return value
        if last is not None and abs(last - value) < EPS:
            return value
        n, last, bn = n + 1, value, bn + ONE
        a_prev2, b_prev2, a_prev1, b_prev1 = a_prev1, b_prev1, a_n, b_n


def ln(x):
    if x <= 0:
        raise ValueError("not in the domain of ln")
    n = _find_e(exp1(), x)
    rest = div(x, ipow(exp1(), n)) - ONE
    return from_int(n) + _ln_continued_fraction(1000, rest)


# ----------------------------------------------------------------- the leader comparison


def active_slot_log(f):
    """The stored integer: floor(10^34 * ln(1 - f)), with ln as above. 0 if f = 1."""
    f = Fraction(f)
    if f == 1:
        return 0
    fp_precision = from_int(10 ** 34)
    return mul(fp_precision, ln(ONE - from_rational(f))) // RES


def _taylor_exp_cmp(bound_x, cmp, x):
    """Compare `cmp` with exp(x), term by term, stopping as soon as the error bound decides."""
    max_n, n, err, acc, divisor = 1000, 0, x, ONE, ONE
    while True:
        if n == max_n:
            return "MaxReached", n
        divisor = divisor + ONE
        acc = acc + err
        err = div(mul(err, x), divisor)
        error_term = abs(mul(err, bound_x))
        if cmp >= acc + error_term:
            return "ABOVE", n + 1
        if cmp < acc - error_term:
            return "BELOW", n + 1
        n += 1


def check_leader(cert_nat, cert_nat_max, sigma, f):
    """The node's answer, with its intermediate values.

    Returns a dict: eligible, sigma_raw, log_raw, reciprocal_raw, exponent_raw, ordering,
    iterations. For f = 1 only `eligible` (True) is set, as the node does not compute.
    """
    f = Fraction(f)
    if f == 1:
        return {"eligible": True}
    log_raw = active_slot_log(f)
    c = div(from_int(log_raw), from_int(10 ** 34))
    remaining = cert_nat_max - cert_nat
    if remaining != 0:
        reciprocal = from_rational(Fraction(cert_nat_max, remaining))
    else:
        reciprocal = from_int(cert_nat_max)
    sigma_raw = from_rational(sigma)
    exponent = -mul(sigma_raw, c)
    ordering, iterations = _taylor_exp_cmp(from_int(3), reciprocal, exponent)
    return {
        "eligible": ordering == "BELOW",
        "sigma_raw": sigma_raw,
        "log_raw": log_raw,
        "reciprocal_raw": reciprocal,
        "exponent_raw": exponent,
        "ordering": ordering,
        "iterations": iterations,
    }
