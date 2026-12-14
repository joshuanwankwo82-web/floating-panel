"""Export fixtures and validation for element behaviour."""
from pathlib import Path
import sys
import unittest

from element_behaviour import settings
from export_design import render


def fixture():
    def layer(uid,x,y,w,h,kind='Text',parent='',behaviour=None,event=None):
        return dict(uid=uid,label=uid,caption=uid,kind=kind,parentUid=parent,
                    semantic='button' if kind=='Text' else 'div',sx=x/1440,sy=y/2000,sw=w/1440,sh=h/2000,
                    padding=0,tint='#234567',fontSize=20,behaviour=behaviour or {},event=event or {})
    return dict(mobile=False,placement='canvas',height=2000,items=[
        layer('fixed',30,30,110,40,behaviour={'position':'fixed','width':'fixed','height':'fixed'}),
        layer('bottom',940,768,120,32,behaviour={'position':'fixed','height':'fixed','y':'end'}),
        layer('sticky',250,290,130,40,behaviour={'position':'sticky','inset':12}),
        layer('horizontal',400,140,150,100,'Frame',behaviour={'overflow':'horizontal'}),
        layer('far-right',700,150,80,42,parent='horizontal'),
        layer('vertical',650,140,150,100,'Frame',behaviour={'overflow':'vertical'}),
        layer('far-down',666,480,80,42,parent='vertical'),
        layer('nested-sticky',666,150,80,30,parent='vertical',behaviour={'position':'sticky'}),
        layer('both',875,140,150,100,'Frame',behaviour={'overflow':'both'}),
        layer('diagonal',1100,480,80,42,parent='both'),
        layer('clipped',1050,140,140,100,'Frame',behaviour={'overflow':'clip'}),
        layer('outside-clip',1200,480,80,42,parent='clipped'),
        layer('center',640,600,160,45,behaviour={'x':'center','width':'fixed'}),
        layer('right',1280,600,110,45,behaviour={'x':'end','width':'fixed'}),
        layer('parent',400,800,240,120,'Frame'),
        layer('fills',420,820,60,30,parent='parent',behaviour={'width':'fill','height':'fill'}),
        layer('hug',900,780,250,120,behaviour={'width':'hug','height':'hug'}),
        layer('component',420,1000,180,50,behaviour={'state':'disabled','feedback':True},
              event={'targetType':'anchor','targetPageId':'page-1','targetId':'goal'}),
        layer('enable',630,1000,160,50,event={'targetType':'state','targetId':'component','nextState':'success'}),
        layer('loading',840,1000,145,50,behaviour={'state':'loading'}),
        layer('error',1000,1000,145,50,behaviour={'state':'error'}),
        layer('goal',445,1750,215,56),
    ])


class ElementBehaviourTests(unittest.TestCase):
    def test_noop_settings_leave_normal_export_unchanged(self):
        self.assertEqual(settings({'behaviour':{'state':'default','position':'parent','x':'default'}}),{})
        design=fixture();design['items']=[dict(design['items'][0],behaviour={})]
        self.assertNotIn('window.panelElementState={set:',render('Plain',design))

    def test_invalid_values_and_bounds(self):
        self.assertEqual(settings({'behaviour':{'state':'unknown','position':'sticky','inset':1000,'overflow':'both'}}),
                         {'position':'sticky','inset':999,'overflow':'both'})

    def test_export_exposes_state_and_layout(self):
        doc=render('Behaviour',fixture())
        for value in ('data-behaviour=','data-design-box=','data-parent-id="page-1/horizontal"','window.panelElementState'):
            self.assertIn(value,doc)


if __name__=='__main__':
    Path(sys.argv[1]).write_text(render('Behaviour',fixture()),encoding='utf-8')
