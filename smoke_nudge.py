"""Qt arrow-key placement, group movement, undo and text caret guards."""
from PySide6.QtCore import QObject, Qt
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest

exec(open('main.py',encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root=engine.rootObjects()[0]


def ev(script):
    expr=QQmlExpression(QQmlEngine.contextForObject(root),root,script)
    value,_=expr.evaluate()
    assert not expr.hasError(),expr.error()
    return value


ev('''{
    setup.close();layoutMode="Web app";templatesOpen=false;dockOpen=false;tool="Select";setContentHeight(1440);
    const base={sx:.2,sy:.3,sw:.2,sh:.15,kind:"Rectangle",tint:"#fff",caption:"",padding:0};
    for(const n of [{uid:"g",kind:"Group"},{uid:"a",groupUid:"g"},{uid:"b",groupUid:"g",sx:.4},{uid:"t",kind:"Text",caption:"ABC"}])
        shapes.append(Tools.copy(Object.assign({},base,n)));
    selectedShape=0;selection=[0];
}''')
QTest.qWait(60)
QTest.keyClick(root,Qt.Key_Right)
QTest.keyClick(root,Qt.Key_Up,Qt.ShiftModifier)
assert ev('nodes().slice(1,3).every((o,i)=>Math.abs((o.sx-(i?.4:.2))*gridSpec.w-1)<1e-6&&Math.abs((o.sy-.3)*contentHeightPx+10)<1e-6)')
assert ev('nodes()[3].sx===.2&&nodes()[3].sy===.3')
QTest.keyClick(root,Qt.Key_Left)
QTest.keyClick(root,Qt.Key_Down)
assert ev('Math.abs(nodes()[1].sx-.2)<1e-8&&Math.abs((nodes()[1].sy-.3)*contentHeightPx+9)<1e-6')
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert ev('Math.abs((nodes()[1].sy-.3)*contentHeightPx+10)<1e-6')
ev('selectedShape=1;selection=[1]')
def field_in(item):
    if item.objectName()=='position-x':return item
    return next((f for child in item.childItems() if (f:=field_in(child)) is not None),None)
field=field_in(root.contentItem())
assert field.property('text')=='288'
field.forceActiveFocus()
QTest.keyClick(root,Qt.Key_A,Qt.ControlModifier)
for key in [Qt.Key_3,Qt.Key_2,Qt.Key_1,Qt.Key_Period,Qt.Key_5]:QTest.keyClick(root,key)
QTest.keyClick(root,Qt.Key_Return)
assert ev('Math.abs(nodes()[1].sx*gridSpec.w-321.5)<1e-8')
assert field.property('text')=='321.5'
ev('undo();selectedShape=1;selection=[1]')
assert field.property('text')=='288'
print('X placement field follows selection, commits fractional canvas coordinates and tracks undo')
ev('beginTextEdit(3,true)')
QTest.qWait(70)
QTest.keyClick(root,Qt.Key_End)
QTest.keyClick(root,Qt.Key_Left)
QTest.keyClick(root,Qt.Key_X)
assert ev('nodes()[3].sx===.2&&nodes()[3].caption==="ABxC"')
print('Arrow keys: 1px, Shift+arrow 10px, both group members, extended artboard, undo, text caret unaffected')
