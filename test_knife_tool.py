import unittest

from shapely.geometry import Polygon
from knife_tool import cut

BOX = [('M',0,0),('L',100,0),('L',100,100),('L',0,100),('Z',)]
BLADE = [(50,-20),(50,120)]


class KnifeTests(unittest.TestCase):
    def test_finite_blade_and_tangency(self):
        self.assertEqual(cut(BOX,True,[(50,10),(50,80)]),[])
        self.assertEqual(cut(BOX,True,[(50,-10),(50,50)]),[])
        self.assertEqual(cut(BOX,True,[(-5,0),(105,0)]),[])
        self.assertEqual(len(cut(BOX,True,[(50,0),(50,100)])),2)

    def test_span_is_measured_in_document_pixels(self):
        for span, expected in [('None',0),('Gap',-12),('Overlap',12)]:
            result = cut(BOX,True,BLADE,span=span,distance=12)
            a,b=sorted((Polygon(p['points']) for p in result),key=lambda p:p.bounds[0])
            self.assertAlmostEqual(a.bounds[2]-b.bounds[0],expected)

    def test_freehand_seam_and_concave_multiple_pieces(self):
        result=cut(BOX,True,[(35,-5),(65,30),(34,65),(40,105)],smooth=1)
        self.assertEqual(len(result),2)
        self.assertTrue(all(any((65,30)==p for p in part['points']) for part in result))
        concave=[('M',0,0),('L',100,0),('L',100,100),('L',70,100),('L',70,30),('L',30,30),('L',30,100),('L',0,100),('Z',)]
        self.assertEqual(len(cut(concave,True,[(-10,60),(110,60)])),3)

    def test_auto_close_and_outline_conversion(self):
        result=cut(BOX,True,BLADE,auto_close=False)
        self.assertEqual(len(result),2)
        self.assertTrue(all(not p['closed'] for p in result))
        converted=cut(BOX,True,BLADE,outline=4)
        self.assertEqual([p['paint'] for p in converted].count('fill'),2)
        outlines=[p for p in converted if p['paint']=='outline']
        self.assertEqual(len(outlines),2)
        self.assertFalse(any(Polygon(p['points']).covers(Polygon([(49,48),(51,48),(50,52)])) for p in outlines))

    def test_cubic_and_open_path(self):
        result=cut([('M',0,0),('C',10,80,90,80,100,0)],False,[(50,30),(50,90)])
        self.assertEqual(len(result),2)
        self.assertTrue(all(not p['closed'] and len(p['points'])>5 for p in result))


if __name__=='__main__':
    unittest.main()
