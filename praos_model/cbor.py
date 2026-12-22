"""Minimal CBOR reader (RFC 8949) that keeps the byte span of every item.

Only what a block header needs: unsigned integers, byte strings, text strings,
arrays (definite and indefinite length) and null.
"""


class CborError(Exception):
    pass


class Item:
    """A decoded item with the position of its encoding in the input."""

    __slots__ = ("kind", "value", "start", "end")

    def __init__(self, kind, value, start, end):
        self.kind, self.value, self.start, self.end = kind, value, start, end

    def __repr__(self):
        return f"Item({self.kind}, {self.value!r}, {self.start}:{self.end})"


def _head(data, pos):
    if pos >= len(data):
        raise CborError("unexpected end of input")
    first = data[pos]
    major, info = first >> 5, first & 0x1F
    pos += 1
    if info < 24:
        return major, info, pos
    if info in (24, 25, 26, 27):
        size = 1 << (info - 24)
        if pos + size > len(data):
            raise CborError("unexpected end of input in head")
        return major, int.from_bytes(data[pos:pos + size], "big"), pos + size
    if info == 31:
        return major, None, pos  # indefinite length
    raise CborError(f"reserved additional information {info}")


def decode_item(data, pos=0):
    start = pos
    major, arg, pos = _head(data, pos)
    if major == 0:
        if arg is None:
            raise CborError("indefinite unsigned integer")
        return Item("uint", arg, start, pos)
    if major in (2, 3):
        if arg is None:
            raise CborError("indefinite-length strings are not supported by this reader")
        if pos + arg > len(data):
            raise CborError("string runs past the end of input")
        raw = bytes(data[pos:pos + arg])
        return Item("bytes" if major == 2 else "text", raw, start, pos + arg)
    if major == 4:
        items = []
        if arg is None:
            while True:
                if pos >= len(data):
                    raise CborError("unterminated indefinite array")
                if data[pos] == 0xFF:
                    pos += 1
                    break
                item = decode_item(data, pos)
                items.append(item)
                pos = item.end
        else:
            for _ in range(arg):
                item = decode_item(data, pos)
                items.append(item)
                pos = item.end
        return Item("array", items, start, pos)
    if major == 7 and arg == 22:
        return Item("null", None, start, pos)
    raise CborError(f"unsupported CBOR major type {major}")


def decode(data):
    item = decode_item(data, 0)
    if item.end != len(data):
        raise CborError("trailing bytes after the top-level item")
    return item
