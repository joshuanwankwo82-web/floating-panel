import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id:dock
    signal applyMotion(string preset)
    readonly property var symbols:assetBackend?JSON.parse(assetBackend.symbolNames()):[]
    spacing:6
    palette.windowText:"#ededed";palette.text:"#ededed";palette.buttonText:"#e8e8e8";palette.base:"#333333"
    Label {text:"Google assets";font.bold:true;font.pixelSize:14}
    TextField {
        id:search;objectName:"iconSearch";Layout.fillWidth:true
        placeholderText:"Search Material Symbols"
    }
    GridView {
        id:results;Layout.fillWidth:true;Layout.fillHeight:true;clip:true
        model:{
            const source=dock.symbols
            const clean=s=>s.toLowerCase().replace(/[-_]+/g," ").trim()
            const term=clean(search.text), tokens=term.split(/\s+/)
            if(!term)return source
            const pool=source.filter(n=>tokens.every(w=>clean(n).includes(w)))
            return pool.sort((a,b)=>{
                const rank=n=>clean(n)===term?0:clean(n).startsWith(term)?1:2
                return rank(a)-rank(b)||a.localeCompare(b)
            })
        }
        ScrollBar.vertical:ScrollBar{}
        cellWidth:width/Math.max(1,Math.floor(width/94));cellHeight:94
        delegate:Item {
            id:symbolTile
            objectName:"symbol-tile-"+modelData
            required property string modelData
            width:results.cellWidth;height:results.cellHeight
            property string geometry:""
            Rectangle {
                anchors.fill:parent;anchors.margins:3;radius:4
                color:tileHover.hovered?"#424242":"#303030"
                border.color:tileHover.hovered?"#666":"#3c3c3c"
            }
            VectorGlyph {
                anchors.horizontalCenter:parent.horizontalCenter;y:9;width:48;height:48
                ink:"#eee";filledPathData:assetBackend?assetBackend.filledPath(symbolTile.geometry):""
            }
            Label {
                anchors.left:parent.left;anchors.right:parent.right;anchors.bottom:parent.bottom
                anchors.margins:8;height:25;horizontalAlignment:Text.AlignHCenter
                verticalAlignment:Text.AlignVCenter;wrapMode:Text.Wrap;maximumLineCount:2;elide:Text.ElideRight
                text:symbolTile.modelData.replace(/_/g," ");font.pixelSize:10
            }
            HoverHandler {id:tileHover;cursorShape:symbolTile.geometry?Qt.OpenHandCursor:Qt.ArrowCursor}
            ToolTip.visible:tileHover.hovered
            ToolTip.delay:500
            ToolTip.text:symbolTile.modelData.replace(/_/g," ")
            Timer {interval:110;running:symbolTile.visible&&dock.visible&&!symbolTile.geometry;onTriggered:assetBackend.previewSymbol(symbolTile.modelData)}
            Connections {target:assetBackend;function onSymbolPreview(name,geo){if(name===symbolTile.modelData)symbolTile.geometry=geo}}
            DragHandler {
                id:grab;enabled:!!symbolTile.geometry;target:null
                onActiveChanged:if(active)ghost.Drag.active=true;else if(ghost.Drag.active){ghost.Drag.drop();ghost.Drag.active=false}
            }
            Item {
                id:ghost;width:24;height:24;x:grab.centroid.position.x-12;y:grab.centroid.position.y-12
                Drag.keys:["library-icon"];Drag.hotSpot.x:12;Drag.hotSpot.y:12
                readonly property string assetName:symbolTile.modelData
                readonly property string assetGeometry:symbolTile.geometry
            }
        }
    }
    Label {text:"Animation presets";font.bold:true}
    Flow {
        Layout.fillWidth:true;spacing:3
        Repeater {
            model:[["Fade in","fade"],["Slide up","slide"],["Pulse","pulse"]]
            delegate:StudioButton {
                id:preset
                required property var modelData
                text:modelData[0];hint:"Apply to the selected object, or drag onto an object"
                onClicked:dock.applyMotion(modelData[1])
                DragHandler {
                    id:motionGrab;target:null
                    onActiveChanged:if(active){motionGhost.Drag.active=true}else if(motionGhost.Drag.active){motionGhost.Drag.drop();motionGhost.Drag.active=false}
                }
                Item {
                    id:motionGhost
                    x:motionGrab.centroid.position.x;y:motionGrab.centroid.position.y;width:1;height:1
                    Drag.keys:["motion-preset"]
                    readonly property string presetName:preset.modelData[1]
                }
            }
        }
    }
    Label {text:"Presets play in HTML export.";font.pixelSize:10}
}
