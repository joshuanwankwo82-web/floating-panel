"""Run from this directory with QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software."""
from PySide6.QtCore import Qt
from PySide6.QtQml import QQmlExpression, QQmlEngine
from PySide6.QtTest import QTest

exec(open('main.py', encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root = engine.rootObjects()[0]


def ev(script):
    expr = QQmlExpression(QQmlEngine.contextForObject(root), root, script)
    value, _ = expr.evaluate()
    assert not expr.hasError(), expr.error()
    return value


def point(x, y):
    return ev(f'design.mapToItem(panel.contentItem, design.width*{x},design.height*{y})').toPoint()


def draw(*points):
    points = [point(*p) for p in points]
    QTest.mousePress(root, Qt.LeftButton, Qt.NoModifier, points[0])
    for p in points[1:]:
        QTest.mouseMove(root, p, 20)
    QTest.mouseRelease(root, Qt.LeftButton, Qt.NoModifier, points[-1])
    QTest.qWait(50)


def click(x, y):
    QTest.mouseClick(root, Qt.LeftButton, Qt.NoModifier, point(x, y), 30)


def setup(kind='Rectangle', angle=0):
    ev(f'shapes.clear();shapes.append(Tools.copy({{uid:"sample",kind:"{kind}",sx:.28,sy:.26,sw:.28,sh:.28,angle:{angle},stroke:3,corner:12,tint:"#426abc",caption:"",padding:0}}));selection=[];selectedShape=-1;cancelKnife()')
    QTest.qWait(60)


ev('setup.close();layoutMode="Web app";projectName="Knife smoke";templatesOpen=false;dockOpen=false;tool="Knife"')
setup('Rectangle', 18)
draw((.42,.12),(.42,.66))
assert ev('nodes().length') == 2, ev('knifeStatus')
assert ev('nodes().every(n=>n.kind==="Path"&&n.angle===0&&n.closed)')
QTest.keyClick(root, Qt.Key_Z, Qt.ControlModifier)
assert ev('nodes().length===1&&nodes()[0].angle===18')

setup('Ellipse')
ev('knifeMode="Freehand";knifeSpan="Gap"')
draw((.40,.12),(.44,.29),(.38,.37),(.44,.45),(.41,.66))
assert ev('nodes().length===2&&nodes().every(n=>JSON.parse(n.points).length>10)'), ev('knifeStatus')

setup()
ev('knifeMode="Bézier";knifeSpan="Overlap";knifeOutline=true')
click(.39,.13)
draw((.46,.39),(.52,.45))
click(.39,.65)
assert ev('knifeAnchors.length===3&&nodes().length===1')
QTest.keyClick(root, Qt.Key_Return)
assert ev('nodes().length>=4&&nodes().every(n=>n.stroke===0)'), ev('knifeStatus')

setup()
ev('knifeMode="2-point";knifeSpan="None";knifeOutline=false;knifeClose=false')
click(.42,.14)
QTest.keyClick(root, Qt.Key_Escape)
assert ev('knifeAnchors.length===0&&nodes().length===1')
click(.42,.14)
click(.42,.66)
assert ev('nodes().length===2&&nodes().every(n=>!n.closed)')

# A selection limits the cut, and its replacement pieces stay in layer order.
setup()
ev('knifeClose=true;shapes.append(Tools.copy(Object.assign({},nodes()[0],{uid:"unselected"})));selection=[0];selectedShape=0')
QTest.qWait(60)
draw((.42,.12),(.42,.66))
assert ev('nodes().length===3&&nodes()[2].uid==="unselected"&&nodes()[2].kind==="Rectangle"&&selection.length===2')

print('Knife Qt smoke: rotated shape, undo, freehand gap, Bézier overlap and outlines, Esc, 2-click and open edges')
