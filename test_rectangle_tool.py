import unittest
from rectangle_tool import RectangleTool, rectangle_nodes


class RectangleTests(unittest.TestCase):
    def test_standard_reverse_drag_and_cancel(self):
        t=RectangleTool();t.press(110,80,False)
        self.assertEqual(t.release(10,30),dict(x=10,y=30,w=100,h=50,angle=0))
        t.press(0,0,False);self.assertIsNone(t.release(1,1));self.assertEqual(t.stage,0)

    def test_centered_square(self):
        t=RectangleTool();t.press(40,40,False)
        self.assertEqual(t.release(34,20,True,True),dict(x=20,y=20,w=40,h=40,angle=0))

    def test_three_point_positive_and_negative_depth(self):
        for side in (1,-1):
            t=RectangleTool();t.press(10,10,True)
            self.assertEqual(t.preview(40,50)['line'],[10,10,40,50]);self.assertIsNone(t.release(40,50));self.assertEqual(t.stage,2)
            self.assertIsNone(t.release(40,50));self.assertEqual(t.stage,2)
            t.press(40-8*side,50+6*side,True)
            out=t.release(40-8*side,50+6*side)
            self.assertAlmostEqual(out['w'],50);self.assertAlmostEqual(out['h'],10)
            self.assertAlmostEqual(out['x']+25,25-4*side);self.assertAlmostEqual(out['y']+5,30+3*side)

    def test_radius_clamping_and_cubic_handles(self):
        self.assertEqual(len(rectangle_nodes(100,40)),4)
        nodes=rectangle_nodes(100,40,80)
        self.assertEqual(len(nodes),8)
        self.assertAlmostEqual(nodes[0]['x'],.2)
        self.assertAlmostEqual(nodes[2]['y'],.5)
        self.assertLess(nodes[2]['incoming']['y'],nodes[2]['y'])


if __name__=='__main__':unittest.main()
