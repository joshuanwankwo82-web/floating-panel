"""Editor authoring and report export for a grayscale starter and page presets."""
import json
import tempfile
from pathlib import Path
from PySide6.QtCore import QObject,QUrl
from PySide6.QtQml import QQmlEngine,QQmlExpression
from PySide6.QtTest import QTest

exec(open('main.py',encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root=engine.rootObjects()[0]


def ev(script):
    expr=QQmlExpression(QQmlEngine.contextForObject(root),root,script)
    data,_=expr.evaluate();assert not expr.hasError(),expr.error()
    return data


ev('setup.close();layoutMode="Web app";addTemplate("wire-start",-1,-1)')
assert ev('shapes.count>=24&&contentHeightPx>810')
assert ev('savedPages()[0].nodes.some(o=>o.handoff.profile==="grid")&&savedPages()[0].nodes.some(o=>o.handoff.profile==="form")')
ev('addPage("Tablet");setFramePreset(768)')
assert ev('gridSpec.w===768&&gridSpec.cols===8&&contentHeightPx===1024')
ev('addTemplate("wire-hero",-1,-1);selectedShape=0;selection=[0];openLabelDialog()')
root.findChild(QObject,'actionTabs').setProperty('currentIndex',2)
profile=root.findChild(QObject,'handoffProfile');assert profile and profile.property('visible')
profile.setProperty('currentIndex',1);QTest.qWait(50)
root.findChild(QObject,'itemLabelDialog').accept()
assert ev('savedPages()[1].nodes[0].handoff.profile==="navigation"')
ev('switchPage(0)');assert ev('gridSpec.w===1440')
ev('switchPage(1)');assert ev('gridSpec.w===768&&savedPages()[1].width===768')
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'report.html'
    assert exporter.saveHandoff('Starter',ev('JSON.stringify(savedPages())'),QUrl.fromLocalFile(str(path)))=='Developer handoff exported'
    assert 'Tablet' in path.read_text() and '768' in path.read_text()
print('Qt: grayscale starter templates, viewport presets, Handoff tab editing and standalone report export verified')
