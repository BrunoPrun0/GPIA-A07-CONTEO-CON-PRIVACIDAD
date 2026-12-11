import unittest
from annotate_yolo import xyxy_to_yolo, yolo_to_xyxy

class TestYoloFormat(unittest.TestCase):
    def test_roundtrip(self):
        line = xyxy_to_yolo((100, 50, 300, 250), 400, 300)
        self.assertEqual(line.split()[0], "0")
        box = yolo_to_xyxy(line, 400, 300)
        self.assertTrue(all(abs(a-b) <= 1 for a,b in zip(box, (100,50,300,250))))

    def test_normalized(self):
        line = xyxy_to_yolo((-5, 10, 110, 90), 100, 100)
        vals = list(map(float, line.split()[1:]))
        self.assertTrue(all(0 <= v <= 1 for v in vals))

if __name__ == "__main__":
    unittest.main()
