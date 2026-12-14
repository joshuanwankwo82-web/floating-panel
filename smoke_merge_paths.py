"""Select fragments on canvas, right-click in the interior, and weld them."""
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


def p(x,y):
    return ev(f'design.mapToItem(panel.contentItem,design.width*{x},design.height*{y})').toPoint()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


ev('''{
    setup.close();layoutMode="Web app";templatesOpen=false;dockOpen=false;tool="Select";snapEnabled=false;
    const style={kind:"Path",stroke:3,fill:"None",caption:"",tint:"#fff",padding:0};
    const parts=[
        [[.22,.24],[.39,.24],[.39,.36]],[[.43,.40],[.47,.40],[.47,.37],[.64,.37],[.64,.59]],
        [[.64,.59],[.51,.59],[.51,.64],[.43,.64]],[[.33,.54],[.33,.46],[.22,.46],[.22,.24]]];
    for(let i=0;i<parts.length;i++)shapes.append(Tools.copy(Object.assign({},style,Gesture.path(parts[i],false),{uid:"line"+i})));
    const w=gridSpec.w,h=contentHeightPx;
    function appendCurve(uid,from,c1,c2,to){
        const cmd=[["M",from[0]*w,from[1]*h],["C",c1[0]*w,c1[1]*h,c2[0]*w,c2[1]*h,to[0]*w,to[1]*h]];
        const g=Gesture.path([from,to],false),v=design.segmentVector(cmd,g,w,h,false);
        shapes.append(Tools.copy(Object.assign({},style,g,{uid:uid,vector:v})));
    }
    appendCurve("topArc",[.39,.36],[.39,.385],[.405,.40],[.43,.40]);
    appendCurve("bottomArc",[.43,.64],[.42,.82],[.22,.68],[.33,.54]);
}''')
QTest.qWait(80)
QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,p(.16,.18))
QTest.mouseMove(root,p(.69,.78),50)
QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,p(.69,.78))
assert ev('selection.length===6')
# Click inside the overall selection but outside every individual path box.
QTest.mouseClick(root,Qt.RightButton,Qt.NoModifier,p(.45,.5))
QTest.qWait(70)
assert ev('pickOrderMenu.visible&&selection.length===6')
menu=next(i for i in walk(root.contentItem()) if i.objectName()=='merge-paths-menu-item')
assert menu.isVisible()
point=menu.mapToItem(root.contentItem(),QPointF(menu.width()/2,menu.height()/2)).toPoint()
QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,point)
QTest.qWait(60)
assert ev('nodes().length===1&&nodes()[0].closed&&selectedShape===0&&Vector.read(nodes()[0]).nodes.filter(p=>!!p.outgoing).length===2')
# The welded path is one Shape-editable contour, not a group of fragments.
ev('tool="Shape"')
QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,p(.22,.24))
QTest.mouseMove(root,p(.18,.20),40)
QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,p(.18,.20))
assert ev('nodes().length===1&&nodes()[0].sx<.19')
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert ev('nodes().length===6')
print('Real Qt: marquee, right-click inside the selection, Merge paths, edit welded outline with Shape, undo')

# Full workflow: trim the two interior intervals of overlapping rectangles,
# then weld the two surviving outlines into one closed vector.
ev('''{
    shapes.clear();selection=[];selectedShape=-1;tool="Virtual Segment Delete";
    const style={kind:"Rectangle",sw:.30,sh:.24,tint:"#fff",caption:"",padding:0,fill:"None",stroke:2};
    shapes.append(Tools.copy(Object.assign({},style,{uid:"a",sx:.20,sy:.21})));
    shapes.append(Tools.copy(Object.assign({},style,{uid:"b",sx:.38,sy:.34})));
}''')
QTest.qWait(50)
QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,p(.42,.30))
QTest.mouseMove(root,p(.45,.48),50)
QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,p(.45,.48))
assert ev('nodes().length===2&&nodes().every(n=>n.kind==="Path"&&!n.closed)')
ev('tool="Select";selectedShape=0;selection=[0,1];mergeSelection()')
assert ev('nodes().length===1&&nodes()[0].closed&&Vector.read(nodes()[0]).nodes.length===8')
print('Full Segment Delete → Merge workflow yields one closed eight-node silhouette')

# A failed automatic merge hands the selected fragments to Shape for manual welding.
ev('''{
    shapes.clear();tool="Select";
    const style={kind:"Path",stroke:1,fill:"None",caption:"",tint:"#fff",padding:0};
    const parts=[[[.25,.27],[.42,.27],[.42,.43]],[[.48,.47],[.48,.63],[.25,.63],[.25,.33]]];
    for(let i=0;i<parts.length;i++)shapes.append(Tools.copy(Object.assign({},style,Gesture.path(parts[i],false),{uid:"manual"+i})));
    selectedShape=0;selection=[0,1];
}''')
QTest.qWait(60)
QTest.mouseClick(root,Qt.RightButton,Qt.NoModifier,p(.35,.47))
QTest.qWait(60)
menu=next(i for i in walk(root.contentItem()) if i.objectName()=='merge-paths-menu-item')
QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,menu.mapToItem(root.contentItem(),QPointF(menu.width()/2,menu.height()/2)).toPoint())
QTest.qWait(60)
assert ev('manualMerging&&joinPointer.endpoints.length===4&&nodes().length===2')


def drag(a,b):
    QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,a)
    QTest.mouseMove(root,b,45)
    assert ev('!!joinPointer.target')
    QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,b)
    QTest.qWait(60)


drag(p(.42,.43),p(.48,.47))
assert ev('nodes().length===1&&!nodes()[0].closed&&joinPointer.endpoints.length===2')
drag(p(.25,.33),p(.25,.27))
assert ev('nodes().length===1&&nodes()[0].closed&&!manualMerging&&Vector.read(nodes()[0]).nodes.length===5')
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert ev('nodes().length===1&&!nodes()[0].closed')
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert ev('nodes().length===2')
print('Manual weld: right-click fallback, drag two pieces together, drag the remaining ends to close, undo both joins')
