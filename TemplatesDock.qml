import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "templates.js" as Templates

Pane {
    id:dock
    signal insertTemplate(string key)
    signal closeRequested()
    padding:8
    palette.windowText:"#eeeeee";palette.text:"#eeeeee";palette.buttonText:"#eeeeee";palette.base:"#343434"
    background:Rectangle {color:"#272727";border.color:"#424242"}
    contentItem:ColumnLayout {
        spacing:7
        RowLayout {
            Label {text:"Templates";font.bold:true;Layout.fillWidth:true}
            StudioButton {text:"×";hint:"Hide templates";onClicked:dock.closeRequested()}
        }
        TextField {id:search;objectName:"templateSearch";Layout.fillWidth:true;placeholderText:"Find a template"}
        ComboBox {id:category;Layout.fillWidth:true;model:["All templates","Top Nav","Sidebar","Buttons","Wireframe"];Accessible.name:"Template category"}
        Label {text:"Drag a block onto the canvas, or click +.";wrapMode:Text.WordWrap;Layout.fillWidth:true;font.pixelSize:10;color:"#c3c3c3"}
        ListView {
            id:tiles
            Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:5
            model:Templates.catalog.filter(function(t){return (category.currentIndex===0||t[0]===category.currentText)&&t[2].toLowerCase().includes(search.text.trim().toLowerCase())})
            ScrollBar.vertical:ScrollBar{}
            delegate:Rectangle {
                id:tile
                required property var modelData
                objectName:"templateTile-"+modelData[1]
                readonly property var sample:Templates.materialize(modelData[1],modelData[0]==="Buttons"?280:modelData[1]==="dual-rail"?284:modelData[0]==="Sidebar"?256:modelData[1]==="pill"?536:720,false)
                width:tiles.width-4;height:82;radius:4;color:hover.hovered?"#3b485d":"#323232";border.color:"#545454"
                HoverHandler {id:hover}
                Item {
                    id:thumb
                    x:6;y:6;width:tile.width-12;height:44;clip:true
                    readonly property real unit:Math.min(width/(tile.modelData[0]==="Buttons"?Math.max(96,tile.sample.nodes[0].w+12):720),height/Math.max(1,tile.sample.height+(tile.modelData[0]==="Buttons"?8:0)))
                    Rectangle {anchors.fill:parent;color:"#f8fafc";radius:2}
                    Repeater {
                        model:tile.sample.nodes
                        delegate:Rectangle {
                            required property var modelData
                            x:(thumb.width-tile.sample.nodes[0].w*thumb.unit)/2+modelData.x*thumb.unit
                            y:(tile.modelData[0]==="Buttons"?(thumb.height-tile.sample.height*thumb.unit)/2:0)+modelData.y*thumb.unit
                            width:tile.modelData[0]==="Buttons"?modelData.w*thumb.unit:modelData.kind==="Text"?Math.min(modelData.w,modelData.caption.length*modelData.fontSize*.51+12)*thumb.unit:modelData.w*thumb.unit
                            height:tile.modelData[0]==="Buttons"?modelData.h*thumb.unit:modelData.kind==="Text"&&!modelData.uiFill?Math.max(1,modelData.fontSize*.24*thumb.unit):modelData.h*thumb.unit
                            color:tile.modelData[0]==="Buttons"?(modelData.uiFill||"transparent"):modelData.kind==="Text"?(modelData.uiFill||modelData.tint):(modelData.fill==="None"?"transparent":modelData.tint)
                            radius:Math.min(height/2,Math.max(tile.modelData[0]==="Buttons"?0:1,(modelData.corner||0)*thumb.unit));opacity:tile.modelData[0]!=="Buttons"&&modelData.kind==="Text"&&!modelData.uiFill ? 0.65 : 1
                            border.width:tile.modelData[0]==="Buttons"&&modelData.stroke?1:0; border.color:"#64748b"
                            readonly property var iconSample:tile.modelData[0]==="Buttons"?Templates.iconSpec(modelData):null
                            VectorGlyph {
                                anchors.centerIn:parent;width:Math.min(parent.width,parent.height)*.66;height:width
                                visible:parent.iconSample!==null&&parent.iconSample.side==="center"&&!!parent.iconSample.name
                                pathData:visible&&assetBackend?assetBackend.path(assetBackend.geometry(parent.iconSample.name)):""
                                ink:modelData.tint;weight:2
                            }
                            Text {visible:tile.modelData[0]==="Buttons"&&(!parent.iconSample||parent.iconSample.side!=="center");anchors.centerIn:parent;text:parent.iconSample?parent.iconSample.caption:modelData.caption;color:modelData.tint;font.pixelSize:10;font.bold:true}
                        }
                    }
                }
                Label {x:7;y:55;width:parent.width-34;text:tile.modelData[2];elide:Text.ElideRight;font.pixelSize:10}
                StudioButton {anchors.right:parent.right;anchors.bottom:parent.bottom;text:"+";hint:"Insert "+tile.modelData[2];onClicked:dock.insertTemplate(tile.modelData[1])}
                TapHandler {onDoubleTapped:dock.insertTemplate(tile.modelData[1])}
                DragHandler {id:drag;target:null;onActiveChanged:if(active){ghost.Drag.active=true}else if(ghost.Drag.active){ghost.Drag.drop();ghost.Drag.active=false}}
                Item {
                    id:ghost;x:drag.centroid.position.x;y:drag.centroid.position.y;width:1;height:1
                    Drag.keys:["ui-template"]
                    readonly property string templateKey:tile.modelData[1]
                }
            }
        }
    }
}
