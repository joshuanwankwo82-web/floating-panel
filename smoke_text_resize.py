from PySide6.QtCore import Qt
from PySide6.QtQml import QQmlExpression,QQmlEngine
from PySide6.QtTest import QTest
exec(open('main.py').read().replace('__file__','"main.py"').split('sys.exit(app.exec()')[0])
root=engine.rootObjects()[0]
def ev(script):
 e=QQmlExpression(QQmlEngine.contextForObject(root),root,script);v=e.evaluate();assert not e.hasError(),e.error();return v[0]
ev('setup.close();layoutMode="Web app";projectName="Tools smoke";templatesOpen=false;dockOpen=false');QTest.qWait(60)
def p(x,y):return ev(f'design.mapToItem(panel.contentItem,design.width*{x},design.height*{y})').toPoint()
from PySide6.QtCore import QPointF

def write(keys):
 for c in keys:QTest.keyClick(root,getattr(Qt.Key,'Key_'+c.upper()))
def refresh():QTest.qWait(80)
def walk(i):
 yield i
 for child in i.childItems():yield from walk(child)
def grip(name):
 item=next(i for i in walk(root.contentItem()) if i.objectName()=='pick-grip-'+name and i.isVisible());return item.mapToItem(root.contentItem(),QPointF(item.width()/2,item.height()/2)).toPoint()
def drag(a,b,mods=Qt.KeyboardModifier.NoModifier):
 QTest.mousePress(root,Qt.MouseButton.LeftButton,mods,a)
 for k in range(1,8):QTest.mouseMove(root,a+(b-a)*float(k/7),16)
 QTest.mouseRelease(root,Qt.MouseButton.LeftButton,mods,b);refresh()

ev('tool="Text";snapEnabled=false');QTest.mouseClick(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,p(.25,.25));refresh();assert ev('nodes()[0].caption')==''
write('example');QTest.keyClick(root,Qt.Key.Key_Return);write('line');assert ev('nodes()[0].caption')=='example\nline'
QTest.keyClick(root,Qt.Key.Key_Return,Qt.KeyboardModifier.ControlModifier);assert not ev('!!editingTextUid')
ev('tool="Select"');refresh();a=grip('br');b=a+(a-grip('tl'))*.5;drag(a,b)
font=ev('nodes()[0].fontSize');assert font>40,font
# Rotate about the text's center using the actual corner handle.
ev('pointer.transformMode=true');refresh();a=grip('br');pivot=grip('pivot');d=a-pivot
from PySide6.QtCore import QPoint
b=pivot+QPoint(-d.y(),d.x());drag(a,b)
assert abs(ev('nodes()[0].angle')-90)<1,ev('nodes()[0].angle')
ev('pointer.transformMode=false');refresh();a=grip('br');drag(a,a+(a-grip('tl'))*.45);assert ev('nodes()[0].fontSize')>font*1.25
# A dragged paragraph frame reflows when resized without changing font size.
ev('tool="Text"');drag(p(.52,.2),p(.79,.39));assert ev('nodes()[1].paragraphText');write('paragraph');QTest.keyClick(root,Qt.Key.Key_Return,Qt.KeyboardModifier.ControlModifier);ev('tool="Select"');refresh()
fs=ev('nodes()[1].fontSize');old=ev('nodes()[1].sw');a=grip('r');drag(a,a+QPoint(45,0));assert ev('nodes()[1].sw')>old and ev('nodes()[1].fontSize')==fs
# Blank clicks are discarded instead of leaving dummy labels.
ev('tool="Text"');QTest.mouseClick(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,p(.82,.66));refresh();QTest.keyClick(root,Qt.Key.Key_Escape);assert ev('nodes().length')==2
print('Qt text gestures: multiline typing, corner resize, rotate 90°, resize rotated text, reflow paragraph frame, discard blank text')
ev('tool="Text"');QTest.mouseClick(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,p(.23,.60));refresh();write('fghdfg');QTest.keyClick(root,Qt.Key.Key_Return,Qt.KeyboardModifier.ControlModifier);ev('tool="Select"');refresh()
a=grip('br');drag(a,a+QPoint(100,3));uid=ev('nodes()[2].uid');label=next(i for i in walk(root.contentItem()) if i.objectName()=='canvas-text-'+uid)
assert label.property('lineCount')==1 and not label.property('clip')
# Even a previously undersized stored box cannot mask artistic glyphs.
ev('shapes.set(2,{sh:.008,sw:.03})');refresh();assert label.property('contentHeight')>label.height() and not label.property('clip')
print('Wide single-line label stays unwrapped and unclipped after resize, even with undersized stored geometry')
from PySide6.QtGui import QFontMetricsF
ink=label.parentItem().property('textInkBounds'); expected=QFontMetricsF(label.property('font')).tightBoundingRect(label.property('text'))
assert abs(ink.width()-expected.width())<8,(ink,expected)
a=grip('br'); width_before=(a-grip('bl')).manhattanLength();drag(a,a+QPoint(80,6));width_after=(grip('br')-grip('bl')).manhattanLength();assert width_after>width_before+45,(width_before,width_after)
print('Pick handles follow glyph bounds as font grows')

# Check the handles on each live mouse move, before release.
a=grip('br');QTest.mousePress(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,a)
for step in (10,20,30,40):
 QTest.mouseMove(root,a+QPoint(step,2),20);refresh()
 ink=label.parentItem().property('textInkBounds')
 expected=QFontMetricsF(label.property('font')).tightBoundingRect(label.property('text'))
 assert abs(ink.width()-expected.width())<8,(ink,expected)
 left=label.parentItem().mapToItem(root.contentItem(),ink.topLeft()).toPoint()
 right=label.parentItem().mapToItem(root.contentItem(),ink.bottomRight()).toPoint()
 assert (grip('tl')-left).manhattanLength()<=2 and (grip('br')-right).manhattanLength()<=2
QTest.mouseRelease(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,a+QPoint(40,2))
print('Live drag: handles track current glyph edges on every sampled move')
