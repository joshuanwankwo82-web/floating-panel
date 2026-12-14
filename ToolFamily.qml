import QtQuick
import QtQuick.Controls
import QtQml.Models
import QtQuick.Shapes as VS
import "glyphs.js" as Glyphs

Item {
    id: family
    required property var tools
    required property string activeTool
    readonly property bool grouped: tools.length > 1
    readonly property bool active: tools[0] === activeTool
    signal toolChosen(string name)
    width: 24
    height: 25

    function glyphFor(name) { return Glyphs.symbols[name.toLowerCase().replace(/ /g,"-")] || "" }
    function choose(name) { toolChosen(name) }

    StudioButton {
        objectName: "tool-" + family.tools[0]
        anchors.fill: parent
        hint: family.tools[0] === "Select" ? "Select / Pick" : family.tools[0]
        active: family.active || flyout.visible
        padding:2
        contentItem:Item {
            implicitWidth:15;implicitHeight:15
            VectorGlyph {width:16;height:16;anchors.centerIn:parent;pathData:family.glyphFor(family.tools[0]);ink:family.tools[0]==="Shape"&&family.active?"#70baff":"#dfdfdf";weight:1.65}
        }
        onClicked: family.choose(family.tools[0])
        onPressAndHold: if (family.grouped) flyout.open()
    }
    ToolButton {
        visible: family.grouped
        width: 11; height: 11
        anchors.right: parent.right; anchors.bottom: parent.bottom
        padding: 0; hoverEnabled: true
        Accessible.name: family.tools[0] + " tool options"
        ToolTip.visible: hovered && !flyout.visible
        ToolTip.text: "More " + family.tools[0].toLowerCase() + " tools"
        background: Rectangle { radius: 2; color: parent.hovered || flyout.visible ? "#496b8c" : "transparent" }
        contentItem: VS.Shape {
            VS.ShapePath {
                fillColor:"#dedede";strokeWidth:-1
                PathSvg {path:"M4 9 L9 4 L9 9 Z"}
            }
        }
        onClicked: flyout.open()
    }
    Menu {
        id: flyout
        x: family.width + 2; y: 0
        title: family.tools[0] + " tools"
        Instantiator {
            model: family.grouped ? family.tools : []
            delegate: MenuItem {
                required property string modelData
                text: modelData
                contentItem: Row {
                    spacing: 7
                    VectorGlyph {width:18;height:18;pathData:family.glyphFor(modelData);ink:"#dfdfdf";weight:1.65}
                    Label {text:modelData}
                }
                checkable: true
                checked: family.activeTool === modelData
                onTriggered: family.choose(modelData)
            }
            onObjectAdded: function(index, object) { flyout.insertItem(index,object) }
            onObjectRemoved: function(index, object) { flyout.removeItem(object) }
        }
    }
}
