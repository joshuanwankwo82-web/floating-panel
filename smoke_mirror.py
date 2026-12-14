"""Real toolbar clicks; verify reflection of transformed geometry and groups."""
from PySide6.QtCore import QPointF, Qt
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest

exec(open('main.py',encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root=engine.rootObjects()[0]


def ev(script):
    expr=QQmlExpression(QQmlEngine.contextForObject(root),root,script)
    v,_=expr.evaluate()
    assert not expr.hasError(),expr.error()
    return v


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def button(axis):
    return next(i for i in walk(root.contentItem()) if i.objectName()==f'mirror-{axis}-button')


def click(axis):
    i=button(axis)
    assert i.isVisible()
    p=i.mapToItem(root.contentItem(),QPointF(i.width()/2,i.height()/2)).toPoint()
    QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,p)
    QTest.qWait(55)


def sample(i):
    return ev(f'{{const o=renderedObjects.itemAt({i});o.mapToItem(design,o.width*.2,o.height*.3)}}')


def center(i):
    return ev(f'{{const o=renderedObjects.itemAt({i});o.mapToItem(design,o.width/2,o.height/2)}}')


ev('''{
    setup.close();layoutMode="Web app";templatesOpen=false;dockOpen=false;tool="Select";
    const base={sx:.2,sy:.24,sw:.18,sh:.15,kind:"Rectangle",tint:"#fff",caption:"",padding:0};
    for(const n of [{uid:"a",angle:28,skew:12,skewY:9},{uid:"b",sx:.5,sy:.44}])
        shapes.append(Tools.copy(Object.assign({},base,n)));
}''')
QTest.qWait(70)
assert not button('horizontal').isVisible()
ev('selectedShape=0;selection=[0]');QTest.qWait(50)
pt=sample(0)
# Use the original box center, not the displaced center of the skewed ink.
cx=ev('(nodes()[0].sx+nodes()[0].sw/2)*design.width')
click('horizontal')
q=sample(0)
assert abs(q.x()-(2*cx-pt.x()))<.01 and abs(q.y()-pt.y())<.01
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert ev('nodes()[0].angle===28&&!nodes()[0].flipX')
ev('selectedShape=1;selection=[0,1];groupSelection()');QTest.qWait(50)
p0,p1=sample(0),sample(1)
cy=ev('(handleDrag.box.t+handleDrag.box.b)/2')
click('vertical')
for before,after in [(p0,sample(0)),(p1,sample(1))]:
    assert abs(after.y()-(2*cy-before.y()))<.01 and abs(after.x()-before.x())<.01
assert ev('nodes().slice(0,2).every(n=>n.flipY)')
ev('tool="Shape"');QTest.qWait(40)
assert not button('vertical').isVisible()
print('Mirror toolbar: selection visibility, horizontal reflected rotated/skewed object, group vertical reflection, undo')
