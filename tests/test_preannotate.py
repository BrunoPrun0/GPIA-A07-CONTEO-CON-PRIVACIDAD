import unittest
from preannotate_yolo import xyxy_to_yolo

class TestPreannotationFormat(unittest.TestCase):
    def test_xyxy_to_yolo(self):
        row = xyxy_to_yolo((10, 20, 110, 220), 200, 300)
        parts = row.split()
        self.assertEqual(parts[0], "0")
        values = list(map(float, parts[1:]))
        self.assertAlmostEqual(values[0], 0.30)
        self.assertAlmostEqual(values[1], 0.40)
        self.assertAlmostEqual(values[2], 0.50)
        self.assertAlmostEqual(values[3], 2/3, places=5)

    def test_clips_boxes_to_image(self):
        row = xyxy_to_yolo((-10, 10, 110, 90), 100, 100)
        vals = list(map(float, row.split()[1:]))
        self.assertTrue(all(0 <= v <= 1 for v in vals))

    def test_rejects_degenerate_box(self):
        with self.assertRaises(ValueError):
            xyxy_to_yolo((10, 10, 10, 20), 100, 100)

if __name__ == "__main__":
    unittest.main()
