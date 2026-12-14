import unittest
from asset_format import geometry_path

class AssetGeometryTests(unittest.TestCase):
    def test_independent_relative_moveto_and_implicit_relative_line(self):
        self.assertEqual(geometry_path('<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>'),
                         'M5 12h14 M12 5 l7 7-7 7')
        self.assertEqual(geometry_path('<path d="m21 21-4.34-4.34"/>'), 'M21 21 l-4.34-4.34')
        self.assertEqual(geometry_path('<path d="m2.05 2.05 1.099-.028a1 1 0 0 1 1 1"/>'),
                         'M2.05 2.05 l1.099-.028a1 1 0 0 1 1 1')

    def test_relative_curve_not_rewritten(self):
        self.assertEqual(geometry_path('<path d="m22 7a2 2 0 0 0-1 1"/>'), 'M22 7 a2 2 0 0 0-1 1')

if __name__=='__main__': unittest.main()
