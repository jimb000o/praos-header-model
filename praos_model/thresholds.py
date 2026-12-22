"""Stake below 100%: the leader comparison of check 7 on Amaru's threshold rows.

Usage: python3 -m praos_model.thresholds <leader-thresholds.tsv> <output directory>

The file has 16 rows for f = 1/20: four stake fractions, and for each the leader values
0, the largest value that still wins, the next value, and 2^256 - 1. Its first line
says the rows were computed with the Haskell libraries non-integral, cardano-protocol
and cardano-ledger-core. Each row also prints the node's intermediate fixed-point
numbers, so the comparison is not only on the final answer.

Two modes are run and reported side by side:
- exact: `checks.entitled_to_lead`, the inequality p < 1 - (1 - f)^s as written;
- node:  `node_arith.check_leader`, the same inequality in the node's arithmetic.
"""
import collections
import json
import sys
from decimal import Decimal, getcontext
from fractions import Fraction

from . import checks, node_arith

COLUMNS = ("stake_numerator", "stake_denominator", "certified_natural", "eligible", "sigma_raw",
           "log_raw", "reciprocal_raw", "exponent_raw", "ordering", "iterations")
RANGE = 2 ** 256
F = Fraction(1, 20)


def exact_boundary(sigma):
    """The largest leader value that wins under the exact inequality."""
    getcontext().prec = 140
    one_minus_f = Decimal(F.denominator - F.numerator) / Decimal(F.denominator)
    s = Decimal(sigma.numerator) / Decimal(sigma.denominator)
    threshold = Decimal(RANGE) * (1 - (s * one_minus_f.ln()).exp())
    guess = int(threshold)
    for candidate in (guess + 1, guess, guess - 1, guess - 2):
        if checks.entitled_to_lead(candidate, 256, F, sigma) and \
                not checks.entitled_to_lead(candidate + 1, 256, F, sigma):
            return candidate
    raise AssertionError("no exact boundary found")


def main(path, outdir):
    header, rows = None, []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("#"):
            header = line
        elif line.strip():
            rows.append(dict(zip(COLUMNS, line.split("\t"))))
    if "f=1/20" not in (header or ""):
        raise SystemExit("the file does not state f=1/20")
    if not all(name in header for name in COLUMNS):
        raise SystemExit("the file does not have the expected columns")

    out, node_ok, exact_ok, intermediate_ok = [], 0, 0, 0
    for index, row in enumerate(rows):
        sigma = Fraction(int(row["stake_numerator"]), int(row["stake_denominator"]))
        nat = int(row["certified_natural"])
        want = {"true": True, "false": False}[row["eligible"]]
        node = node_arith.check_leader(nat, RANGE, sigma, F)
        exact = checks.entitled_to_lead(nat, 256, F, sigma)
        same = {name: node[name] == int(row[name])
                for name in ("sigma_raw", "log_raw", "reciprocal_raw", "exponent_raw", "iterations")}
        same["ordering"] = node["ordering"] == row["ordering"]
        node_ok += node["eligible"] == want
        exact_ok += exact == want
        intermediate_ok += all(same.values())
        out.append({
            "row": index + 1,
            "stake": f"{sigma.numerator}/{sigma.denominator}",
            "leader_value": str(nat),
            "file_says": want,
            "node_mode": node["eligible"],
            "exact_mode": exact,
            "intermediate_values_equal": same,
        })

    # How far apart are the two modes? Per stake fraction: the largest winning value in
    # each mode, and the size of the gap as a share of all 2^256 values.
    getcontext().prec = 80
    exact_ln = (Decimal(19) / Decimal(20)).ln()
    node_ln = Decimal(node_arith.active_slot_log(F)) / Decimal(10) ** 34
    rel_err = abs((node_ln - exact_ln) / exact_ln)
    gaps = collections.OrderedDict()
    for sigma_text in dict.fromkeys(r["stake"] for r in out):
        num, den = map(int, sigma_text.split("/"))
        sigma = Fraction(num, den)
        winners = [int(r["leader_value"]) for r in out if r["stake"] == sigma_text and r["file_says"]]
        node_boundary = max(winners)
        assert node_arith.check_leader(node_boundary, RANGE, sigma, F)["eligible"]
        assert not node_arith.check_leader(node_boundary + 1, RANGE, sigma, F)["eligible"]
        exact = exact_boundary(sigma)
        getcontext().prec = 80
        s_dec = Decimal(num) / Decimal(den)
        gaps[sigma_text] = {
            "largest winning value, node mode": str(node_boundary),
            "largest winning value, exact mode": str(exact),
            "values where the two modes differ": str(node_boundary - exact),
            "as a share of all values": "%.2e" % (Fraction(node_boundary - exact, RANGE)),
            # d/dc of 1 - exp(s*c) at c = ln(1 - f), times the error of the node's logarithm
            "share that the logarithm's error alone would explain": "%.2e" % (
                s_dec * abs(exact_ln) * (s_dec * exact_ln).exp() * rel_err),
        }

    summary = collections.OrderedDict()
    summary["file header"] = header
    summary["rows"] = len(rows)
    summary["exact mode agrees with the file"] = exact_ok
    summary["node mode agrees with the file"] = node_ok
    summary["node mode: all six intermediate values equal the file's"] = intermediate_ok
    summary["rows where exact mode differs"] = [r["row"] for r in out if r["exact_mode"] != r["file_says"]]
    summary["ln(0.95), exact to 60 digits"] = str(exact_ln)[:63]
    summary["ln(0.95), node (34 digits)"] = str(node_ln)
    summary["relative difference"] = "%.2e" % ((node_ln - exact_ln) / exact_ln)
    summary["boundaries"] = gaps

    json.dump({"summary": summary, "rows": out}, open(f"{outdir}/thresholds.json", "w"), indent=1)
    lines = ["| Row | Stake | Leader value | File | Node mode | Exact mode |", "|---|---|---|---|---|---|"]
    for r in out:
        value = r["leader_value"] if len(r["leader_value"]) < 24 else \
            r["leader_value"][:10] + "..." + r["leader_value"][-6:]
        lines.append("| %d | %s | %s | %s | %s | %s |" % (
            r["row"], r["stake"], value, r["file_says"], r["node_mode"],
            r["exact_mode"] if r["exact_mode"] == r["file_says"] else f"**{r['exact_mode']}**"))
    open(f"{outdir}/thresholds.md", "w").write("\n".join(lines) + "\n")
    print(json.dumps(summary, indent=1))
    return 0 if node_ok == len(rows) and intermediate_ok == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
