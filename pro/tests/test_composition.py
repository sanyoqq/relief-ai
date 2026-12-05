import unittest
from math import hypot
from composition import compare_masks

class CompositionTests(unittest.TestCase):
    def test_identical(self):
        m = [[1,0,0],[1,0,0]]
        r = compare_masks(m,m)
        self.assertTrue(r['valid'])
        self.assertEqual(r['iou'],1)
        self.assertEqual(r['centroid_shift'],0)

    def test_shifted(self):
        r = compare_masks([[1,1,0]], [[0,1,1]])
        self.assertAlmostEqual(r['iou'],1/3)
        self.assertAlmostEqual(r['centroid_shift'],1/hypot(3,1))

    def test_empty(self):
        for a,b,iou in [([[0]],[[0]],None), ([[1]],[[0]],0), ([[0]],[[1]],0)]:
            with self.subTest(a=a,b=b):
                r = compare_masks(a,b)
                self.assertFalse(r['valid'])
                self.assertEqual(r['iou'],iou)
                self.assertIsNone(r['centroid_shift'])

    def test_invalid_grid(self):
        for a,b in [([[1]],[[1,0]]), ([[2]],[[1]]), ([],[]), ([[1],[1,0]],[[1],[1]])]:
            with self.subTest(a=a,b=b), self.assertRaises(ValueError):
                compare_masks(a,b)

if __name__ == '__main__':
    unittest.main()
