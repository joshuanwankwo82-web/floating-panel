"""Canvas export positions are page-global, ordered like the editor, and fit proportionally in the browser."""
import re
import unittest
from export_design import render


def fixture(mobile=False):
    width, height = (390, 1600) if mobile else (1440, 1600)
    def layer(uid, kind, x, y, w, h, **other):
        return dict(uid=uid, kind=kind, sx=x/width, sy=y/height, sw=w/width,
                    sh=h/height, caption=uid, padding=0, tint='#123456', **other)
    return dict(mobile=mobile, height=height, placement='canvas', items=[
        layer('frame','Frame',16,200,300,400),
        layer('label','Text',47.25,1230,98,35,parentUid='frame',semantic='button'),
        layer('under','Rectangle',42,1225,120,46,parentUid='frame'),
        layer('ghost','Text',50,300,100,45,canvasHidden=True)])


class CanvasExportTests(unittest.TestCase):
    def test_page_coordinates_and_paint_order(self):
        for mobile in (False,True):
            doc=render('Placement',fixture(mobile))
            self.assertIn('class="canvas-fit"><main class="canvas-page"',doc)
            self.assertIn(f'width:{390 if mobile else 1440}px; height:1600px;',doc)
            self.assertEqual(re.findall(r'data-layer="([^"]+)"',doc),['frame','label','under'])
            self.assertRegex(doc,r'<button class="object canvas-item text"[^>]+left:47\.25000000px;top:1230\.00000000px;width:98\.00000000px;height:35\.00000000px[^>]+data-layer="label"')

    def test_responsive_remains_available(self):
        doc=render('Placement',dict(fixture(),placement='responsive'))
        self.assertIn('class="page"',doc)
        self.assertNotIn('data-layer="label"',doc)
