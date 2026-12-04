import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.error import URLError

from preserve_ict2 import URLS, preserve


def snapshot(updated, schema="traderhome-ict2-v1"):
    return (json.dumps(dict(schema=schema, updated=updated, started=1, cash=100_000, trades=[]), indent=3) + "\n").encode()


class PreserveTests(unittest.TestCase):
    def test_newest_bytes_unchanged_and_primary_wins_tie(self):
        for first, second in ((snapshot(3), snapshot(4)), (snapshot(4), snapshot(4) + b"\n")):
            with TemporaryDirectory() as directory:
                out = Path(directory) / "data" / "ict2.json"
                self.assertEqual(preserve(out, dict(zip(URLS, (first, second))).__getitem__), 4)
                self.assertEqual(out.read_bytes(), second if first == snapshot(3) else first)

    def test_fallback_to_valid_other_copy(self):
        with TemporaryDirectory() as directory:
            out = Path(directory) / "ict2.json"
            valid = snapshot(2)
            self.assertEqual(preserve(out, dict(zip(URLS, (snapshot(9, "wrong"), valid))).__getitem__), 2)
            self.assertEqual(out.read_bytes(), valid)

    def test_network_or_invalid_data_cannot_overwrite_existing_file(self):
        with TemporaryDirectory() as directory:
            out = Path(directory) / "ict2.json"
            prior = snapshot(4)
            out.write_bytes(prior)

            def unreliable(url):
                if url == URLS[0]:
                    raise URLError("offline")
                return b"{}"

            with self.assertRaisesRegex(RuntimeError, "existing deployment retained"):
                preserve(out, unreliable)
            self.assertEqual(out.read_bytes(), prior)
