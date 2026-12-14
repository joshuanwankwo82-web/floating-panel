"""Live network integration: an uncached Google symbol and Google Font."""
import json
from PySide6.QtCore import QObject, QPointF, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest
from export_design import render

exec(open('main.py',encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root=engine.rootObjects()[0]


def ev(script):
    expr=QQmlExpression(QQmlEngine.contextForObject(root),root,script)
    v,_=expr.evaluate()
    assert not expr.hasError(),expr.error()
    return v


def wait_until(ok):
    for _ in range(220):
        if ok():return
        QTest.qWait(100)
    raise AssertionError('Google asset request did not complete')


symbols,fonts,previews=[],[],[]
asset_controller.symbolPreview.connect(lambda name,geo:previews.append(name) if geo else None)
asset_controller.fetched.connect(lambda data,error:symbols.append((data,error)))
asset_controller.fontReady.connect(lambda family,error:fonts.append((family,error)) if family=="Manrope" else None)
ev('setup.close();layoutMode="Web app";tool="Select";templatesOpen=false;dockOpen=false;addTemplate("button-icon-label",.3,.25)')
assert ev('nodes().some(o=>o.kind==="Icon"&&o.assetProvider==="google-material")')
asset_controller.fetch('rocket_launch')
wait_until(lambda:bool(symbols))
raw,error=symbols[-1]
assert not error,error
symbol=json.loads(raw)
assert symbol['name']=='rocket_launch' and 'fill="currentColor"' in symbol['geometry']
assert not asset_controller.path(symbol['geometry']) and asset_controller.filledPath(symbol['geometry'])
ev('selection=[];selectedShape=-1;dockOpen=true;dockTab=3')
font_button=root.findChild(QObject,"googleFontsTopBar")
assert not font_button.property('visible')
search=root.findChild(QObject,"iconSearch")
search.setProperty('text','rocket launch')

def find_tile(item):
    if item.objectName()=='symbol-tile-rocket_launch':return item
    for child in item.childItems():
        if (found:=find_tile(child)) is not None:return found

def tile_ready():
    tile=find_tile(root.contentItem())
    return tile if tile is not None and tile.property('geometry') else None

wait_until(tile_ready)
tile=tile_ready()
start=tile.mapToScene(QPointF(tile.width()/2,30)).toPoint()
end=ev('design.mapToItem(panel.contentItem,design.width*.55,design.height*.42)').toPoint()
QTest.mousePress(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,start)
for i in range(1,16):
    QTest.mouseMove(root,start+(end-start)*i/15,15)
QTest.mouseRelease(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,end)
assert ev('nodes().some(o=>o.assetName==="rocket_launch"&&o.assetProvider==="google-material")')
ev('selectedShape=nodes().findIndex(o=>o.kind==="Text");selection=[selectedShape]')
assert font_button.property('visible')
picker=root.findChild(QObject,"googleFontPicker")
assert picker is not None
picker.open()
QTest.qWait(300)
assert picker.property('opened')
styles=root.findChild(QObject,"googleFontStyles")
assert styles.property('count')>1
picker.close()
ev('selectedShape=nodes().findIndex(o=>o.kind==="Text");selection=[selectedShape];chooseGoogleFont("Manrope",700,false)')
wait_until(lambda:bool(fonts))
assert fonts[0]==('Manrope',''),fonts
assert 'Manrope' in QFontDatabase.families()
wait_until(lambda: "search" in previews and asset_controller.fontLoaded("Roboto",400,False))
assert ev('nodes()[selectedShape].family==="Manrope"&&nodes()[selectedShape].fontSource==="google"&&nodes()[selectedShape].weight===700&&nodes()[selectedShape].kind==="Text"')
html=render('Google assets',{'items':json.loads(ev('JSON.stringify(nodes())')),'height':810,'mobile':False})
assert 'https://fonts.googleapis.com/css2?family=Manrope' in html and 'Google Material Symbols, Apache 2.0' in html and 'Google Material Symbol: rocket_launch' in html
print('Fetched Google rocket_launch SVG and Manrope TTF; startup previews, direct tile drag, contextual Fonts control, Bold application and HTML export verified')
