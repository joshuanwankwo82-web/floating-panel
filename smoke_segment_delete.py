"""Qt end-to-end reproduction of the overlapping-rectangles example."""
from PySide6.QtCore import QPoint, Qt
from PySide6.QtQml import QQmlExpression, QQmlEngine
from PySide6.QtTest import QTest

exec(open('main.py', encoding='utf-8').read().split('sys.exit(app.exec()')[0])
root = engine.rootObjects()[0]


def ev(script):
    expr=QQmlExpression(QQmlEngine.contextForObject(root),root,script)
    value,_=expr.evaluate()
    assert not expr.hasError(),expr.error()
    return value


def p(x,y):
    return ev(f'design.mapToItem(panel.contentItem,{x}*design.width,{y}*design.height)').toPoint()


ev('''{
    setup.close();layoutMode="Web app";projectName="Outline trim";templatesOpen=false;dockOpen=false;
    let base={kind:"Rectangle",stroke:2,fill:"None",tint:"#fff",caption:"",padding:0};
    shapes.append(Tools.copy(Object.assign({},base,{uid:"a",sx:.19,sy:.20,sw:.31,sh:.28})));
    shapes.append(Tools.copy(Object.assign({},base,{uid:"b",sx:.39,sy:.38,sw:.27,sh:.24})));
    tool="Virtual Segment Delete";
}''')
QTest.qWait(70)
QTest.mouseMove(root,p(.43,.48),30)
assert ev('segmentPreview.length===1')
QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,p(.43,.48))
assert ev('nodes()[0].kind==="Path"&&!nodes()[0].closed&&nodes()[1].kind==="Rectangle"')
QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,p(.43,.38))
assert ev('nodes().every(n=>n.kind==="Path"&&!n.closed)')
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert ev('nodes().every(n=>n.kind==="Rectangle")')
QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,p(.42,.34))
QTest.mouseMove(root,p(.44,.53),40)
assert ev('segmentPreview.length===2&&!!segmentArea')
QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,p(.44,.53))
assert ev('''{
    const a=nodes()[0],b=nodes()[1],v=Vector.read(a).nodes,w=Vector.read(b).nodes;
    const toWorld=(o,n)=>[o.sx+n.x*o.sw,o.sy+n.y*o.sh];
    const ends=[toWorld(a,v[0]),toWorld(a,v[v.length-1])];
    const other=[toWorld(b,w[0]),toWorld(b,w[w.length-1])];
    a.kind==="Path"&&b.kind==="Path"&&ends.every(p=>other.some(q=>Math.hypot(p[0]-q[0],p[1]-q[1])<1e-6))
}''')
QTest.keyClick(root,Qt.Key_Z,Qt.ControlModifier)
assert ev('nodes().every(n=>n.kind==="Rectangle")')
print('Virtual Segment Delete Qt smoke: hover, click, two sequential cuts, narrow marquee, shared endpoints, undo')

# Trim native closed and open shape families against a locked guide.
import json
cases = [
    {'kind':'Rectangle','corner':24,'angle':20},
    {'kind':'Ellipse'}, {'kind':'Ellipse','ellipseMode':'Pie','arcStart':-90,'arcSweep':240},
    {'kind':'Ellipse','ellipseMode':'Arc','arcStart':-90,'arcSweep':245},
    {'kind':'Polygon','sides':6}, {'kind':'Star','sides':5},
    {'kind':'Frame'}, {'kind':'Section'}, {'kind':'Curve'},
    {'kind':'Path','closed':True,'points':'[[0,0],[1,0],[1,1],[0.65,0.6],[0,1]]'},
]
for case in cases:
    ev('''{
        shapes.clear();selection=[];selectedShape=-1;
        const base={uid:"target",sx:.22,sy:.26,sw:.42,sh:.34,tint:"#fff",caption:"",padding:0,fill:"None",stroke:2};
        shapes.append(Tools.copy(Object.assign(base, CASE)));
        shapes.append(Tools.copy({kind:"Path",uid:"guide",sx:.425,sy:.13,sw:.002,sh:.64,tint:"#fff",caption:"",padding:0,points:"[[0,0],[0,1]]",locked:true}));
    }'''.replace('CASE',json.dumps(case)))
    QTest.qWait(30)
    QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,p(.46,.22))
    QTest.mouseMove(root,p(.72,.68),30)
    QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,p(.72,.68))
    assert ev('nodes().some(n=>n.uid==="target"&&n.kind==="Path"&&!n.closed)&&nodes().some(n=>n.uid==="guide"&&n.locked)'),case
print('Shape coverage: rotated rounded rectangle, ellipse, pie, arc, polygon, star, frame, section, open curve, custom path')

# Reproduce the screenshot: the rectangle's right/bottom edges cross the
# circle at its top and left cardinal points. The narrow box touches both
# inside intervals, not either intersection point.
ev('''{
    shapes.clear();selection=[];selectedShape=-1;
    const w=design.width,h=design.height, x=design.width*.15-29,y=design.height*.15-26;
    const style={tint:"#fff",caption:"",padding:0,fill:"None",stroke:4};
    shapes.append(Tools.copy(Object.assign({},style,{uid:"rect",kind:"Rectangle",sx:(x+29)/w,sy:(y+26)/h,sw:356/w,sh:176/h})));
    shapes.append(Tools.copy(Object.assign({},style,{uid:"circle",kind:"Ellipse",sx:(x+294)/w,sy:(y+111)/h,sw:182/w,sh:182/h})));
}''')
QTest.qWait(50)
a=ev('design.mapToItem(panel.contentItem,design.width*.15+273,design.height*.15+83)').toPoint()
b=ev('design.mapToItem(panel.contentItem,design.width*.15+322,design.height*.15+189)').toPoint()
QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,a)
QTest.mouseMove(root,b,50)
assert ev('segmentPreview.length===2')
QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,b)
assert ev('nodes().length===2&&nodes().every(n=>n.kind==="Path"&&!n.closed)')
assert ev('Vector.read(nodes()[1]).nodes.some(n=>!!n.incoming||!!n.outgoing)')
print('Screenshot recreation: marquee trims both interior segments and preserves the circle’s Bézier handles')

# User's two-rectangle screenshot, with both rectangles unfilled and the
# first rectangle still selected. Verify actual pixels and undo, not just roles.
ev('''{
    shapes.clear();
    const w=design.width,h=design.height, x=w*.09-36,y=h*.13-48;
    const style={tint:"#fff",caption:"",padding:0,fill:"None",stroke:Math.max(3,3*gridSpec.w/w),outline:"#000000",kind:"Rectangle"};
    shapes.append(Tools.copy(Object.assign({},style,{uid:"first",sx:(x+36)/w,sy:(y+48)/h,sw:392/w,sh:134/h})));
    shapes.append(Tools.copy(Object.assign({},style,{uid:"second",sx:(x+297)/w,sy:(y+115)/h,sw:261/w,sh:148/h})));
    selectedShape=0;selection=[0];
}''')
QTest.qWait(70)
def screenshot_point(x,y):
    return ev(f'design.mapToItem(panel.contentItem,design.width*.09+{x-36},design.height*.13+{y-48})').toPoint()

def darkness(image, point):
    # Software render target is sampled across the stroke center, allowing rounding.
    return min(image.pixelColor(point.x(),point.y()+dy).lightness() for dy in (-1,0,1))

inner=[screenshot_point(357,115),screenshot_point(357,182)]
outer=[screenshot_point(200,48),screenshot_point(480,263)]
a,b=screenshot_point(345,91),screenshot_point(374,194)
before_image=root.grabWindow()
assert all(darkness(before_image,pt)<50 for pt in inner+outer)
QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,a)
QTest.mouseMove(root,b,55)
assert ev('segmentPreview.length===2')
QTest.qWait(40)
preview_image=root.grabWindow()
for pt in inner:
    pix=preview_image.pixelColor(pt)
    assert pix.red()>150 and pix.green()<130,(pt,pix.name())
assert all(darkness(preview_image,pt)<50 for pt in outer)
QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,b)
QTest.qWait(80)
after_image=root.grabWindow()
assert all(darkness(after_image,pt)>160 for pt in inner)
assert all(darkness(after_image,pt)<50 for pt in outer)
assert ev('segmentStatus==="Removed 2 segments"')
print('Second screenshot recreation: both black inner lines disappear on release; both outer lines remain')

# A small on-screen marquee still needs to count as a drag at high zoom.
ev('''{
    shapes.clear();selection=[];selectedShape=-1;
    zoom=4;
    panX=viewport.width/2-zoom*(design.x+design.width*.5);
    panY=viewport.height/2-zoom*(design.y+design.height*.5);
    const pixel=1/(design.height*zoom);
    const base={kind:"Rectangle",fill:"None",stroke:1,outline:"#000000",tint:"#fff",padding:0,caption:""};
    shapes.append(Tools.copy(Object.assign({},base,{uid:"zoom-a",sx:.36,sy:.4,sw:.20,sh:.1+pixel})));
    shapes.append(Tools.copy(Object.assign({},base,{uid:"zoom-b",sx:.44,sy:.5-pixel,sw:.20,sh:.1+pixel})));
}''')
QTest.qWait(60)
mid=p(.5,.5);a=mid+QPoint(-2,-2);b=mid+QPoint(2,2)
QTest.mousePress(root,Qt.LeftButton,Qt.NoModifier,a)
QTest.mouseMove(root,b,50)
assert ev('segmentPreview.length===2'), ev('segmentPreview.length')
QTest.mouseRelease(root,Qt.LeftButton,Qt.NoModifier,b)
assert ev('segmentStatus==="Removed 2 segments"'),ev('segmentStatus')
print('At 400% zoom, a 4px × 4px marquee deletes both near-adjacent segments')

# Screenshot: circle meets the inside of an L-shaped outline at two tangents.
for gap in (0, 4):  # Exact centerline tangent, then stroke-edge tangent only.
    ev('''{
        resetView();shapes.clear();selection=[];selectedShape=-1;segmentBetweenNodes=false;
        const w=gridSpec.w,h=contentHeightPx,gap=GAP;
        const style={tint:"#fff",caption:"",padding:0,fill:"None",stroke:4,outline:"#000000"};
        const pts=[[200,150],[300,150],[300,250],[390,250],[390,350],[260,350],[260,300],[200,300]];
        const g=Gesture.path(pts.map(p=>[p[0]/w,p[1]/h]),true);
        shapes.append(Tools.copy(Object.assign({},style,g,{uid:"step",kind:"Path"})));
        shapes.append(Tools.copy(Object.assign({},style,{uid:"circle",kind:"Ellipse",sx:(300+gap)/w,sy:(250-gap-56)/h,sw:56/w,sh:56/h})));
    }'''.replace('GAP',str(gap)))
    QTest.qWait(60)
    x,y=328+gap-28*.7071,222-gap+28*.7071
    pt=ev(f'design.mapToItem(panel.contentItem,design.width*{x}/gridSpec.w,design.height*{y}/contentHeightPx)').toPoint()
    QTest.mouseMove(root,pt,55)
    assert ev('segmentPreview.length===1'),gap
    QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,pt)
    assert ev('segmentStatus==="Removed 1 segment"&&nodes()[0].closed&&nodes()[1].kind==="Path"&&!nodes()[1].closed&&Vector.read(nodes()[1]).nodes.some(p=>!!p.outgoing)'),gap
print('Touch-only rectangle/circle: exact tangents and stroke-only tangents trim the circle arc without cutting the stepped outline')
