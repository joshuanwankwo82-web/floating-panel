import unittest
from shape_tool import ShapeTool, control, subdivision, insert


def rectangle():
    return {'closed':True,'nodes':[dict(x=x,y=y,incoming=None,outgoing=None,type='corner') for x,y in [(0,0),(1,0),(1,1),(0,1)]]}


class ShapeTests(unittest.TestCase):
    def test_bend_tracks_pointer(self):
        tool=ShapeTool();v=rectangle()
        self.assertEqual(tool.begin(v,[],.5,0,200,100,8)['mode'],'segment')
        result=tool.update(.5,-.25)
        self.assertAlmostEqual(subdivision(*control(result,0),.5)[-1]['y'],-.25,places=6)
        self.assertIsNone(v['nodes'][0]['outgoing'])

    def test_insert_preserves_exact_curve(self):
        v=rectangle();v['nodes'][0]['outgoing']={'x':.4,'y':-.7}
        old=control(v,0); cut=.37
        self.assertEqual(insert(v,0,cut),1)
        for a in (.1,.5,.9):
            self.assertAlmostEqual(subdivision(*control(v,0),a)[-1]['y'],subdivision(*old,a*cut)[-1]['y'])
            self.assertAlmostEqual(subdivision(*control(v,1),a)[-1]['x'],subdivision(*old,cut+a*(1-cut))[-1]['x'])
        self.assertEqual(insert(v,len(v['nodes'])-1,.5),len(v['nodes'])-1)

    def test_marquee_multi_move_and_delete(self):
        tool=ShapeTool();v=rectangle();v['nodes'][0]['outgoing']={'x':.3,'y':-.2}
        tool.begin(v,[],-.2,-.2,200,100,8)
        selected=tool.release(1.1,.1)
        self.assertEqual(selected,[0,1])
        tool.begin(v,selected,0,0,200,100,8)
        n=tool.update(.2,.3)['nodes']
        self.assertAlmostEqual(n[0]['outgoing']['x'],.5)
        self.assertAlmostEqual(n[1]['y'],.3)
        self.assertEqual(n[2]['y'],1)
        tool.delete(v,[0,1]);self.assertEqual(len(v['nodes']),3)

    def test_tangent_break_and_open_endpoint_delete(self):
        tool=ShapeTool();v=rectangle();v['closed']=False
        node=v['nodes'][0];node.update(type='symmetrical',incoming={'x':-.2,'y':0},outgoing={'x':.2,'y':0})
        self.assertEqual(tool.begin(v,[0],.2,0,200,100,8)['mode'],'handle')
        self.assertAlmostEqual(tool.update(.2,.2)['nodes'][0]['incoming']['y'],-.2)
        broken=tool.update(.2,.2,True)['nodes'][0]
        self.assertEqual(broken['type'],'corner');self.assertEqual(broken['incoming']['y'],0)
        v['nodes'][1]['incoming']={'x':.8,'y':0};tool.delete(v,[0]);self.assertIsNone(v['nodes'][0]['incoming'])


if __name__=='__main__':unittest.main()
