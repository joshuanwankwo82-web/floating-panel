"""Draw a shape, open the nested Outline menu, and apply/undo a width."""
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


def click_item(item):
    point=item.mapToItem(root.contentItem(),QPointF(item.width()/2,item.height()/2)).toPoint()
    QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,point)
    QTest.qWait(70)


ev('setup.close();layoutMode="Web app";tool="Rectangle";snapEnabled=false;templatesOpen=false;dockOpen=false')
QTest.qWait(60)
a,b=[ev(f'design.mapToItem(panel.contentItem,design.width*{x},design.height*{x})').toPoint() for x in (.25,.5)]
QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,a)
QTest.mouseMove(root,b,30)
QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,b)
assert ev('nodes().length===1&&nodes()[0].stroke===1&&nodes()[0].outline==="#000000"')
ev('tool="Select"')
QTest.mouseClick(root,Qt.RightButton,Qt.NoModifier,(a+b)/2)
QTest.qWait(70)
assert ev('pickOrderMenu.visible')
item=ev('{let target=null;for(let i=0;i<pickOrderMenu.count;i++){const item=pickOrderMenu.itemAt(i);if(item&&item.text==="Outline")target=item}target}')
click_item(item)
assert ev('outlineSizeMenu.visible&&outlineSizeMenu.count===6&&outlineSizeMenu.itemAt(0).checked')
click_item(ev('outlineSizeMenu.itemAt(5)'))
assert ev('nodes()[0].stroke===6&&!outlineSizeMenu.visible')
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert ev('nodes()[0].stroke===1')
print('New shape defaults to 1 px; right-click Outline opens a 1–6 px submenu; clicking 6 px applies, undo restores 1 px')
