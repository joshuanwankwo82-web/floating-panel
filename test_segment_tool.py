import unittest

from segment_tool import SegmentScene


def rect(i,x,y,w,h,editable=True):
    return dict(index=i,closed=True,editable=editable,commands=[['M',x,y],['L',x+w,y],['L',x+w,y+h],['L',x,y+h],['Z']])


class SegmentTests(unittest.TestCase):
    def setUp(self):
        self.scene = SegmentScene([rect(0,0,0,100,80),rect(1,70,55,90,65)])

    def test_click_removes_only_one_contact_bounded_arc(self):
        result = self.scene.query(point=[90,80],apply=True)
        self.assertEqual(len(result['edits']),1)
        self.assertEqual(result['paths'],[[(100,55),(100,80),(70,80)]])
        self.assertEqual(result['edits'][0]['pieces'],[[(70,80),(0,80),(0,0),(100,0),(100,55)]])

    def test_marquee_or_trace_removes_both_inner_arcs(self):
        marquee=self.scene.query(region=[76,48,82,91],apply=True)
        trace=self.scene.query(trace=[(80,48),(80,92)],apply=True)
        self.assertEqual(marquee, trace)
        self.assertEqual(len(marquee['edits']),2)
        a,b=(o['pieces'][0] for o in marquee['edits'])
        self.assertEqual(a[0],b[-1]);self.assertEqual(a[-1],b[0])
        self.assertNotIn((100,80),a+b);self.assertNotIn((70,55),a+b)

    def test_no_contact_and_locked_contact(self):
        self.assertFalse(SegmentScene([rect(0,0,0,100,80)]).query(point=[90,80])['paths'])
        locked=SegmentScene([rect(0,0,0,100,80),rect(1,70,55,90,65,False)])
        edits=locked.query(region=[76,48,82,91],apply=True)['edits']
        self.assertEqual([o['index'] for o in edits],[0])

    def test_self_crossing_path_has_two_visits_to_same_contact(self):
        commands=[['M',0,0],['L',100,100],['L',0,100],['L',100,0],['Z']]
        scene=SegmentScene([dict(index=0,closed=True,editable=True,commands=commands)])
        result=scene.query(point=[50,100],apply=True)
        self.assertEqual(len(result['paths']),1)
        removed=result['paths'][0]
        self.assertEqual(removed[0],(50,50))
        self.assertEqual(removed[-1],(50,50))
        self.assertEqual(len(result['edits'][0]['pieces']),1)

    def test_marquee_hits_visible_stroke_without_crossing_centerline(self):
        a=rect(0,0,0,100,80)
        a['stroke']=8
        scene=SegmentScene([a,rect(1,70,55,90,65)])
        result=scene.query(region=[76,81,82,83],apply=True)
        self.assertEqual([edit['index'] for edit in result['edits']],[0])

    def test_trim_keeps_native_cubic_handles_and_contact_endpoint(self):
        curve=dict(index=0,closed=False,editable=True,commands=[['M',0,0],['C',0,100,100,100,100,0]])
        cutter=dict(index=1,closed=False,editable=False,commands=[['M',50,0],['L',50,100]])
        result=SegmentScene([curve,cutter]).query(point=[0,0],apply=True)
        commands=result['edits'][0]['curves'][0]
        self.assertEqual(commands,[['M',50,75],['C',75,75,100,50,100,0]])

    def test_release_can_commit_exact_preview_targets(self):
        preview=self.scene.query(region=[76,48,82,91])
        result=self.scene.query(point=[90,80],targets=preview['targets'],apply=True)
        self.assertEqual(result['paths'],preview['paths'])
        self.assertEqual(len(result['edits']),2)

    def test_recently_cut_endpoint_still_counts_on_neighbor_after_resampling(self):
        first=rect(0,0,0,100,80)
        rest=dict(index=1,closed=False,editable=True,commands=[['M',70,80.12],['L',70,120],['L',160,120],['L',160,55],['L',100.12,55]])
        result=SegmentScene([first,rest]).query(point=[90,80],apply=True)
        self.assertEqual(result['paths'],[[(100,55),(100,80),(70,80)]])
        self.assertEqual([e['index'] for e in result['edits']],[0])

    def test_node_mode_trims_a_separated_outline_without_assuming_contact(self):
        items=[rect(0,0,0,100,80),rect(1,105,20,90,65)]
        self.assertFalse(SegmentScene(items).query(point=[100,50])['paths'])
        result=SegmentScene(items,between_nodes=True).query(point=[100,50],apply=True)
        self.assertEqual(result['paths'],[[(100,0),(100,80)]])
        self.assertEqual([e['index'] for e in result['edits']],[0])

    def test_circle_tangent_to_two_outline_edges_without_crossing(self):
        from math import cos,sin,pi
        # The circle is just far enough from both edges that only the
        # painted strokes touch; the vector centerlines never intersect.
        outline=dict(index=0,closed=True,editable=True,stroke=4,commands=[
            ['M',0,0],['L',100,0],['L',100,100],['L',190,100],['L',190,200],['L',60,200],['L',60,150],['L',0,150],['Z']])
        x,y,r=132,68,28
        circle=dict(index=1,closed=True,editable=True,stroke=4,commands=[
            ['M' if i==0 else 'L',x+r*cos(i*pi/64),y+r*sin(i*pi/64)] for i in range(128)]+[['Z']])
        scene=SegmentScene([outline,circle])
        for point,index in (([112,88],1),([100,85],0)):
            result=scene.query(point=point,apply=True)
            self.assertEqual([edit['index'] for edit in result['edits']],[index])
            self.assertEqual(len(result['edits'][0]['pieces']),1)

    def test_parallel_strokes_do_not_create_an_arbitrary_contact(self):
        first=dict(index=0,closed=False,editable=True,stroke=4,commands=[['M',0,0],['L',150,0]])
        second=dict(index=1,closed=False,editable=True,stroke=4,commands=[['M',0,4],['L',150,4]])
        self.assertFalse(SegmentScene([first,second]).query(point=[70,0])['paths'])
