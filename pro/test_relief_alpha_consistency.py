import io
import unittest
from unittest.mock import patch
from PIL import Image
from fastapi.testclient import TestClient
import app as api


class ReliefAlphaTest(unittest.TestCase):
    def test_external_photo_white_background_before_depth(self):
        def png(color):
            b = io.BytesIO()
            Image.new("RGBA", (32, 32), color).save(b, format="PNG")
            return b.getvalue()

        seen = []
        def inspect(image, **kwargs):
            seen.append(image.getpixel((0, 0)))
            raise RuntimeError("stop before inference")

        with patch.object(api, "depth", side_effect=inspect):
            response = TestClient(api.app).post(
                "/api/relief",
                data={"preparation": "external"},
                files={"file": ("source.png", png((255, 0, 0, 0)), "image/png"),
                       "prepared_file": ("marble.png", png((0, 0, 0, 0)), "image/png")},
            )
        self.assertEqual(response.status_code, 500)
        self.assertEqual(seen, [(255, 255, 255)])

    def test_hidden_rgb_is_discarded(self):
        for color in ((255, 0, 0, 0), (0, 0, 255, 0)):
            self.assertEqual(api.photo_rgb(Image.new("RGBA", (1, 1), color)).getpixel((0, 0)),
                             (255, 255, 255))


if __name__ == "__main__":
    unittest.main()
