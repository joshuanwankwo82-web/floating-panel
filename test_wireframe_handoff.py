"""Profiles, safe report export, and a behavioral browser fixture."""
import sys
import unittest
from pathlib import Path
from export_design import render
from wireframe_handoff import field_markup, report, spec


def fixture():
    def layer(uid,x,y,w,h,profile='',kind='Text',parent='',sem=None,event=None,**rules):
        return dict(kind=kind,uid=uid,label=uid,caption=uid,parentUid=parent,semantic=sem or ('button' if kind=='Text' else 'div'),
                    sx=x/1440,sy=y/2000,sw=w/1440,sh=h/2000,padding=0,tint='#1d3248',fontSize=17,
                    event=event or {},handoff=dict(profile=profile,**rules),
                    behaviour={'position':'sticky'} if uid=='Navbar' else {})
    nav=lambda t,**o:dict(targetType=t,trigger='click',targetPageId='page-1',**o)
    return dict(mobile=False,placement='canvas',pages=[
     dict(id='page-1',name='Home',height=2000,width=1440,nodes=[
      layer('Navbar',20,0,650,64,'navigation','Frame',scroll=50,scrolled='shadow'),
      layer('Open drawer',30,8,140,40,parent='Navbar',event=nav('overlay-open',targetId='Drawer')),
      layer('Notify',180,8,90,40,parent='Navbar',event=nav('toast',targetId='Notice')),
      layer('Current',285,8,100,40,'navigation',parent='Navbar',sem='a',active=True),
      layer('Prev',410,8,75,40,'pagination',parent='Navbar',direction='previous',current=1,total=3),
      layer('Main content',20,85,1370,85,kind='Frame',main=True),
      layer('Drawer',25,70,280,200,'modal','Frame',dismissBackdrop=True,dismissEscape=True,lock=True,inside=True),
      layer('Close drawer',42,90,160,48,parent='Drawer',event=nav('overlay-close')),
      layer('Notice',100,200,150,40,'toast',message='Saved to the prototype',duration=600,placement='top-right',stack=True),
      layer('Card grid',20,185,840,185,'grid','Frame',desktop=4,tablet=2,mobile=1),
      *[layer('Card '+str(i),30+195*i,196,160,38,parent='Card grid') for i in range(4)],
      layer('Email form',25,400,420,290,'form','Frame',validation='blur',submission='failure',delay=420),
      layer('Email',40,420,330,52,'field',parent='Email form',fieldType='email',required=True,error='Enter a valid email.',order=1),
      layer('Phone',40,500,330,52,'field',parent='Email form',fieldType='tel',mask='phone',counter=True,limit=14,order=2),
      layer('Submit',40,570,160,42,'submit',parent='Email form',order=3),
      layer('Long path / repeated component name / hierarchy / very long page title',480,406,210,25,'breadcrumb',sem='p',lines=1),
      layer('No data',475,450,210,70,'content','Frame',contentState='empty',message='No records',reset=True),
      layer('Skeleton',480,530,200,45,'content','Frame',contentState='skeleton'),
      layer('Missing',730,410,150,100,'media','Frame',url='https://example.com/missing.png',ratio='16:9',message='Fallback image'),
      layer('FAQ',30,740,350,190,'accordion','Frame',multiple=False,first=True),
      layer('Shipping',40,760,180,36,parent='FAQ'),layer('Returns',40,810,180,36,parent='FAQ'),
      layer('Tabs',410,740,350,190,'tabs','Frame',fade=True),
      layer('Summary',430,760,180,36,parent='Tabs'),layer('History',430,810,180,36,parent='Tabs'),
       layer('Success form',30,1020,390,230,'form','Frame',submission='redirect',confirmation='page-2',delay=50),
       layer('Confirm',50,1050,160,45,'submit',parent='Success form')]),
     dict(id='page-2',name='Confirmation',height=0,width=375,nodes=[layer('Thank you',20,40,450,100,sem='h1')])])


class WireframeTests(unittest.TestCase):
    def test_allowlisted_metadata_and_escaping(self):
        self.assertEqual(spec({'handoff':{'profile':'media','url':'javascript:alert(1)'}})['url'],'')
        block=field_markup({'uid':'a','label':'<Email>','handoff':{'profile':'field','required':True,'fieldType':'email'}},'p')
        self.assertIn('&lt;Email&gt;',block)
        self.assertIn('type="email"',block)
        self.assertIn(' required',block)

    def test_handoff_is_separate_safe_document(self):
        data=fixture();data['pages'][0]['nodes'][0]['handoff']['notes']='<script>unsafe</script>'
        output=report('Project <Q>',data['pages'])
        self.assertIn('&lt;script&gt;unsafe&lt;/script&gt;',output)
        self.assertIn('375',output)
        self.assertIn('Email form',output)
        self.assertNotIn('<script>',output)

    def test_export_contains_profiles_and_independent_viewport(self):
        output=render('Website',fixture())
        self.assertIn('data-handoff',output)
        self.assertIn('width:375px; height:812px;',output)

if __name__=='__main__':
    Path(sys.argv[1]).write_text(render('Website',fixture()),encoding='utf-8')
