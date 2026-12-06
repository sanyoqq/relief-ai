import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageChops
from pro.prepare_pair import prepare_pair


class PreparePairTests(unittest.TestCase):
    def test_aspect_and_exif(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root / 'a.png', root / 'b.png'
            exif = Image.Exif()
            exif[274] = 6
            Image.new('RGB', (80, 40), 'black').save(a, exif=exif)
            Image.new('RGB', (80, 40), 'black').save(b)
            outputs = prepare_pair(a, b, root / 'out', 100)
            for path, bbox in zip(outputs, [(25, 0, 75, 100), (0, 25, 100, 75)]):
                with Image.open(path) as result:
                    self.assertEqual(result.size, (100, 100))
                    self.assertFalse(result.getexif())
                    self.assertNotIn('exif', result.info)
                    self.assertEqual(ImageChops.difference(result, Image.new('RGB', result.size, 'white')).getbbox(), bbox)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = root / 'source.png'
            Image.new('RGB', (2, 2)).save(a)
            with self.assertRaises(ValueError):
                prepare_pair(a, a, root, 10)

    def test_second_output_conflict_rolls_back_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = root / 'input.png'
            Image.new('RGB', (2, 2)).save(a)
            out = root / 'out'
            out.mkdir()
            existing = out / 'marble.png'
            existing.write_bytes(b'keep')
            with self.assertRaises(FileExistsError):
                prepare_pair(a, a, out, 10)
            self.assertFalse((out / 'source.png').exists())
            self.assertEqual(existing.read_bytes(), b'keep')


if __name__ == '__main__':
    unittest.main()
