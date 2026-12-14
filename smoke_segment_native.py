"""Linux X11 end-to-end smoke with real OS pointer input (requires xdotool)."""
from subprocess import run
from PySide6.QtCore import QPointF
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest
exec(open('main.py',encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root=engine.rootObjects()[0]
def ev(s):
 e=QQmlExpression(QQmlEngine.contextForObject(root),root,s);v,_=e.evaluate();assert not e.hasError(),e.error();return v

def point(x,y):
 return root.mapToGlobal(ev(f'design.mapToItem(panel.contentItem,design.width*{x},design.height*{y})').toPoint())
def mouse(*args,wait=50):
 run(['xdotool',*map(str,args)],check=True);QTest.qWait(wait)
def move(pt): mouse('mousemove',pt.x(),pt.y())
def button(name):
 def walk(item):
  yield item
  for child in item.childItems(): yield from walk(child)
 item=next(i for i in walk(root.contentItem()) if i.objectName()=='tool-'+name)
 pt=item.mapToItem(root.contentItem(),QPointF(item.width()/2,item.height()/2)).toPoint()
 move(root.mapToGlobal(pt));mouse('click',1)
def drag(a,b):
 move(a);mouse('mousedown',1);move(b);mouse('mouseup',1)

ev('setup.close(); layoutMode="Web app"; projectName="Real mouse smoke"; templatesOpen=false; dockOpen=false; snapEnabled=false')
QTest.qWait(200)
button("Rectangle")
assert ev('tool==="Rectangle"')
a,b,c,d=point(.15,.14),point(.52,.4),point(.39,.27),point(.75,.58)
drag(a,b);drag(c,d)
assert ev('nodes().length===2&&nodes().every(n=>n.kind==="Rectangle")'), ev('JSON.stringify(nodes())')
button("Virtual Segment Delete")
assert ev('tool==="Virtual Segment Delete"')
a,b=point(.43,.22),point(.47,.44)
move(a)
# Native fast click, second press followed by a drag.
mouse('click',1,'mousedown',1,wait=30)
move(b)
print('preview',ev('segmentPreview.length'))
mouse('mouseup',1)
assert ev('segmentStatus==="Removed 2 segments"'),ev('segmentStatus')
assert ev('nodes().every(n=>n.kind==="Path"&&!n.closed)')
print('Native X11: drew both rectangles, then clicked and dragged as a rapid sequence')
