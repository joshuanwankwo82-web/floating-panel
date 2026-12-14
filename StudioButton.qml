import QtQuick
import QtQuick.Controls

ToolButton {
    id: control
    property string glyph: ""
    property string hint: text
    property bool active: checked
    implicitWidth: Math.max(25, captionMeasure.advanceWidth + leftPadding + rightPadding + (text ? 3 : 0), implicitContentWidth + leftPadding + rightPadding)
    TextMetrics { id:captionMeasure; font:control.font; text:control.text }
    implicitHeight: 24
    Accessible.name: hint
    ToolTip.visible: hovered && hint !== ""
    ToolTip.delay: 400
    ToolTip.text: hint
    background: Rectangle {
        radius: 2
        color: control.active ? "#234d76" : control.hovered ? "#3c3c3c" : "transparent"
        border.color: control.active ? "#557ca2" : control.visualFocus ? "#6b849d" : "transparent"
    }
}
