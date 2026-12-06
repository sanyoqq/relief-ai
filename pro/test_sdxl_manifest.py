import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sculpt


class ManifestGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.model = root / "model"
        self.model.mkdir()
        (self.model / "model_index.json").write_text("{}")
        (self.model / "weights.safetensors").write_bytes(b"synthetic only")
        self.manifest = root / "approved.json"
        self.manifest.write_text(json.dumps({
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in self.model.iterdir()
        }))
        self.env = patch.dict(os.environ, {"RELIEF_SDXL_MODEL": str(self.model)}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.cache = patch.object(sculpt, "_pipeline", None)
        self.cache.start()
        self.addCleanup(self.cache.stop)

    def test_missing_approval(self):
        with self.assertRaisesRegex(RuntimeError, "approved SDXL manifest"):
            sculpt.pipeline()
        self.assertIsNone(sculpt._pipeline)

    def test_tampered_weights(self):
        os.environ["RELIEF_SDXL_MANIFEST"] = str(self.manifest)
        (self.model / "weights.safetensors").write_bytes(b"tampered")
        with self.assertRaisesRegex(RuntimeError, "manifest mismatch"):
            sculpt.pipeline()
        self.assertIsNone(sculpt._pipeline)

    def test_unapproved_extra_file(self):
        os.environ["RELIEF_SDXL_MANIFEST"] = str(self.manifest)
        (self.model / "extra.json").write_text("{}")
        with self.assertRaisesRegex(RuntimeError, "manifest mismatch"):
            sculpt.pipeline()
        self.assertIsNone(sculpt._pipeline)


    def test_symlink_with_matching_hash(self):
        os.environ["RELIEF_SDXL_MANIFEST"] = str(self.manifest)
        weights = self.model / "weights.safetensors"
        outside = self.model.parent / "outside.safetensors"
        weights.rename(outside)
        weights.symlink_to(outside)
        with self.assertRaisesRegex(RuntimeError, "Symbolic links forbidden"):
            sculpt.pipeline()
        self.assertIsNone(sculpt._pipeline)

    def test_dangling_symlink(self):
        os.environ["RELIEF_SDXL_MANIFEST"] = str(self.manifest)
        (self.model / "dangling").symlink_to(self.model / "missing")
        with self.assertRaisesRegex(RuntimeError, "Symbolic links forbidden"):
            sculpt.pipeline()
        self.assertIsNone(sculpt._pipeline)


if __name__ == "__main__":
    unittest.main()
