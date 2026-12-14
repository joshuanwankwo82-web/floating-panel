import unittest
from merge_paths import merge_paths


def path(*commands, stroke=2):
    return dict(commands=commands, stroke=stroke, closed=False)


class MergePathTests(unittest.TestCase):
    def test_closed_outline_reverses_curve_and_keeps_handles(self):
        top=path(('M',0,0),('L',100,0),('L',100,70))
        bottom=path(('M',0,70),('C',30,100,80,105,100,70))
        left=path(('M',0,70),('L',0,0))
        result=merge_paths([top,bottom,left])
        self.assertTrue(result['closed'])
        self.assertEqual(result['commands'][3],['C',80,105,30,100,0,70])
        self.assertEqual(result['commands'][0][1:],result['commands'][-1][1:])

    def test_small_stroke_contact_welds_at_shared_midpoint(self):
        a=path(('M',0,0),('L',25,0),stroke=4)
        b=path(('M',28,0),('L',50,0),stroke=4)
        result=merge_paths([b,a])
        self.assertFalse(result['closed'])
        self.assertEqual(result['commands'][1],['L',26.5,0])

    def test_does_not_invent_edges_across_disconnected_selection(self):
        self.assertIn('error',merge_paths([path(('M',0,0),('L',20,0)),path(('M',50,0),('L',70,0))]))

    def test_branched_outline_is_rejected(self):
        pieces=[path(('M',x,y),('L',20,20)) for x,y in ((0,0),(0,40),(40,0))]
        self.assertIn('error',merge_paths(pieces))

    def test_manual_weld_uses_chosen_target_even_with_gap(self):
        a=path(('M',0,0),('C',3,0,7,0,10,0))
        b=path(('M',25,0),('L',35,10))
        result=merge_paths([a,b],manual=[1,2])
        self.assertEqual(result['commands'][1],['C',3,0,22,0,25,0])
        self.assertFalse(result['closed'])

    def test_manual_close_welds_first_and_last_of_one_outline(self):
        a=path(('M',0,0),('L',100,0),('L',100,100),('L',2,2))
        result=merge_paths([a],manual=[1,0])
        self.assertTrue(result['closed'])
        self.assertEqual(result['commands'][-1],['L',0,0])
