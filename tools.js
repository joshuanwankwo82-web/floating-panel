.pragma library
.import "vector.js" as Vector
var defaults = { templateNode:false,templateUid:"",companionUid:"",iconInset:0,iconSide:"",textStroke:0,textCurve:0,textTracking:0,autoText:false,paragraphText:false,italic:false,ellipseMode:"Ellipse",arcStart:0,arcSweep:90,canvasHidden:false,uiType:"",uiLabel:"",uiFill:"", assetSvg:"",assetName:"",assetProvider:"",fontSource:"",eventJson:"{}",behaviourJson:"{}",handoffJson:"{}",motionPreset:"", clipL:0,clipT:0,clipR:0,clipB:0, vector:"", points:"[]", closed:false, uid:"", parentUid:"", groupUid:"", label:"", locked:false, hidden:false, flow:"Column", mobileFlow:"Inherit", gap:8, columns:3, semantic:"Auto", angle:0, skew:0, skewY:0, flipX:false, flipY:false, corner:0, sides:5, curve:50, fill:'Solid', secondary:'#20b7a0', direction:90, stroke:1, outline:'#000000', shadow:0, crop:0, fontSize:16, weight:400, leading:120, alignment:'Left', family:'sans-serif', motionX:0, motionY:0, motionAngle:0, motionScale:100, motionOpacity:100, duration:0 };
function copy(o) {
    var n = {sx:o.sx, sy:o.sy, sw:o.sw, sh:o.sh, kind:o.kind, tint:o.tint, caption:o.caption, padding:o.padding};
    for (var key in defaults) n[key] = o[key] === undefined ? defaults[key] : o[key];
    if(n.uiType==="nav-logo"&&n.family==="Georgia, serif")n.family="sans-serif";
    if(n.kind==="Path" && !n.vector)n.vector=JSON.stringify(Vector.read(n));
    return n;
}
