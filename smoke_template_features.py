"""Shared controls on a real template and its editable live label."""
import json
from PySide6.QtCore import QPointF, Qt
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest
from export_design import render

exec(open('main.py',encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root=engine.rootObjects()[0]


def ev(script):
    expr=QQmlExpression(QQmlEngine.contextForObject(root),root,script)
    v,_=expr.evaluate()
    assert not expr.hasError(),expr.error()
    return v


def point(x,y):
    return ev(f'design.mapToItem(panel.contentItem,design.width*{x},design.height*{y})').toPoint()


def click(item):
    p=item.mapToItem(root.contentItem(),QPointF(item.width()/2,item.height()/2)).toPoint()
    QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,p)
    QTest.qWait(55)


ev('setup.close();layoutMode="Web app";projectName="Templates";templatesOpen=false;dockOpen=false;addTemplate("button-primary",.3,.25)')
QTest.qWait(80)
assert ev('nodes().length>=2&&nodes().some(o=>o.kind==="Text"&&o.caption==="Save changes")')
# Background, live label, and every other visible part belong to one instance.
ev('selectTemplateParts()')
assert ev('selection.length===nodes().length&&new Set(nodes().map(o=>o.templateUid)).size===1')
ev('setOutlineSize(2);rotateSelectionTo(45);mirrorSelection(true)')
assert ev('nodes().every(o=>o.flipX&&o.angle===45)&&nodes().every(o=>Math.abs(outlineWidth(o)-2)<.01)')
QTest.keyClick(root,Qt.Key_Right)
assert ev('nodes().some(o=>o.kind==="Text"&&o.caption==="Save changes"&&o.textStroke===2)')
html=render('Templates',{'items':json.loads(ev('JSON.stringify(nodes())')),'height':810,'mobile':False})
assert '<button ' in html and 'Save changes' in html and '-webkit-text-stroke:2.0px' in html
# Duplicating the whole template creates a separate selectable instance.
ev('duplicateObjects()');QTest.qWait(45)
assert ev('new Set(nodes().map(o=>o.templateUid)).size===2&&templatePartIndices().length===nodes().length/2')
# Select just the live label and use the actual context submenu.
ev('{const tops=nodes().map((o,i)=>o.kind==="Text"?i:-1);selectedShape=Math.max(...tops);selection=[selectedShape];rotateSelectionTo(0);mirrorSelection(true)}')
QTest.qWait(55)
pt=ev('''{const i=renderedObjects.itemAt(selectedShape),b=i.textInkBounds;i.mapToItem(panel.contentItem,b.x+b.width/2,b.y+b.height/2)}''').toPoint()
QTest.mouseClick(root,Qt.RightButton,Qt.NoModifier,pt)
QTest.qWait(60)
assert ev('pickOrderMenu.visible&&nodes()[selectedShape].kind==="Text"')
item=ev('{let target=null;for(let i=0;i<pickOrderMenu.count;i++){const item=pickOrderMenu.itemAt(i);if(item&&item.text==="Outline")target=item}target}')
click(item)
assert ev('outlineSizeMenu.visible')
click(ev('outlineSizeMenu.itemAt(2)'))
assert ev('nodes()[selectedShape].textStroke===3&&nodes()[selectedShape].stroke===0')
ev('beginTextEdit(selectedShape,true)')
QTest.qWait(60)
QTest.keyClick(root,Qt.Key_A,Qt.ControlModifier)
QTest.keyClick(root,Qt.Key_X)
QTest.keyClick(root,Qt.Key_Return,Qt.ControlModifier)
assert ev('nodes()[selectedShape].kind==="Text"&&nodes()[selectedShape].caption==="x"&&nodes()[selectedShape].textStroke===3')
print('Template: independent text outline menu, live label editing, shared rotation/mirror/nudge, semantic HTML, isolated duplicate')

# An SVG companion can be styled independently and still export inside a native control.
ev('addTemplate("button-icon-label",.62,.52)')
QTest.qWait(50)
ev('{const ids=templatePartIndices();selectedShape=ids.find(i=>shapes.get(i).kind==="Icon");selection=[selectedShape];setOutlineSize(6);rotateSelectionTo(-45);mirrorSelection(false)}')
assert ev('nodes()[selectedShape].kind==="Icon"&&nodes()[selectedShape].flipY&&Math.abs(outlineWidth(nodes()[selectedShape])-6)<.01')
html=render('Templates',{'items':json.loads(ev('JSON.stringify(nodes())')),'height':810,'mobile':False})
assert 'scale(1,-1)' in html and 'rotate(-45.0deg)' in html and 'template-lucide' in html
print('Template icon stays SVG with its own outline width and export transform')
