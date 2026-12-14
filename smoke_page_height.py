"""Qt drag/click tests for manual page height; run with QT_QPA_PLATFORM=offscreen."""
from PySide6.QtCore import QPoint, Qt
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest

exec(open('main.py', encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root = engine.rootObjects()[0]


def ev(script):
    expr = QQmlExpression(QQmlEngine.contextForObject(root), root, script)
    value, _ = expr.evaluate()
    assert not expr.hasError(), expr.error()
    return value


def grip():
    return ev('pageGrip.mapToItem(panel.contentItem,pageGrip.width/2,pageGrip.height/2)').toPoint()


ev('setup.close();layoutMode="Web app";projectName="Landing page";templatesOpen=false;dockOpen=false;tool="Select"')
ev('shapes.append(Tools.copy({uid:"hero",kind:"Rectangle",sx:.2,sy:.3,sw:.4,sh:.2,tint:"#ffffff",padding:0,caption:""}))')
QTest.qWait(80)
start_height = ev('contentHeightPx')
start = grip()
QTest.mouseClick(root, Qt.LeftButton, Qt.NoModifier, start)
assert ev('heightDialog.visible')
ev('heightDialog.reject()')
QTest.qWait(80)

undo_count = ev('past.length')
QTest.mousePress(root, Qt.LeftButton, Qt.NoModifier, start)
QTest.mouseMove(root, start+QPoint(0,10), 20)
QTest.qWait(40)
assert ev('contentHeightPx') > start_height
visible_drag_height = ev('contentHeightPx')
QTest.qWait(210)
assert ev('contentHeightPx') > visible_drag_height and ev('panY') < 0  # Edge scroll while holding.
QTest.mouseRelease(root, Qt.LeftButton, Qt.NoModifier, start+QPoint(0,10))
assert ev('past.length') == undo_count+1
assert abs(ev('nodes()[0].sy*contentHeightPx')-start_height*.3)<1e-6
assert abs(ev('nodes()[0].sh*contentHeightPx')-start_height*.2)<1e-6
QTest.keyClick(root, Qt.Key_Z, Qt.ControlModifier)
assert ev('contentHeightPx') == start_height
assert ev('nodes()[0].sy') == .3
print('Page height Qt smoke: click opens height dialog, drag expands, edge auto-scroll, layer position/size preserved, one-step undo')
