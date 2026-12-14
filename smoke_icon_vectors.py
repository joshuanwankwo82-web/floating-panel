"""Actual Segment Delete gesture on a native library icon; conversion and undo."""
from PySide6.QtCore import Qt
from PySide6.QtQml import QQmlExpression, QQmlEngine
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


ev('''{
    setup.close();layoutMode="Web app";templatesOpen=false;dockOpen=false;tool="Virtual Segment Delete";
    const h=.24*gridSpec.w/contentHeightPx;
    shapes.append(Tools.copy({uid:"plus",kind:"Icon",assetSvg:'<line x1="5" x2="19" y1="12" y2="12"/><line x1="12" x2="12" y1="5" y2="19"/>',assetName:"plus",sx:.38,sy:.5-h/2,sw:.24,sh:h,tint:"#141414",stroke:2,caption:"",padding:0}));
}''')
QTest.qWait(70)
QTest.mouseMove(root,point(.55,.5),40)
assert ev('segmentPreview.length===1&&nodes()[0].kind==="Icon"')
QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,point(.55,.5))
assert ev('segmentStatus==="Removed 1 segment"&&nodes().length===2&&nodes().every(n=>n.kind==="Path"&&!n.closed&&n.stroke>0)')
assert ev('nodes().every(n=>n.sx+n.sw<.551)')
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert ev('nodes().length===1&&nodes()[0].kind==="Icon"&&nodes()[0].assetName==="plus"')
ev('''tool="Select";selection=[0];selectedShape=0;shapes.set(0,{angle:30,assetSvg:'<circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-6"/>',assetName:"circle-check"})''')
QTest.qWait(60)
QTest.keyClick(root,Qt.Key_Q,Qt.ControlModifier)
assert ev('nodes().length===2&&nodes().every(n=>n.kind==="Path"&&n.angle===0)&&nodes().some(n=>Vector.read(n).nodes.some(p=>!!p.outgoing))')
print('Qt icon vectors: direct trimming, undo to library icon, rotated SVG conversion and editable cubic handles')
