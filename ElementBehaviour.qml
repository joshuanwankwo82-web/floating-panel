import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id:root
    spacing:7
    function read(o) {
        statePicker.currentIndex=Math.max(0,statePicker.indexOfValue(o.state||"default"))
        feedback.checked=!!o.feedback
        positionPicker.currentIndex=Math.max(0,positionPicker.indexOfValue(o.position||"parent"))
        inset.text=String(o.inset??0)
        overflowPicker.currentIndex=Math.max(0,overflowPicker.indexOfValue(o.overflow||"default"))
        widthPicker.currentIndex=Math.max(0,widthPicker.indexOfValue(o.width||"default"))
        heightPicker.currentIndex=Math.max(0,heightPicker.indexOfValue(o.height||"default"))
        horizontal.currentIndex=Math.max(0,horizontal.indexOfValue(o.x||"default"))
        vertical.currentIndex=Math.max(0,vertical.indexOfValue(o.y||"default"))
    }
    function value(){
        return {state:statePicker.currentValue,feedback:feedback.checked,position:positionPicker.currentValue,inset:Number(inset.text),
            overflow:overflowPicker.currentValue,width:widthPicker.currentValue,height:heightPicker.currentValue,
            x:horizontal.currentValue,y:vertical.currentValue}
    }
    component Choice: ComboBox { Layout.fillWidth:true;textRole:"name";valueRole:"id" }
    Label {text:"These settings apply when the exported HTML is opened.";Layout.fillWidth:true;wrapMode:Text.WordWrap;opacity:.8}
    Label {text:"Component states";font.bold:true}
    Label {text:"Initial state"}
    Choice {
        id:statePicker;objectName:"behaviourInitialState"
        model:[{id:"default",name:"Default (enabled)"},{id:"disabled",name:"Disabled"},{id:"error",name:"Error"},
               {id:"success",name:"Success"},{id:"loading",name:"Loading"}]
    }
    CheckBox {id:feedback;objectName:"behaviourFeedback";text:"Show hover, pressed and keyboard focus feedback"}
    Label {
        text:"To change state during a prototype, assign Set component state on the Interactions tab."
        wrapMode:Text.WordWrap;Layout.fillWidth:true;opacity:.8
    }
    Label {text:"Scroll & position";font.bold:true}
    Choice {id:positionPicker;objectName:"behaviourPosition";model:[{id:"parent",name:"Scrolls with parent"},{id:"fixed",name:"Fixed to viewport"},{id:"sticky",name:"Sticky at top"}]}
    Label {text:"Sticky top inset (px)";visible:positionPicker.currentValue==="sticky"}
    TextField {id:inset;visible:positionPicker.currentValue==="sticky";Layout.fillWidth:true;validator:IntValidator{bottom:0;top:999}}
    Label {text:"Overflow scrolling";font.bold:true}
    Choice {
        id:overflowPicker;objectName:"behaviourOverflow"
        model:[{id:"default",name:"Use existing overflow"},{id:"clip",name:"No scrolling (clip)"},{id:"horizontal",name:"Horizontal scrolling"},
            {id:"vertical",name:"Vertical scrolling"},{id:"both",name:"Both directions"}]
    }
    Label {text:"Put content inside a frame using its parent-layer setting.";wrapMode:Text.WordWrap;Layout.fillWidth:true;opacity:.8}
    Label {text:"Responsive sizing & constraints";font.bold:true}
    component SizeChoice:Choice {
        model:[{id:"default",name:"Use existing layout"},{id:"hug",name:"Hug contents"},
               {id:"fill",name:"Fill container"},{id:"fixed",name:"Fixed size (authored pixels)"}]
    }
    GridLayout {
        columns:2;Layout.fillWidth:true
        Label {text:"Width"} SizeChoice{id:widthPicker;objectName:"behaviourWidth"}
        Label {text:"Height"} SizeChoice{id:heightPicker;objectName:"behaviourHeight"}
        Label {text:"Horizontal"}
        Choice {id:horizontal;objectName:"behaviourHorizontal";model:[{id:"default",name:"Use existing layout"},{id:"start",name:"Left"},{id:"end",name:"Right"},{id:"center",name:"Center"},{id:"scale",name:"Scale"}]}
        Label {text:"Vertical"}
        Choice {id:vertical;objectName:"behaviourVertical";model:[{id:"default",name:"Use existing layout"},{id:"start",name:"Top"},{id:"end",name:"Bottom"},{id:"center",name:"Center"},{id:"scale",name:"Scale"}]}
    }
}
