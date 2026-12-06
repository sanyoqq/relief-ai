import io
import sys
import unittest
from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app


def png(mode, color):
    out = io.BytesIO()
    Image.new(mode, (32, 32), color).save(out, format="PNG")
    return ("synthetic.png", out.getvalue(), "image/png")


class EmptyCompositionTest(unittest.TestCase):
    def test_empty_masks_rejected(self):
        with TestClient(app) as client:
            for a, b in ((0, 255), (255, 0), (0, 0)):
                with self.subTest(a=a, b=b):
                    response = client.post("/api/compare-composition", files={
                        "file": png("RGB", "white"),
                        "prepared_file": png("RGB", "white"),
                        "source_mask": png("L", a),
                        "prepared_mask": png("L", b),
                    })
                    self.assertEqual(response.status_code, 422)
                    self.assertIn("foreground", response.json()["detail"])
            response = client.post("/api/compare-composition", files={
                "file": png("RGB", "white"),
                "prepared_file": png("RGB", "white"),
                "source_mask": png("L", 255),
                "prepared_mask": png("L", 255),
            })
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["silhouette"]["iou"], 1.0)
            self.assertFalse(response.json()["inference"])


if __name__ == "__main__":
    unittest.main()
