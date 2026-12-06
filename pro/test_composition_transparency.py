"""Regression: hidden RGB in transparent pixels must not affect CPU comparison."""
import io
import unittest
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient
from app import app


def png(image):
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


class TransparencyTest(unittest.TestCase):
    def test_hidden_rgb(self):
        a = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        b = Image.new("RGBA", (64, 64), (255, 0, 0, 0))
        mask = Image.new("L", a.size, 0)
        for im in (a, b):
            ImageDraw.Draw(im).rectangle((16, 16, 47, 47), fill=(80, 80, 80, 255))
        ImageDraw.Draw(mask).rectangle((16, 16, 47, 47), fill=255)
        files = {key: ("image.png", png(im), "image/png") for key, im in
                 (("file", a), ("prepared_file", b), ("source_mask", mask), ("prepared_mask", mask))}
        with TestClient(app) as client:
            response = client.post("/api/compare-composition", files=files)
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertFalse(result["inference"])
        self.assertAlmostEqual(result["edges"]["aligned_correlation"], 1.0, places=4)


if __name__ == "__main__":
    unittest.main()
