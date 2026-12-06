import io
import sys
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app


def png(size, mask=False):
    im = Image.new("L" if mask else "RGB", size, 0 if mask else "white")
    ImageDraw.Draw(im).rectangle((2, 2, 8, 8), fill=255 if mask else "black")
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return ("synthetic.png", buf.getvalue(), "image/png")


class CompositionAPI(unittest.TestCase):
    def request(self, size):
        return TestClient(app).post("/api/compare-composition", files={
            "file": png((32, 24)), "prepared_file": png(size),
            "source_mask": png((32, 24), True), "prepared_mask": png(size, True),
        })

    def test_identical(self):
        r = self.request((32, 24))
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["silhouette"]["iou"], 1)
        self.assertEqual(r.json()["silhouette"]["centroid_shift"], 0)
        self.assertFalse(r.json()["inference"])

    def test_incompatible_aspect(self):
        self.assertEqual(self.request((24, 32)).status_code, 422)


if __name__ == "__main__":
    unittest.main()
