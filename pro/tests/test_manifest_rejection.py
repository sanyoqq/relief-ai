"""CPU-only direct verifier tests; no model loader or real weights."""
import hashlib
import tempfile
import unittest
from pathlib import Path

from sdxl_preflight import verify


class ManifestRejectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "model"
        self.root.mkdir()
        files = {"model_index.json": b"{}", "weights.safetensors": b"synthetic"}
        for name, data in files.items():
            (self.root / name).write_bytes(data)
        self.approved = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
        self.assertEqual(verify(self.root, self.approved), self.approved)

    def test_wrong_digest(self):
        manifest = dict(self.approved, **{"weights.safetensors": "0" * 64})
        with self.assertRaisesRegex(RuntimeError, "manifest mismatch"):
            verify(self.root, manifest)

    def test_parent_path_with_correct_digest(self):
        data = b"outside synthetic file"
        (self.root.parent / "outside.safetensors").write_bytes(data)
        manifest = dict(self.approved, **{"../outside.safetensors": hashlib.sha256(data).hexdigest()})
        with self.assertRaisesRegex(RuntimeError, "manifest mismatch"):
            verify(self.root, manifest)


if __name__ == "__main__":
    unittest.main()
