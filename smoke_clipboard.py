"""Clipboard gesture and editable layer relationship checks."""
from PySide6.QtCore import Qt
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest

exec(open('main.py', encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root = engine.rootObjects()[0]


def ev(script):
    expr = QQmlExpression(QQmlEngine.contextForObject(root), root, script)
    value, _ = expr.evaluate()
    assert not expr.hasError(), expr.error()
    return value


def ctrl(key):
    QTest.keyClick(root, key, Qt.ControlModifier)
    QTest.qWait(40)


ev('setup.close();layoutMode="Web app";projectName="Clipboard";templatesOpen=false;dockOpen=false;tool="Select"')
ev('''{
    const base={sx:.2,sy:.3,sw:.2,sh:.08,tint:"#ffffff",padding:0,caption:""}
    const append=o=>shapes.append(Tools.copy(Object.assign({},base,o)))
    append({uid:"node-1",kind:"Group"})
    append({uid:"node-2",kind:"Rectangle",groupUid:"node-1",companionUid:"node-3"})
    append({uid:"node-3",kind:"Text",groupUid:"node-1",parentUid:"node-2",companionUid:"node-2",caption:"Label"})
    selectedShape=0;selection=[0]
}''')
QTest.qWait(80)
ctrl(Qt.Key_C)
assert ev('objectClipboard.hasLayers&&nodes().length===3')
ctrl(Qt.Key_V)
assert ev('''{const n=nodes();n.length===6&&new Set(n.map(o=>o.uid)).size===6&&
    n[4].groupUid===n[3].uid&&n[5].groupUid===n[3].uid&&n[5].parentUid===n[4].uid&&
    n[4].companionUid===n[5].uid&&n[5].companionUid===n[4].uid&&selectedShape===3&&n[4].sx>n[1].sx}''')
ctrl(Qt.Key_D)
assert ev('nodes().length===9&&selectedShape===6&&nodes()[7].sx>nodes()[4].sx')
ctrl(Qt.Key_Z)
assert ev('nodes().length===6')
ctrl(Qt.Key_Z)
assert ev('nodes().length===3')
ctrl(Qt.Key_V)
assert ev('nodes().length===6')  # Duplicate/undo did not replace the clipboard.

app.clipboard().setText('Native text')
QTest.qWait(20)
assert not ev('objectClipboard.hasLayers')
ev('beginTextEdit(5,true)')
QTest.qWait(80)
ctrl(Qt.Key_A)
ctrl(Qt.Key_V)
assert ev('nodes().length===6&&nodes()[5].caption==="Native text"')
app.clipboard().clear()
print('Clipboard Qt smoke: native copy/paste, fresh IDs, group/parent/companion links, duplicate, undo, and text paste')
