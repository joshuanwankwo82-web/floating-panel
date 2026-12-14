import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Popup {
    id:picker
    objectName:"googleFontPicker"
    width:Math.min(560,Overlay.overlay ? Overlay.overlay.width-16 : 560)
    height:Math.min(420,Overlay.overlay ? Overlay.overlay.height-60 : 420)
    padding:12
    modal:false;focus:true
    property bool canApply:false
    property string family:"Roboto"
    property var families:assetBackend ? JSON.parse(assetBackend.fontNames()) : []
    signal applyStyle(string family,int weight,bool italic)
    onOpened:search.forceActiveFocus()
    palette.windowText:"#eee";palette.text:"#eee";palette.buttonText:"#eee";palette.base:"#303030"
    background:Rectangle {color:"#282828";border.color:"#565656";radius:5}
    component Specimen: Label {
        id:sample
        property string googleFamily
        property int googleWeight:400
        property bool googleItalic:false
        property bool ready:false
        color:"#eee";elide:Text.ElideRight
        font.family:ready?googleFamily:"sans-serif"
        font.weight:googleWeight;font.italic:googleItalic
        onGoogleFamilyChanged:ready=false
        onGoogleWeightChanged:ready=false
        onGoogleItalicChanged:ready=false
        Timer {interval:160;running:picker.opened&&sample.visible&&!!sample.googleFamily&&!sample.ready
            onTriggered:assetBackend.previewFont(sample.googleFamily,sample.googleWeight,sample.googleItalic)}
        Connections {
            target:assetBackend
            function onFontReady(family,error){
                if(family===sample.googleFamily&&!error)
                    sample.ready=assetBackend.fontLoaded(family,sample.googleWeight,sample.googleItalic)
            }
        }
    }
    ColumnLayout {
        anchors.fill:parent;spacing:8
        Label {text:"Google Fonts";font.bold:true;font.pixelSize:17;color:"#eee"}
        TextField {id:search;objectName:"googleFontSearch";Layout.fillWidth:true;placeholderText:"Search font families"}
        RowLayout {
            Layout.fillWidth:true;Layout.fillHeight:true;spacing:10
            ListView {
                id:familiesView;Layout.preferredWidth:180;Layout.fillHeight:true;clip:true
                model:picker.families.filter(f=>f.toLowerCase().includes(search.text.trim().toLowerCase()))
                ScrollBar.vertical:ScrollBar{}
                delegate:ItemDelegate {
                    id:familyRow;required property string modelData
                    width:familiesView.width;height:32;highlighted:picker.family===modelData
                    contentItem:Specimen {text:familyRow.modelData;googleFamily:familyRow.modelData;font.pixelSize:14}
                    onClicked:picker.family=modelData
                }
            }
            ColumnLayout {
                Layout.fillWidth:true;Layout.fillHeight:true
                Label {text:picker.family+" styles";color:"#eee";font.bold:true}
                ListView {
                    id:stylesView;objectName:"googleFontStyles";Layout.fillWidth:true;Layout.fillHeight:true;clip:true
                    model:assetBackend ? JSON.parse(assetBackend.fontStyles(picker.family)) : []
                    onModelChanged:positionViewAtBeginning()
                    ScrollBar.vertical:ScrollBar{}
                    delegate:ItemDelegate {
                        id:styleRow;required property var modelData
                        width:stylesView.width;height:54
                        readonly property string family:picker.family
                        contentItem:Column {
                            Label {color:"#ccc";text:({100:"Thin",200:"Extra Light",300:"Light",400:"Regular",500:"Medium",600:"Semi Bold",700:"Bold",800:"Extra Bold",900:"Black"}[styleRow.modelData[0]]||styleRow.modelData[0])+(styleRow.modelData[1]?" Italic":"")}
                            Specimen {width:parent.width;text:"The quick brown fox 123";googleFamily:styleRow.family;googleWeight:styleRow.modelData[0];googleItalic:styleRow.modelData[1];font.pixelSize:17}
                        }
                        onClicked:if(picker.canApply){picker.applyStyle(family,modelData[0],modelData[1]);picker.close()}
                    }
                }
            }
        }
        Label {Layout.fillWidth:true;wrapMode:Text.WordWrap;color:"#bbb";text:picker.canApply?"Click a style to apply it to the selected text.":"Select editable text to apply a style. You can still browse and preview."}
    }
}
