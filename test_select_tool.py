import math
import unittest
from select_tool import SelectTool


class PickTests(unittest.TestCase):
    def setUp(self):
        self.tool = SelectTool()
        self.nodes = [dict(uid='a',sx=.1,sy=.2,sw=.3,sh=.4,vector='preserved'),
                      dict(uid='b',sx=.4,sy=.2,sw=.2,sh=.2),dict(uid='c',locked=True)]

    def begin(self, handle, mode, x, y, pivot=None):
        self.assertTrue(self.tool.begin(self.nodes,['a','b','c'],handle,mode,x,y,100,100,pivot))

    def test_aspect_and_snapshot(self):
        self.begin('br','resize',60,60)
        a,b=self.tool.update(85,64)['updates']
        self.assertAlmostEqual(a['sw']/.3,a['sh']/.4)
        self.assertAlmostEqual(a['sx'],.1)
        self.assertAlmostEqual(b['sx'],.55)
        self.assertEqual(self.nodes[0]['vector'],'preserved')

    def test_mirror_and_center_resize(self):
        self.begin('r','resize',60,40)
        data=self.tool.update(0,40,ctrl=True)
        self.assertTrue(data['updates'][0]['flipX'])
        data=self.tool.update(75,40,shift=True)
        self.assertAlmostEqual(data['updates'][0]['sx'],-.05)
        self.assertAlmostEqual(data['pivot'][0],35)
        self.assertAlmostEqual(data['updates'][0]['sh'],.4)

    def test_corner_is_proportional_and_shift_preserves_center(self):
        self.begin('br','resize',60,60)
        a,b=self.tool.update(85,64,shift=True)['updates']
        self.assertAlmostEqual(a['sw']/.3,a['sh']/.4)
        self.assertAlmostEqual((min(a['sx'],b['sx'])+max(a['sx']+a['sw'],b['sx']+b['sw']))/2,.35)
        self.assertAlmostEqual((min(a['sy'],b['sy'])+max(a['sy']+a['sh'],b['sy']+b['sh']))/2,.4)

    def test_text_corner_resizes_font(self):
        self.nodes[0].update(kind='Text',fontSize=20)
        self.begin('br','resize',60,60)
        a=self.tool.update(110,100)['updates'][0]
        self.assertEqual(a['fontSize'],40)

    def test_paragraph_frame_reflows_unless_alt_scales_font(self):
        self.nodes[0].update(kind='Text',fontSize=20,paragraphText=True)
        self.tool.begin(self.nodes,['a'],'br','resize',40,60,100,100)
        self.assertNotIn('fontSize',self.tool.update(70,100)['updates'][0])
        scaled=self.tool.update(70,100,alt=True)['updates'][0]
        self.assertEqual(scaled['fontSize'],40)
        self.assertAlmostEqual(scaled['sx'],.1)

    def test_wide_artistic_text_corner_ignores_vertical_jitter(self):
        self.nodes[0].update(kind='Text',fontSize=20,autoText=True)
        self.tool.begin(self.nodes,['a'],'br','resize',0,0,100,100,local_bounds=(0,0,250,12))
        updated=self.tool.update(50,-8)['updates'][0]
        self.assertAlmostEqual(updated['fontSize'],23.96,places=2)

    def test_rotated_text_resize_follows_local_handle_axes(self):
        self.nodes[0].update(kind='Text',fontSize=20,angle=90,autoText=True)
        self.tool.begin(self.nodes,['a'],'br','resize',0,0,100,100,local_bounds=(0,0,30,40))
        resized=self.tool.update(-40,30)['updates'][0]
        self.assertEqual(resized['fontSize'],40)
        self.assertAlmostEqual(resized['sw'],.6)
        self.assertAlmostEqual(resized['sh'],.8)
        self.assertAlmostEqual(resized['sx'], -.25)
        self.assertAlmostEqual(resized['sy'], .15)

    def test_rotation_snaps_from_original_event(self):
        self.begin('br','rotate',20,10,[10,10])
        self.tool.update(19,12,shift=True)
        result=self.tool.update(10,20,shift=True)
        self.assertEqual(result['updates'][0]['angle'],90)
        self.assertEqual(result['pivot'],[10,10])

    def test_cardinal_snap_both_directions_and_modifiers(self):
        from math import sin,cos,radians
        self.nodes[0]['angle']=20
        def at(deg,**mods):
            a=radians(deg)
            return self.tool.update(10*cos(a),10*sin(a),**mods)['updates'][0]['angle']
        self.begin('br','rotate',10,0,[0,0])
        self.assertAlmostEqual(at(67),90)
        self.assertAlmostEqual(at(-112),-90)
        self.assertAlmostEqual(at(-18),0)
        self.assertAlmostEqual(at(67,alt=True),87)
        self.assertAlmostEqual(at(51,ctrl=True),90)
        self.assertAlmostEqual(at(45),65)
        self.tool.begin(self.nodes,['a'],'br','rotate',10,0,100,100,[0,0],snap_rotation=False)
        self.assertAlmostEqual(at(67),87)

    def test_octant_snap_at_each_requested_angle_both_ways(self):
        self.begin('br','rotate',10,0,[0,0])
        for direction in (1,-1):
            for angle in (45,90,135,180):
                end=math.radians(direction*(angle-4))
                r=self.tool.update(10*math.cos(end),10*math.sin(end))
                self.assertEqual(r['updates'][0]['angle'],direction*angle)
                self.assertEqual(r['angleSnap'],direction*angle%360)

    def test_rotate_to_sets_primary_angle_and_preserves_relative_rotation(self):
        self.nodes[0]['angle']=10
        self.nodes[1]['angle']=33
        self.tool.begin(self.nodes,['a','b'],'br','rotate',0,0,100,100,[0,0],primary='b')
        a,b=self.tool.rotate_to(-12.5)['updates']
        self.assertAlmostEqual(a['angle'],-35.5)
        self.assertAlmostEqual(b['angle'],-12.5)
        self.assertNotEqual(a['sx'],self.nodes[0]['sx'])

    def test_pivot_skew_and_layer_order(self):
        self.begin('pivot','rotate',35,40)
        self.assertEqual(self.tool.update(45,44)['pivot'],[45,44])
        self.begin('t','rotate',35,20)
        self.assertNotEqual(self.tool.update(45,20)['updates'][0]['skew'],0)
        for action,ids,expected in [('forward',['a'],['b','a','c']),('front',['a'],['b','c','a']),('backward',['c'],['a','c','b']),('back',['c'],['c','a','b'])]:
            self.assertEqual([n['uid'] for n in self.tool.order(self.nodes,ids,action)],expected)


if __name__=='__main__': unittest.main()
