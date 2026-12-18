"""Decode the addon's compact research transfers, cast-transfer/1 through /4.

Exact Python port of the add-on's own readers in LootLiquidator/CraftTransfer.lua and
ImportedResults.lua (build 1.0.1-craft-export-test.4). Every format is lossless: the
result is byte-for-byte the JSON text the add-on exported, so validate_craft_export.py
checks it exactly like complete Export pages.

  /1  zlib-base64                 the export JSON, zlib, base64
  /2  craft-columns-zlib-base64   records stored column by column ("LLC2"), zlib, base64
  /3  craft-columns-zlib-u14      LLC2, zlib, 14 bits per CJK character (read only)
  /4  craft-groups-zlib-ascii13   shared JSON subtrees ("LLG4"), zlib, 13 bits per 2 ASCII symbols

Nothing is aggregated or rounded: every number and string keeps its exact JSON token.
"""
from __future__ import annotations

import base64
import binascii
import json
import math
import re
import zlib

MAX_BYTES, MAX_ROWS, MAX_COLUMNS, MAX_CELLS = 33554432, 10000, 4096, 4000000
MAX_DENSE_BYTES, MAX_ASCII_BYTES, MAX_TEXT = 291665, 406250, 500000
MAX_DEPTH = 24

FORMATS = {
    'loot-liquidator.cast-transfer/1': 'zlib-base64',
    'loot-liquidator.cast-transfer/2': 'craft-columns-zlib-base64',
    'loot-liquidator.cast-transfer/3': 'craft-columns-zlib-u14',
    'loot-liquidator.cast-transfer/4': 'craft-groups-zlib-ascii13',
}

# Two printable ASCII symbols carry thirteen bits. Quote, backslash and pipe are excluded.
ASCII_ALPHABET = bytes(c for c in range(33, 127) if c not in (34, 92, 124))
ASCII_DIGITS = {c: i for i, c in enumerate(ASCII_ALPHABET)}

_NUMBER = re.compile(rb'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?')
_WS = b' \t\r\n'
_ESCAPES = b'"\\/bfnrt'


class TransferError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise TransferError(message)


# --- JSON scalar tokens, kept exactly as written ---------------------------------------

def _string_end(text: bytes, pos: int) -> int:
    """Index just past the JSON string token that starts at pos."""
    require(text[pos:pos + 1] == b'"', 'Invalid JSON string')
    pos += 1
    while True:
        require(pos < len(text), 'Unclosed JSON string')
        c = text[pos]
        if c == 0x22:
            return pos + 1
        if c == 0x5C:
            e = text[pos + 1:pos + 2]
            require(e and (e in _ESCAPES or e == b'u'), 'Invalid JSON escape')
            if e == b'u':
                require(re.fullmatch(rb'[0-9A-Fa-f]{4}', text[pos + 2:pos + 6]) is not None, 'Invalid Unicode escape')
                pos += 6
            else:
                pos += 2
        else:
            require(c >= 32, 'Control character in JSON string')
            pos += 1


def _scalar_end(text: bytes, pos: int) -> int:
    if text[pos:pos + 1] == b'"':
        return _string_end(text, pos)
    for literal in (b'true', b'false', b'null'):
        if text.startswith(literal, pos):
            return pos + len(literal)
    m = _NUMBER.match(text, pos)
    require(m is not None and m.end() > pos, 'Invalid JSON number')
    require(math.isfinite(float(m.group())), 'Nonfinite JSON number')
    return m.end()


def _decode_string(token: bytes) -> bytes:
    """A JSON string token's value as UTF-8 bytes (rejects lone surrogates)."""
    try:
        return json.loads(token.decode('utf-8')).encode('utf-8')
    except (ValueError, UnicodeError) as exc:
        raise TransferError('Invalid JSON string: ' + str(exc)) from exc


def require_scalar(token: bytes):
    require(token and _scalar_end(token, 0) == len(token), 'Invalid scalar token')
    if token[:1] == b'"':
        _decode_string(token)


def _array_tokens(text: bytes) -> list[bytes]:
    """Scalar tokens of a JSON array such as ["outputs",1,"itemID"], spelling preserved."""
    def ws(p):
        while p < len(text) and text[p] in _WS:
            p += 1
        return p
    pos = ws(0)
    require(text[pos:pos + 1] == b'[', 'Invalid craft column path')
    pos = ws(pos + 1)
    items = []
    if text[pos:pos + 1] == b']':
        pos += 1
    else:
        while True:
            require(text[pos:pos + 1] not in (b'[', b'{'), 'Invalid craft path segment')
            end = _scalar_end(text, pos)
            items.append(text[pos:end])
            pos = ws(end)
            delimiter = text[pos:pos + 1]
            pos += 1
            if delimiter == b']':
                break
            require(delimiter == b',', 'Malformed JSON array')
            pos = ws(pos)
    require(ws(pos) == len(text), 'Invalid craft column path')
    return items


def _valid_utf8(raw: bytes):
    try:
        raw.decode('utf-8')
    except UnicodeError as exc:
        raise TransferError('Invalid UTF-8 in craft JSON') from exc


# --- byte framing ------------------------------------------------------------------------

def decode_ascii13(text: str, nbytes: int) -> bytes:
    require(isinstance(text, str) and type(nbytes) is int and 0 <= nbytes <= MAX_ASCII_BYTES and
            len(text) <= MAX_TEXT and len(text) % 2 == 0 and len(text) // 2 == math.ceil(nbytes * 8 / 13),
            'Invalid ASCII export length')
    try:
        data = text.encode('ascii')
    except UnicodeError as exc:
        raise TransferError('Invalid ASCII export pair') from exc
    out, buffer, bits = bytearray(), 0, 0
    for i in range(0, len(data), 2):
        a, b = ASCII_DIGITS.get(data[i]), ASCII_DIGITS.get(data[i + 1])
        require(a is not None and b is not None and a * 91 + b <= 8191, 'Invalid ASCII export pair')
        buffer = (buffer << 13) | (a * 91 + b)
        bits += 13
        while bits >= 8 and len(out) < nbytes:
            bits -= 8
            out.append(buffer >> bits)
            buffer &= (1 << bits) - 1
    require(len(out) == nbytes and buffer == 0, 'Damaged ASCII export padding')
    return bytes(out)


def decode_dense(text: str, nbytes: int) -> bytes:
    data = text.encode('utf-8') if isinstance(text, str) else b''
    require(type(nbytes) is int and 0 <= nbytes <= MAX_DENSE_BYTES and len(data) <= MAX_TEXT and
            len(data) % 3 == 0 and len(data) // 3 == math.ceil(nbytes * 8 / 14), 'Invalid dense export length')
    out, buffer, bits = bytearray(), 0, 0
    for i in range(0, len(data), 3):
        a, b, c = data[i:i + 3]
        require(224 <= a <= 239 and 128 <= b <= 191 and 128 <= c <= 191, 'Invalid dense export character')
        code = (a - 224) * 4096 + (b - 128) * 64 + c - 128
        require(19968 <= code <= 36351, 'Invalid dense export alphabet')
        buffer = (buffer << 14) | (code - 19968)
        bits += 14
        while bits >= 8 and len(out) < nbytes:
            bits -= 8
            out.append(buffer >> bits)
            buffer &= (1 << bits) - 1
    require(len(out) == nbytes and buffer == 0, 'Damaged dense export padding')
    return bytes(out)


class _Reader:
    """Minimal LEB128 integers with the add-on's bounds and minimal-encoding rule."""

    def __init__(self, binary: bytes, position: int):
        self.binary, self.pos = binary, position

    def integer(self, maximum=MAX_CELLS, message='Grouped integer exceeds bound'):
        value, mult, count = 0, 1, 0
        while True:
            require(self.pos < len(self.binary), 'Truncated integer')
            byte = self.binary[self.pos]
            self.pos += 1
            count += 1
            value += (byte & 127) * mult
            require(value <= maximum and count <= 5, message)
            if byte < 128:
                require(count == 1 or byte > 0, 'Nonminimal integer')
                return value
            mult *= 128

    def zigzag(self, maximum):
        delta = self.integer(maximum)
        return delta // 2 if delta % 2 == 0 else -(delta + 1) // 2

    def string(self):
        size = self.integer(MAX_BYTES)
        require(size <= len(self.binary) - self.pos, 'Truncated string')
        s = self.binary[self.pos:self.pos + size]
        self.pos += size
        return s


# --- cast-transfer/4: LLG4 shared subtrees ----------------------------------------------

def decode_groups(binary: bytes, expected: int) -> bytes:
    require(isinstance(binary, bytes) and len(binary) <= MAX_BYTES and binary[:4] == b'LLG4', 'Invalid grouped header')
    require(type(expected) is int and 0 < expected <= MAX_BYTES, 'Invalid grouped source length')
    r = _Reader(binary, 4)

    def deltas(count, maximum):
        values, previous = [], 0
        for _ in range(count):
            previous += r.zigzag(maximum * 2)
            require(1 <= previous <= maximum, 'Invalid grouped reference')
            values.append(previous)
        return values

    scalar_count = r.integer(1000000)
    require(scalar_count > 0, 'Missing grouped scalars')
    tokens, names, previous, scalar_bytes = [None], {}, b'', 0
    for _ in range(scalar_count):
        prefix = r.integer(len(previous))
        size = r.integer(MAX_BYTES)
        require(size <= len(binary) - r.pos, 'Truncated grouped scalar')
        token = previous[:prefix] + binary[r.pos:r.pos + size]
        r.pos += size
        scalar_bytes += len(token)
        require(scalar_bytes <= expected and previous < token, 'Invalid grouped scalar dictionary')
        require_scalar(token)
        tokens.append(token)
        previous = token

    layout_count = r.integer(1000000)
    require(layout_count > 0, 'Missing grouped object layouts')
    layouts, cells, previous_layout = [], 0, None
    for _ in range(layout_count):
        count = r.integer(MAX_CELLS)
        cells += count
        require(cells <= MAX_CELLS, 'Grouped layouts exceed complexity bound')
        keys = deltas(count, scalar_count)
        seen = set()
        for key in keys:
            token = tokens[key]
            require(token[:1] == b'"', 'Grouped object key is not a string')
            name = _decode_string(token)
            require(name not in seen, 'Duplicate grouped object key')
            seen.add(name)
            names[key] = name
        require(previous_layout is None or previous_layout < keys, 'Duplicate or unsorted grouped layouts')
        previous_layout = keys
        layouts.append(keys)

    container_count = r.integer(1000000)
    total = scalar_count + container_count
    require(container_count > 0 and total <= 1000000, 'Too many or missing grouped nodes')
    require(container_count * 2 + scalar_bytes <= expected, 'Grouped nodes exceed possible source size')
    root = r.integer(total)
    require(root > scalar_count, 'Invalid grouped root')
    group_count = r.integer(container_count)
    require(group_count > 0, 'Missing grouped containers')

    # nodes[id] = (kind, keys, values); kind 0 = array, 1 = object. Scalars are ids 1..scalar_count.
    kinds, node_keys, node_values = {}, {}, {}
    next_id, previous_kind, previous_group = scalar_count, -1, -1
    for _ in range(group_count):
        kind = r.integer(1)
        layout = r.integer(MAX_CELLS if kind == 0 else layout_count)
        require(kind == 0 or layout > 0, 'Missing grouped object layout')
        require(kind > previous_kind or (kind == previous_kind and layout > previous_group),
                'Duplicate or unsorted grouped container groups')
        previous_kind, previous_group = kind, layout
        width = layout if kind == 0 else len(layouts[layout - 1])
        count = r.integer(container_count)
        require(count > 0 and next_id + count <= total, 'Invalid grouped instance count')
        require(width > 0 or count == 1, 'Duplicate empty grouped containers')
        cells += count * width
        require(cells <= MAX_CELLS, 'Grouped references exceed complexity bound')
        rows = range(next_id + 1, next_id + count + 1)
        for nid in rows:
            kinds[nid], node_keys[nid], node_values[nid] = kind, (layouts[layout - 1] if kind == 1 else None), []
        for _column in range(width):
            mode = r.integer(1)
            if mode == 1:
                size = r.integer(count)
                require(size > 0, 'Empty grouped reference dictionary')
                dictionary = deltas(size, total)
                cells += size
                require(cells <= MAX_CELLS, 'Grouped dictionary exceeds complexity bound')
                require(all(dictionary[i] > dictionary[i - 1] for i in range(1, len(dictionary))),
                        'Unsorted grouped references')
                values = [dictionary[v - 1] for v in deltas(count, size)]
            else:
                values = deltas(count, total)
            for nid, value in zip(rows, values):
                node_values[nid].append(value)
        next_id += count
    require(next_id == total and r.pos == len(binary), 'Grouped node count or trailing data mismatch')

    sizes, heights, visiting = {}, {}, set()

    def measure(nid, level=0):
        require(level <= MAX_DEPTH, 'Grouped graph exceeds depth limit')
        if nid <= scalar_count:
            return len(tokens[nid]), 0
        if nid in sizes:
            return sizes[nid], heights[nid]
        require(nid not in visiting, 'Cyclic grouped export')
        visiting.add(nid)
        size, height = 2, 0
        for i, child in enumerate(node_values[nid]):
            child_size, child_height = measure(child, level + 1)
            size += child_size + (1 if i else 0)
            height = max(height, child_height + 1)
            if kinds[nid] == 1:
                size += len(tokens[node_keys[nid][i]]) + 1
            require(size <= expected and height <= MAX_DEPTH, 'Grouped expansion exceeds bound')
        visiting.discard(nid)
        sizes[nid], heights[nid] = size, height
        return size, height

    for nid in range(1, total + 1):
        measure(nid)
    require(kinds.get(root) == 1 and sizes[root] == expected, 'Invalid grouped expanded length')
    records = [node_values[root][i] for i, key in enumerate(node_keys[root]) if names.get(key) == b'records']
    require(records and kinds.get(records[0]) == 0 and len(node_values[records[0]]) <= MAX_ROWS,
            'Invalid grouped record array')

    out, visits = [], [0]

    def render(nid):
        visits[0] += 1
        require(visits[0] <= MAX_CELLS, 'Grouped expanded references exceed bound')
        if nid <= scalar_count:
            out.append(tokens[nid])
            return
        obj = kinds[nid] == 1
        out.append(b'{' if obj else b'[')
        for i, child in enumerate(node_values[nid]):
            if i:
                out.append(b',')
            if obj:
                out.append(tokens[node_keys[nid][i]])
                out.append(b':')
            render(child)
        out.append(b'}' if obj else b']')

    render(root)
    raw = b''.join(out)
    require(len(raw) == expected, 'Invalid grouped expanded length')
    _valid_utf8(raw)
    return raw


# --- cast-transfer/2 and /3: LLC2 columns -----------------------------------------------

def decode_columns(binary: bytes, expected: int) -> bytes:
    require(isinstance(binary, bytes) and len(binary) <= MAX_BYTES and binary[:4] == b'LLC2', 'Invalid craft column header')
    require(type(expected) is int and 0 < expected <= MAX_BYTES, 'Invalid expanded craft length')
    r = _Reader(binary, 4)

    def integer(maximum=MAX_BYTES):
        return r.integer(maximum, 'Craft column integer exceeds limit')

    def front(previous):
        prefix = integer(len(previous))
        suffix = r.string()
        require(prefix + len(suffix) <= MAX_BYTES, 'Expanded craft string exceeds limit')
        return previous[:prefix] + suffix

    prefix, suffix = r.string(), r.string()
    require(len(prefix) + len(suffix) + 2 <= expected, 'Invalid craft metadata length')
    rows, count = integer(MAX_ROWS), integer(MAX_COLUMNS)
    require(rows * count <= MAX_CELLS and ((rows == 0 and count == 0) or (rows > 0 and count > 0)),
            'Invalid craft column dimensions')

    def new_node(key=None, key_token=None, is_index=False):
        return {'children': {}, 'key': key, 'keyToken': key_token, 'isIndex': is_index}

    schema, nodes, previous, path_bytes = new_node(), [], b'', 0
    for column in range(count):
        path = front(previous)
        require(previous < path, 'Duplicate or unsorted craft column path')
        previous = path
        path_bytes += len(path)
        require(path_bytes <= MAX_BYTES, 'Craft paths exceed size limit')
        parts = _array_tokens(path)
        require(len(parts) <= MAX_DEPTH, 'Invalid craft column path')
        node = schema
        for token in parts:
            if token[:1] == b'"':
                key, is_index = _decode_string(token), False
            else:
                require(re.fullmatch(rb'[1-9][0-9]*', token) is not None and int(token) <= MAX_BYTES,
                        'Invalid craft array index')
                key, is_index = int(token), True
            child = node['children'].get(key)
            if child is None:
                child = node['children'][key] = new_node(key, token, is_index)
            require(child['keyToken'] == token, 'Conflicting craft path spelling')
            node = child
        require('column' not in node, 'Duplicate craft column path')
        node['column'] = column
        nodes.append(node)

    dict_bytes = 0
    for node in nodes:
        size = integer(rows)
        require(size > 0, 'Empty craft value dictionary')
        node['values'], node['refs'], previous = [], [], b''
        for _ in range(size):
            token = front(previous)
            require(previous < token, 'Duplicate or unsorted craft dictionary value')
            previous = token
            dict_bytes += len(token)
            require(dict_bytes <= expected, 'Craft dictionary expansion exceeds limit')
            if token not in (b'{', b'['):
                require_scalar(token)
            node['values'].append(token)
        ref = 0
        for _ in range(rows):
            ref += r.zigzag(2 * size)
            require(0 <= ref <= size, 'Invalid craft dictionary reference')
            node['refs'].append(ref)
    require(r.pos == len(binary), 'Trailing craft column data')

    def prepare(node):
        require('column' in node, 'Missing craft container column')
        node['ordered'] = sorted(node['children'].values(),
                                 key=lambda c: (0, c['key'], b'') if c['isIndex'] else (1, 0, c['key']))
        for child in node['ordered']:
            prepare(child)

    if rows > 0:
        prepare(schema)
    else:
        schema['ordered'] = []

    def render(node, row):
        ref = node['refs'][row] if 'refs' in node else 0
        token = node['values'][ref - 1] if ref > 0 else None
        out, children, total = [], 0, 0
        for child in node['ordered']:
            raw = render(child, row)
            if raw is not None:
                require((token == b'{' and not child['isIndex']) or (token == b'[' and child['isIndex']),
                        'Orphan or mismatched craft container')
                children += 1
                if token == b'[':
                    require(child['key'] == children, 'Sparse craft array')
                member = child['keyToken'] + b':' + raw if token == b'{' else raw
                total += len(member) + 1
                require(total <= expected, 'Craft row expansion exceeds limit')
                out.append(member)
        if token == b'{':
            return b'{' + b','.join(out) + b'}'
        if token == b'[':
            return b'[' + b','.join(out) + b']'
        require(children == 0, 'Scalar craft value has children')
        return token

    out, size = [prefix, b'['], len(prefix) + len(suffix) + 2
    for row in range(rows):
        ref = schema['refs'][row] if 'refs' in schema else 0
        require(ref > 0 and schema['values'][ref - 1] == b'{', 'Craft record must be an object')
        raw = render(schema, row)
        size += len(raw) + (1 if row else 0)
        require(size <= expected, 'Craft export expansion exceeds limit')
        if row:
            out.append(b',')
        out.append(raw)
    out += [b']', suffix]
    require(size == expected, 'Craft expanded length mismatch')
    raw = b''.join(out)
    _valid_utf8(raw)
    return raw


# --- the transfer wrapper ----------------------------------------------------------------

def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _inflate(compressed: bytes, size: int) -> bytes:
    try:
        decoder = zlib.decompressobj()
        raw = decoder.decompress(compressed, size + 1)
    except zlib.error as exc:
        raise TransferError('Damaged compact export: ' + str(exc)) from exc
    require(len(raw) == size and decoder.eof and not decoder.unconsumed_tail and not decoder.unused_data,
            'Damaged compact export length or trailing data')
    return raw


def is_transfer(page) -> bool:
    return isinstance(page, dict) and page.get('schemaVersion') in FORMATS


def unpack_raw(page) -> bytes:
    """The exact export JSON bytes carried by a cast-transfer/1-4 document."""
    require(is_transfer(page), 'Not a compact export')
    version = page['schemaVersion']
    groups, dense = version.endswith('/4'), version.endswith('/3')
    columns = dense or version.endswith('/2')
    require(page.get('encoding') == FORMATS[version], 'Unsupported compact export encoding')
    require(_integer(page.get('uncompressedBytes'), 1, MAX_BYTES if (columns or groups) else 16777216),
            'Invalid compact export length')
    if columns:
        require(_integer(page.get('columnBytes'), 1, MAX_BYTES), 'Invalid compact column length')
    if dense:
        require(_integer(page.get('compressedBytes'), 1, MAX_DENSE_BYTES), 'Invalid compact export length')
    if groups:
        require(_integer(page.get('groupBytes'), 1, MAX_BYTES) and
                _integer(page.get('compressedBytes'), 1, MAX_ASCII_BYTES), 'Invalid compact export length')
    payload = page.get('payload')
    require(isinstance(payload, str) and len(payload) <= MAX_TEXT, 'Invalid compact export payload')
    if groups:
        compressed = decode_ascii13(payload, page['compressedBytes'])
    elif dense:
        compressed = decode_dense(payload, page['compressedBytes'])
    else:
        try:
            compressed = base64.b64decode(payload, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise TransferError('Damaged compact export: ' + str(exc)) from exc
    inner = page['groupBytes'] if groups else page['columnBytes'] if columns else page['uncompressedBytes']
    raw = _inflate(compressed, inner)
    if groups:
        raw = decode_groups(raw, page['uncompressedBytes'])
    elif columns:
        raw = decode_columns(raw, page['uncompressedBytes'])
    return raw
