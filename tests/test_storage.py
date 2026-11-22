import os
import tempfile
import unittest

from src.services.storage import read_json_list, write_json_atomic


class TestStorage(unittest.TestCase):
    def test_read_missing_and_corrupted_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "missing.json")
            self.assertEqual(read_json_list(missing), [])

            corrupt = os.path.join(tmp, "corrupt.json")
            with open(corrupt, "w") as f:
                f.write("{bad json")
            self.assertEqual(read_json_list(corrupt), [])

    def test_write_json_atomic_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "items.json")
            payload = [{"id": "1", "name": "Test"}]
            write_json_atomic(path, payload)
            self.assertEqual(read_json_list(path), payload)


if __name__ == "__main__":
    unittest.main()
