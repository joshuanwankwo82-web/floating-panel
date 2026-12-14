import json
from math import isfinite
from pathlib import Path
import unittest

from icon_vectors import contours


class IconVectorTests(unittest.TestCase):
    def test_material_template_symbols_have_editable_contours(self):
        assets=Path(__file__).with_name('assets')/'material-template-symbols.json'
        for name, source in json.loads(assets.read_text(encoding='utf-8')).items():
            with self.subTest(name=name):
                parts=contours(source)
                self.assertTrue(parts)
                for p in parts:
                    self.assertGreaterEqual(len(p['vector']['nodes']),2)
                    for n in p['vector']['nodes']:
                        self.assertTrue(all(isfinite(q[k]) for q in (n,n['incoming'],n['outgoing']) if q for k in ('x','y')))

    def test_circle_keeps_cubic_handles_and_fill_and_line_stays_open(self):
        circle,line=contours('<circle cx="12" cy="12" r="9" fill="currentColor"/><line x1="4" y1="4" x2="20" y2="20"/>')
        self.assertTrue(circle['filled'] and circle['vector']['closed'])
        self.assertTrue(all(n['incoming'] and n['outgoing'] for n in circle['vector']['nodes']))
        self.assertFalse(line['filled'] or line['vector']['closed'])
