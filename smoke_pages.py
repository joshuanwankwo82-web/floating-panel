"""Qt page switching, Actions menu, saved metadata and an HTML navigation fixture."""
import json
import sys
from pathlib import Path
from PySide6.QtCore import QObject, Qt, QUrl
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest
from export_design import render

exec(open('main.py',encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root=engine.rootObjects()[0]


def ev(script):
    expr=QQmlExpression(QQmlEngine.contextForObject(root),root,script)
    value,_=expr.evaluate()
    assert not expr.hasError(),expr.error()
    return value


ev('''setup.close();layoutMode="Web app";tool="Select";templatesOpen=false;dockOpen=false;
function add(c,x,y){shapes.append(Tools.copy({uid:"node-"+(++serial),kind:"Text",label:c,caption:c,semantic:"button",fontSize:25,padding:0,tint:"#111111",sx:x,sy:y,sw:.19,sh:.04}))}''')
# Expressions have separate function scopes; install fixture nodes directly on each page.
add='''function add(c,x,y){shapes.append(Tools.copy({uid:"node-"+(++serial),kind:"Text",label:c,caption:c,semantic:"button",fontSize:25,padding:0,tint:"#111111",sx:x,sy:y,sw:.19,sh:.04}))}'''
ev(add+'''setContentHeight(2400);add('Jump down',.06,.04);add('Go to page two',.28,.04);add('Page two details',.50,.04);add('Page one target',.06,.5);''')
ev('addPage("Details")')
assert ev('shapes.count===0 && activePage===1 && contentHeightPx===810')
assert root.findChild(QObject,'pageSelector').property('currentIndex')==1
ev(add+'''setContentHeight(2500);add('Go home',.06,.04);add('Details target',.06,.5);saveLabel('node-5','Go home',{trigger:'click',targetType:'page',targetPageId:'page-1',targetId:'page-1'},{},{});switchPage(0);''')
assert ev('shapes.count===4 && contentHeightPx===2400 && serial===6')
# Open Actions through the canvas context menu and use its target selectors.
ev("selectedShape=0;selection=[0]")
QTest.qWait(200)
p=ev('design.mapToItem(panel.contentItem,design.width*.065,design.height*.043)').toPoint()
QTest.mouseClick(root,Qt.MouseButton.RightButton,Qt.KeyboardModifier.NoModifier,p)
QTest.qWait(140)
menu=root.findChild(QObject,'pickOrderMenu')
assert menu.property('visible') and ev('selectedShape===0')
ev('pickOrderMenu.itemAt(0).triggered();pickOrderMenu.close()')
dialog=root.findChild(QObject,'itemLabelDialog')
assert dialog.property('visible')
root.findChild(QObject,'itemLabelName').setProperty('text','Jump below the fold')
ev('actionEditor.set("targetType","link")')
assert ev('!actionEditor.valid')
assert root.findChild(QObject,'actionProblem').property('visible')
assert not ev('labelDialog.standardButton(Dialog.Ok).enabled')
ev('actionEditor.setTrigger("hover")')
assert ev('actionEditor.actionOptions.length===3 && !actionEditor.action')
ev('actionEditor.setTrigger("double-click");actionEditor.set("targetType","anchor")')
QTest.qWait(50)
assert ev('actionEditor.itemChoices.length===4')

def find_visual(item,name):
    if item.objectName()==name:return item
    return next((result for child in item.childItems() if (result:=find_visual(child,name)) is not None),None)

anchor=root.findChild(QObject,'action-targetId') or find_visual(root.contentItem(),'action-targetId')
assert anchor is not None
anchor.setProperty('currentIndex',3)
anchor.activated.emit(3)
assert ev('actionEditor.targetItemId==="node-4" && actionEditor.valid')
dialog.accept()
assert ev('JSON.parse(shapes.get(0).eventJson).targetId==="node-4" && JSON.parse(shapes.get(0).eventJson).trigger==="double-click"')
ev('openLabelDialog()')
tabs=root.findChild(QObject,'actionTabs');tabs.setProperty('currentIndex',1)
root.findChild(QObject,'behaviourInitialState').setProperty('currentIndex',2)
root.findChild(QObject,'behaviourPosition').setProperty('currentIndex',2)
root.findChild(QObject,'behaviourWidth').setProperty('currentIndex',3)
dialog.accept()
assert ev('JSON.parse(shapes.get(0).behaviourJson).state==="error" && JSON.parse(shapes.get(0).behaviourJson).position==="sticky"')
ev('saveLabel("node-2","Go to page two",{trigger:"click",targetType:"page",targetPageId:"page-2",targetId:"page-2"},{},{});saveLabel("node-3","Page two details",{trigger:"pointer-enter",targetType:"anchor",targetPageId:"page-2",targetId:"node-6"},{},{});switchPage(1);switchPage(0)')
assert ev('savedPages()[0].nodes[0].event.targetType==="anchor" && savedPages()[0].nodes[0].behaviour.width==="fixed" && savedPages()[1].nodes[0].event.targetPageId==="page-1"')
if len(sys.argv)>1:
    pages=json.loads(ev('JSON.stringify(savedPages())'))
    Path(sys.argv[1]).write_text(render('Page navigation',dict(placement='canvas',mobile=False,pages=pages)),encoding='utf-8')
    path=QUrl.fromLocalFile(sys.argv[1]+'.json')
    doc=dict(version=1,name='Page navigation',mode='Web app',nodes=pages[0]['nodes'],pages=pages,activePageId='page-2',serial=6)
    assert not exporter.saveProject(json.dumps(doc),path)
    assert json.loads(exporter.openProject(path))==doc
print('Actions tabs, saved element behaviour, independent canvases and heights, per-page navigation metadata, project round-trip verified')
