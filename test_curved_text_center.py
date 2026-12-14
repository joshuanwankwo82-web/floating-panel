"""The bend midpoint follows shaped text, not the editable frame width."""
import unittest
from curved_text import CurvedTextLayout
from PySide6.QtGui import QGuiApplication


class CenteredBendTests(unittest.TestCase):
    def test_short_caption_in_wide_frame(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        app=QGuiApplication.instance() or QGuiApplication([])
        spec=dict(width=220,bend=32,family='sans-serif',fontSize=24,weight=400,
                  italic=False,baseline=30,leading=30,align='Left',wrap=True,
                  x=0,text='HHHHH',tracking=4)
        def bounds(**changes):
            return CurvedTextLayout.build(dict(spec,**changes)).boundingRect()
        narrow=bounds()
        self.assertEqual(narrow,bounds(width=800))
        for alignment,fraction in [('Center',.5),('Right',1)]:
            a=bounds(align=alignment)
            b=bounds(align=alignment,width=800)
            self.assertAlmostEqual(b.center().x()-a.center().x(),580*fraction)
            self.assertAlmostEqual(b.center().y(),a.center().y())
        self.assertGreater(narrow.bottom(),bounds(bend=0).bottom()+28)
