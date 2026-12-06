"""CPU API regressions; synthetic images only."""
import io
import sys
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app


def png(size, mode):
    im = Image.new(mode, size, 0)
    ImageDraw.Draw(im).rectangle((2, 2, 8, 8), fill=1 if mode == "1" else 255)
    out = io.BytesIO()
    im.save(out, format="PNG")
    return ("synthetic.png", out.getvalue(), "image/png")


class CompositionContractTests(unittest.TestCase):
    def compare(self, a, b, mode="1"):
        with TestClient(app) as client:
            return client.post("/api/compare-composition", files={
                "file": png(a, "RGB"), "prepared_file": png(b, "RGB"),
                "source_mask": png(a, mode), "prepared_mask": png(b, mode),
            })

    def test_one_bit_mask(self):
        r = self.compare((100, 100), (100, 100))
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["silhouette"]["iou"], 1)
        self.assertEqual(r.json()["silhouette"]["centroid_shift"], 0)
        self.assertFalse(r.json()["inference"])

    def test_aspect_rejection_symmetric(self):
        for a, b in [((100, 100), (1021, 1000)), ((1021, 1000), (100, 100))]:
            with self.subTest(a=a, b=b):
                self.assertEqual(self.compare(a, b).status_code, 422)

    def test_exact_boundary(self):
        self.assertEqual(self.compare((100, 100), (102, 100)).status_code, 200)


if __name__ == "__main__":
    unittest.main()
