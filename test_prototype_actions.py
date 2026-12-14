"""Validation and an export fixture for interactive-browser testing."""
from pathlib import Path
import sys
import unittest
from prototype_actions import event_data, video, web_url
from export_design import render


def fixture():
    def event(kind,target='',trigger='click',page='page-1',**options):
        return dict(targetType=kind,targetId=target,targetPageId=page,trigger=trigger,**options)
    def layer(uid,x,y,node_event=None,parent='',kind='Text'):
        return dict(uid=uid,label=uid,caption=uid,sx=x/1440,sy=y/2000,
                    sw=180/1440,sh=48/2000,kind=kind,semantic='button' if kind=='Text' else 'div',
                    parentUid=parent,padding=0,tint='#111111',fontSize=20,event=node_event or {})
    one=[layer('open',30,20,event('overlay-open','overlay')),
         layer('momentary',230,20,event('overlay-open','overlay',trigger='hover')),
         layer('press',430,20,event('overlay-open','overlay',trigger='press')),
         layer('set',630,20,event('variable',variable='count',value='1')),
         layer('conditional',830,20,event('page',page='page-2',conditionKey='count',conditionValue='1',elsePageId='page-3',transition='dissolve',duration=60)),
         layer('toggle-on',30,100,event('change','toggle-off',transition='smart',duration=100)),
         layer('toggle-off',60,110,event('change','toggle-on',transition='smart',duration=100)),
         layer('drag',230,100,event('anchor','goal',trigger='drag')),
         layer('shortcut',430,100,event('anchor','goal',trigger='key',key='Ctrl+K')),
         layer('video',630,100,event('anchor','goal',trigger='video-end',videoUrl='https://example.com/movie.mp4')),
         layer('overlay',30,200,kind='Frame'),layer('close',30,200,event('overlay-close'),parent='overlay'),
         layer('gamepad',830,100,event('anchor','goal',trigger='key',key='Gamepad:0')),layer('goal',30,1250),layer('smart-jump',1030,20,event('page',page='page-2',transition='smart',duration=800)),layer('shared',1030,100)]
    two=[layer('shared',760,240),layer('back',30,20,event('back')),layer('navigate',230,20,event('page',page='page-3',trigger='delay',delay=1250))]
    three=[layer('Fallback destination',30,20,event('back'))]
    return dict(mobile=False,placement='canvas',pages=[
        dict(id='page-1',name='Home',height=2000,nodes=one),
        dict(id='page-2',name='Second',height=2000,nodes=two),
        dict(id='page-3',name='Third',height=2000,nodes=three)])


class ProtoTests(unittest.TestCase):
    def test_legacy_click_navigation(self):
        d=event_data({'event':{'targetType':'anchor','targetPageId':'page-1','targetId':'node-1'}})
        self.assertEqual((d['trigger'],d['targetId'],d['transition']),('click','node-1','instant'))

    def test_safe_media_and_external_urls(self):
        for url in ('javascript:alert(1)','//example.com','data:text/html,hello','https://user@host','https://[broken'):
            self.assertEqual(web_url(url),'')
        obj={'event':dict(targetType='back',trigger='video-end',videoUrl='https://example.com/movie.mp4?a=1&b=2')}
        self.assertIn('a=1&amp;b=2',video(obj))

    def test_exports_action_pairs_and_scopes(self):
        doc=render('Prototype',fixture())
        self.assertIn('panel-start',doc)
        self.assertIn('page-1/overlay',doc)
        self.assertIn('data-prototype',doc)
        self.assertIn('pointermove',doc)


if __name__=='__main__':
    Path(sys.argv[1]).write_text(render('Prototype',fixture()),encoding='utf-8')
