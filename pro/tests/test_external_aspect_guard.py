import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


def png(size):
    stream = io.BytesIO()
    Image.new("RGB", size, "white").save(stream, format="PNG")
    return stream.getvalue()


class ExternalAspectGuardTest(unittest.TestCase):
    def test_rejects_both_directions_before_depth(self):
        client = TestClient(app.app)
        for a, b in [((100, 100), (98, 100)), ((98, 100), (100, 100))]:
            with self.subTest(a=a, b=b), patch.object(app, "depth") as depth:
                response = client.post("/api/relief", data={"preparation": "external"},
                    files={"file": ("source.png", png(a), "image/png"),
                           "prepared_file": ("marble.png", png(b), "image/png")})
                self.assertEqual(response.status_code, 422)
                self.assertIn("aspect ratio", response.json()["detail"])
                depth.assert_not_called()


if __name__ == "__main__":
    unittest.main()
