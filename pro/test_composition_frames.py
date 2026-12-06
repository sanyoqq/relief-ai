"""Regression tests for ambiguous multi-frame composition inputs."""
import io
import unittest
from PIL import Image
from fastapi.testclient import TestClient
from app import app


def image_bytes(mask=False, animated=False):
    im = Image.new("L" if mask else "RGB", (32, 32), 255)
    out = io.BytesIO()
    if animated:
        second = Image.new(im.mode, im.size, 0)
        im.save(out, format="GIF", save_all=True, append_images=[second])
    else:
        im.save(out, format="PNG")
    return out.getvalue()


class CompositionFramesTest(unittest.TestCase):
    def test_reject_multiframe_in_each_upload(self):
        names = ("file", "prepared_file", "source_mask", "prepared_mask")
        with TestClient(app) as client:
            for bad in names:
                with self.subTest(upload=bad):
                    files = {name: ("input.gif" if name == bad else "input.png",
                                    image_bytes("mask" in name, name == bad),
                                    "image/gif" if name == bad else "image/png")
                             for name in names}
                    response = client.post("/api/compare-composition", files=files)
                    self.assertEqual(response.status_code, 400, response.text)


if __name__ == "__main__":
    unittest.main()
