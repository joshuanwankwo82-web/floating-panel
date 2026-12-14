import sys
from pathlib import Path
from PySide6.QtGui import QGuiApplication, QPalette, QColor
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtQml import QQmlApplicationEngine
from curved_text import CurvedTextLayout

from export_design import DesignExporter
from canvas_controller import CanvasController
from clipboard_controller import ClipboardController
from shape_controller import ShapeController
from rectangle_controller import RectangleController
from asset_controller import AssetController

app = QGuiApplication(sys.argv)
QQuickStyle.setStyle('Fusion')
palette = QPalette()
for role, color in dict(Window='#262626', WindowText='#dedede', Base='#252525', AlternateBase='#303030',
                        Text='#e6e6e6', Button='#303030', ButtonText='#e0e0e0', Highlight='#285783',
                        HighlightedText='#ffffff', ToolTipBase='#232323', ToolTipText='#f2f2f2',
                        Light='#555555', Mid='#3d3d3d', Dark='#202020').items():
    palette.setColor(getattr(QPalette.ColorRole, role), QColor(color))
app.setPalette(palette)
engine = QQmlApplicationEngine()
engine.rootContext().setContextProperty("actionSchemaJson", Path(__file__).with_name("action_schema.json").read_text(encoding="utf-8"))
curved_text_backend = CurvedTextLayout()
engine.rootContext().setContextProperty("curvedTextBackend", curved_text_backend)
exporter = DesignExporter()
engine.rootContext().setContextProperty("designExporter", exporter)
controller = CanvasController()
engine.rootContext().setContextProperty("pickController", controller)
shape_controller = ShapeController()
engine.rootContext().setContextProperty("shapeController", shape_controller)
rectangle_controller = RectangleController()
engine.rootContext().setContextProperty("rectangleController", rectangle_controller)
asset_controller = AssetController()
engine.rootContext().setContextProperty("assetBackend", asset_controller)
clipboard_controller = ClipboardController()
engine.rootContext().setContextProperty("objectClipboard", clipboard_controller)
engine.load(str(Path(__file__).with_name('Panel.qml')))
sys.exit(app.exec() if engine.rootObjects() else 1)
