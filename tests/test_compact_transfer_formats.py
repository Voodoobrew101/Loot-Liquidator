"""cast-transfer/2, /3 and /4 decode to exactly the add-on's exported JSON.

The fixtures were written by the add-on's own encoders (LootLiquidator/CraftTransfer.lua,
build 1.0.1-craft-export-test.4, run under Lua 5.1) from the committed 20-cast export page
research/integration/measured-captures/2026-11-07-pr49-20-cast-check/export-page-1.json,
with standard zlib in place of the client's C_EncodingUtil.CompressString.
Community issue #97 (a 2,006-cast cast-transfer/4 export) was held because only /1 was read.
"""
import copy
import hashlib
import json
import math
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import craft_transfer  # noqa: E402
import community_research  # noqa: E402
import validate_craft_export as validator  # noqa: E402

SOURCE = ROOT / 'research/integration/measured-captures/2026-11-07-pr49-20-cast-check/export-page-1.json'
FIXTURES = ROOT / 'tests/fixtures/compact-transfer'


def fixture(version):
    return json.loads((FIXTURES / f'pr49-20-cast-check.transfer-{version}.json').read_text(encoding='utf-8'))


def encode_ascii13(data):
    """Inverse of decode_ascii13, mirroring LL.EncodeCraftASCII."""
    out, buffer, bits = [], 0, 0
    alphabet = craft_transfer.ASCII_ALPHABET.decode('ascii')
    for byte in data:
        buffer, bits = (buffer << 8) | byte, bits + 8
        if bits >= 13:
            bits -= 13
            value, buffer = buffer >> bits, buffer & ((1 << bits) - 1)
            out += [alphabet[value // 91], alphabet[value % 91]]
    if bits:
        value = buffer << (13 - bits)
        out += [alphabet[value // 91], alphabet[value % 91]]
    return ''.join(out)


def repack_groups(page, groups):
    page = dict(page)
    compressed = zlib.compress(groups, 9)
    page.update(groupBytes=len(groups), compressedBytes=len(compressed), payload=encode_ascii13(compressed))
    return page


class CompactTransferFormatTests(unittest.TestCase):
    source = SOURCE.read_bytes()

    def test_every_compact_version_returns_the_exact_export_bytes(self):
        for version in ('v2', 'v3', 'v4'):
            with self.subTest(version=version):
                raw = craft_transfer.unpack_raw(fixture(version))
                self.assertEqual(hashlib.sha256(raw).hexdigest(), hashlib.sha256(self.source).hexdigest())
                self.assertEqual(validator.unpack_transfer(fixture(version)), json.loads(self.source))

    def test_v4_passes_the_canonical_community_intake(self):
        sources = community_research.load_pages([FIXTURES / 'pr49-20-cast-check.transfer-v4.json'])
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0][1], json.loads(self.source))

    def test_ascii13_framing_matches_the_add_on(self):
        data = bytes(range(256)) * 3 + b'tail'
        text = encode_ascii13(data)
        self.assertEqual(len(text), 2 * math.ceil(len(data) * 8 / 13))
        self.assertFalse(set(text) & set('"\\| '))
        self.assertEqual(craft_transfer.decode_ascii13(text, len(data)), data)

    def test_damaged_or_mislabelled_transfers_are_refused(self):
        good = fixture('v4')
        page = craft_transfer.unpack_raw(good)
        groups = zlib.decompress(craft_transfer.decode_ascii13(good['payload'], good['compressedBytes']))
        flipped = dict(good, payload=good['payload'][:40] + ('A' if good['payload'][40] != 'A' else 'B') + good['payload'][41:])
        cases = {
            'changed payload symbol': flipped,
            'forbidden symbol': dict(good, payload='|' + good['payload'][1:]),
            'truncated payload': dict(good, payload=good['payload'][:-2]),
            'wrong expanded size': dict(good, uncompressedBytes=good['uncompressedBytes'] + 1),
            'wrong group size': dict(good, groupBytes=good['groupBytes'] - 1),
            'wrong encoding label': dict(good, encoding='craft-columns-zlib-base64'),
            'trailing grouped byte': repack_groups(good, groups + b'\x00'),
            'bad grouped header': repack_groups(good, b'LLG3' + groups[4:]),
        }
        for name, bad in cases.items():
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    validator.unpack_transfer(bad)
        self.assertEqual(page, self.source)  # the untouched fixture still decodes

    def test_columns_reject_trailing_data_and_wrong_lengths(self):
        good = fixture('v2')
        for bad in (dict(good, uncompressedBytes=good['uncompressedBytes'] - 1),
                    dict(good, columnBytes=good['columnBytes'] + 1),
                    dict(good, payload=good['payload'][:-4])):
            with self.assertRaises(ValueError):
                validator.unpack_transfer(bad)

    def test_inner_data_must_still_be_a_research_cast_log(self):
        text = json.dumps({'schemaVersion': 'something-else', 'records': []}, separators=(',', ':')).encode()
        groups = b'LLG4'  # minimal hand-built groups document for the text above
        tokens = sorted({b'"records"', b'"schemaVersion"', b'"something-else"'})
        body = [len(tokens)]
        previous = b''
        for token in tokens:
            prefix = len(next((previous[:i] for i in range(min(len(previous), len(token)), -1, -1)
                               if previous[:i] == token[:i]), b''))
            body += [prefix, len(token) - prefix]
            body.append(token[prefix:])
            previous = token
        def varint(n):
            out = bytearray()
            while True:
                byte, n = n & 127, n >> 7
                out.append(byte | (128 if n else 0))
                if not n:
                    return bytes(out)
        def zigzag(values):
            out, prev = b'', 0
            for v in values:
                d = v - prev
                out += varint(2 * d if d >= 0 else -2 * d - 1)
                prev = v
            return out
        ids = {t: i + 1 for i, t in enumerate(tokens)}
        blob = bytearray(groups)
        for part in body:
            blob += part if isinstance(part, bytes) else varint(part)
        layout = [ids[b'"schemaVersion"'], ids[b'"records"']]
        blob += varint(1) + varint(2) + zigzag(layout)          # one object layout
        blob += varint(2) + varint(5)                           # two containers; root is id 5
        blob += varint(2)                                       # two container groups
        blob += varint(0) + varint(0) + varint(1)               # one empty array (id 4)
        blob += varint(1) + varint(1) + varint(1)               # one object of layout 1 (id 5)
        blob += varint(0) + zigzag([ids[b'"something-else"']])
        blob += varint(0) + zigzag([4])
        self.assertEqual(craft_transfer.decode_groups(bytes(blob), len(text)), text)
        page = repack_groups(dict(fixture('v4'), uncompressedBytes=len(text)), bytes(blob))
        with self.assertRaisesRegex(ValueError, 'Invalid compact research data'):
            validator.unpack_transfer(page)


if __name__ == '__main__':
    unittest.main()
