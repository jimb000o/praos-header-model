"""Arithmetic on the Ed25519 curve, written from RFC 8032, section 5.1.

Used only by the VRF. Plain signatures use the `cryptography` library.
Not constant time: this is a model, not production code.
"""

P = 2**255 - 19
L = 2**252 + 27742317777372353535851937790883648493  # order of the base point
D = (-121665 * pow(121666, -1, P)) % P
SQRT_M1 = pow(2, (P - 1) // 4, P)
A_MONT = 486662  # Montgomery coefficient of Curve25519, used by Elligator2


def inv(x):
    return pow(x, P - 2, P)


def recover_x(y, sign):
    """RFC 8032, 5.1.3. Returns None if y is not the y-coordinate of a point."""
    if y >= P:
        return None
    x2 = (y * y - 1) * inv(D * y * y + 1) % P
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (P + 3) // 8, P)
    if (x * x - x2) % P != 0:
        x = x * SQRT_M1 % P
    if (x * x - x2) % P != 0:
        return None
    if (x & 1) != sign:
        x = P - x
    return x


# Points are kept in extended coordinates (X, Y, Z, T) with x = X/Z, y = Y/Z, xy = T/Z.
def point_from_affine(x, y):
    return (x, y, 1, x * y % P)


BY = 4 * inv(5) % P
BX = recover_x(BY, 0)
B = point_from_affine(BX, BY)
IDENTITY = (0, 1, 1, 0)


def add(p, q):
    x1, y1, z1, t1 = p
    x2, y2, z2, t2 = q
    a = (y1 - x1) * (y2 - x2) % P
    b = (y1 + x1) * (y2 + x2) % P
    c = t1 * 2 * D * t2 % P
    d = z1 * 2 * z2 % P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % P, g * h % P, f * g % P, e * h % P)


def neg(p):
    x, y, z, t = p
    return ((-x) % P, y, z, (-t) % P)


def mul(k, p):
    q = IDENTITY
    while k > 0:
        if k & 1:
            q = add(q, p)
        p = add(p, p)
        k >>= 1
    return q


def equal(p, q):
    x1, y1, z1, _ = p
    x2, y2, z2, _ = q
    return (x1 * z2 - x2 * z1) % P == 0 and (y1 * z2 - y2 * z1) % P == 0


def encode(p):
    x, y, z, _ = p
    zi = inv(z)
    x, y = x * zi % P, y * zi % P
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def decode(s):
    """RFC 8032, 5.1.3. Returns None if the 32 bytes do not encode a point."""
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = recover_x(y, sign)
    if x is None:
        return None
    return point_from_affine(x, y)


def legendre(a):
    """1 if a is a non-zero square mod P, -1 if it is not, 0 if a is 0."""
    r = pow(a % P, (P - 1) // 2, P)
    return -1 if r == P - 1 else r
