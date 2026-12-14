"""Bend live text with Shape, move with Pick, edit the caption, and undo."""
from PySide6.QtCore import Qt
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest

exec(open('main.py',encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root=engine.rootObjects()[0]


def ev(script):
    e=QQmlExpression(QQmlEngine.contextForObject(root),root,script)
    result,_=e.evaluate()
    assert not e.hasError(),e.error()
    return result


def drag(a,b):
    QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,a)
    QTest.mouseMove(root,b,50)
    QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,b)
    QTest.qWait(80)


def ink_center():
    return ev('{const item=renderedObjects.itemAt(0),r=item.textInkBounds;item.mapToItem(panel.contentItem,r.x+r.width/2,r.y+r.height/2)}').toPoint()


ev('''{
    setup.close();layoutMode="Web app";templatesOpen=false;dockOpen=false;snapEnabled=false;
    shapes.append(Tools.copy({uid:"curve",kind:"Text",sx:.25,sy:.35,sw:.3,sh:.1,caption:"Curve this text",padding:0,tint:"#111111",fontSize:48,autoText:true}));
    selectedShape=0;selection=[0];fitPointText(0);tool="Shape";
}''')
QTest.qWait(80)
from PySide6.QtCore import QPoint
p=ink_center()
drag(p,p+QPoint(0,-54))
assert ev('nodes()[0].kind==="Text"&&nodes()[0].textCurve<-40'),ev('JSON.stringify(nodes()[0])')
assert ev('renderedObjects.itemAt(0).textInkBounds.y<0')
def curve_handle():
    return ev('{const o=renderedObjects.itemAt(0);o.mapToItem(panel.contentItem,o.curveCenter.x,o.curveCenter.y)}').toPoint()

original_x,original_y,bend=[ev('nodes()[0].'+key) for key in ('sx','sy','textCurve')]
original_width=ev('renderedObjects.itemAt(0).textInkBounds.width')
h=curve_handle()
drag(h,h+QPoint(54,0))
wide=ev('nodes()[0].textTracking')
assert wide>4 and ev('renderedObjects.itemAt(0).textInkBounds.width')>original_width+25
assert abs(ev('nodes()[0].textCurve')-bend)<1e-8
assert ev('nodes()[0].sx')==original_x and ev('nodes()[0].sy')==original_y
h=curve_handle()
drag(h,h-QPoint(30,0))
assert 0<ev('nodes()[0].textTracking')<wide
assert abs(ev('nodes()[0].textCurve')-bend)<1e-8
assert ev('nodes()[0].sx')==original_x and ev('nodes()[0].sy')==original_y
print('Curve handle right/left changes uniform tracking and ink width without moving the text or changing the bend')
ev('tool="Select"');QTest.qWait(60)
def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)

assert not any(i.isVisible() and i.objectName()=='object-corner-marker' for i in walk(root.contentItem()))
assert sum(i.isVisible() and i.objectName().startswith('pick-grip-') for i in walk(root.contentItem()))==8
p=ink_center();start=ev('nodes()[0].sx')
drag(p,p+QPoint(57,12))
assert ev('nodes()[0].sx')>start+.04
assert ev('nodes()[0].textCurve<-40')
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert abs(ev('nodes()[0].sx')-start)<1e-8
QTest.mouseDClick(root,Qt.LeftButton,Qt.NoModifier,ink_center())
QTest.qWait(90)
assert ev('editingTextUid==="curve"')
QTest.keyClick(root,Qt.Key_A,Qt.ControlModifier)
QTest.keyClick(root,Qt.Key_Z)
QTest.keyClick(root,Qt.Key_Return,Qt.ControlModifier)
assert ev('nodes()[0].caption==="z"&&nodes()[0].textCurve<-40&&!editingTextUid')
print('Shape bends live text, Pick follows and moves its ink bounds, double-click edits the live caption, undo works')

# Handle editing works even when the center of the guide has no glyph to hit.
ev('tool="Shape"');QTest.qWait(50)
h=ev('{const o=renderedObjects.itemAt(0);o.mapToItem(panel.contentItem,o.curveCenter.x,o.curveCenter.y)}').toPoint()
old=ev('nodes()[0].textCurve')
drag(h,h+QPoint(0,18))
assert ev('nodes()[0].textCurve')>old+10

from export_design import render
import json
html=render('Curve',{'items':json.loads(ev('JSON.stringify(nodes())')),'height':810,'mobile':False})
assert '<textPath href="#live-curve-1-0"' in html and '>z</textPath>' in html and 'letter-spacing:'+str(ev('nodes()[0].textTracking'))+'px' in html

ev('responsivePreview=true');QTest.qWait(60);ev('responsivePreview=false')
ev('tool="Select";addTemplate("button-primary",.52,.35)');QTest.qWait(60)
ev('tool="Shape"');QTest.qWait(50)
p=ev('{const i=nodes().findIndex(o=>o.kind==="Text"&&o.templateNode),o=renderedObjects.itemAt(i),r=o.textInkBounds; o.mapToItem(panel.contentItem,r.x+r.width/2,r.y+r.height/2)}').toPoint()
drag(p,p+QPoint(0,-25))
assert ev('nodes().some(o=>o.kind==="Text"&&o.templateNode&&o.textCurve<0)&&nodes().some(o=>o.uiType==="template-background")')
print('Curve handle, SVG textPath export, responsive preview and an independent live template label verified')
