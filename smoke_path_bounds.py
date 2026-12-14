"""Drag an anchor outside its old object box, then verify the actual Pick grips."""
from PySide6.QtCore import QPointF, Qt
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest

exec(open('main.py',encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root=engine.rootObjects()[0]


def ev(script):
    expr=QQmlExpression(QQmlEngine.contextForObject(root),root,script)
    value,_=expr.evaluate()
    assert not expr.hasError(),expr.error()
    return value


def point(x,y):
    return ev(f'design.mapToItem(panel.contentItem,design.width*{x},design.height*{y})').toPoint()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def grip(name):
    i=next(i for i in walk(root.contentItem()) if i.objectName()=='pick-grip-'+name and i.isVisible())
    return i.mapToItem(root.contentItem(),QPointF(i.width()/2,i.height()/2)).toPoint()


ev('''{
    setup.close();layoutMode="Web app";templatesOpen=false;dockOpen=false;snapEnabled=false;
    shapes.append(Tools.copy({uid:"edited",kind:"Path",sx:.3,sy:.3,sw:.22,sh:.2,caption:"",padding:0,tint:"#fff",fill:"None",closed:true,points:"[[0,0],[1,0],[1,1],[0.4,0.85],[0,1]]"}));
    selectedShape=0;selection=[0];tool="Shape";
}''')
QTest.qWait(80)
QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,point(.3,.3))
QTest.mouseMove(root,point(.19,.20),60)
QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,point(.19,.20))
assert abs(ev('nodes()[0].sx')-.19)<.003
assert abs(ev('nodes()[0].sy')-.20)<.003
assert abs(ev('nodes()[0].sx+nodes()[0].sw')-.52)<.003
assert abs(ev('nodes()[0].sy+nodes()[0].sh')-.50)<.003
ev('tool="Select"');QTest.qWait(60)
assert (grip('tl')-point(.19,.20)).manhattanLength()<=2
assert (grip('br')-point(.52,.50)).manhattanLength()<=2
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert abs(ev('nodes()[0].sx')-.3)<1e-8
# Curve extrema differ from both the anchors and the control points.
assert abs(ev('Vector.bounds({closed:false,nodes:[Vector.node(0,0,undefined,undefined,0,2),Vector.node(1,0,1,2)]}).b')-1.5)<1e-8
print('Real Shape drag: resized model box and Pick grips follow moved node; undo and exact cubic bounds verified')


# The edited design in the screenshot contains separated outlines. Use the
# explicit node mode to trim one edge without deleting its parallel neighbor.
ev('''{
    shapes.clear();selection=[];selectedShape=-1;
    const base={kind:"Path",sx:.22,sw:.46,sh:.12,caption:"",padding:0,tint:"#fff",fill:"None",closed:true,points:"[[0,0],[1,0],[1,1],[0,1]]"};
    shapes.append(Tools.copy(Object.assign({},base,{uid:"upper",sy:.22})));
    shapes.append(Tools.copy(Object.assign({},base,{uid:"lower",sy:.36})));
    tool="Virtual Segment Delete";segmentBetweenNodes=true;
}''')
QTest.qWait(60)
QTest.mouseMove(root,point(.47,.34),30)
assert ev('segmentPreview.length===1')
QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,point(.47,.34))
assert ev('segmentStatus==="Removed 1 segment" && !nodes()[0].closed && nodes()[1].closed')
print('Node mode trims one separated outline and leaves the parallel shape unchanged')
