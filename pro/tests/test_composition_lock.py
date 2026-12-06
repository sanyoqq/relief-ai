"""Regression tests for CPU composition request locking."""
import io
import unittest
from unittest.mock import patch
from PIL import Image
from fastapi.testclient import TestClient
import app

def png():
    out = io.BytesIO()
    Image.new("L", (16, 16), 255).save(out, format="PNG")
    return out.getvalue()

class CompositionLockTests(unittest.TestCase):
    def request(self):
        return TestClient(app.app).post("/api/compare-composition", files={
            key: ("synthetic.png", png(), "image/png")
            for key in ("file", "prepared_file", "source_mask", "prepared_mask")
        })

    def test_busy(self):
        with app.lock:
            self.assertEqual(self.request().status_code, 503)

    def test_release_after_failure(self):
        from fastapi import HTTPException
        with patch.object(app, "_compare_composition_locked", side_effect=HTTPException(422, "test")):
            self.assertEqual(self.request().status_code, 422)
        self.assertTrue(app.lock.acquire(blocking=False))
        app.lock.release()

if __name__ == "__main__":
    unittest.main()
