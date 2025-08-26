# vika/utils.py
import importlib.resources
import logging
from PyQt6.QtGui import QIcon, QPixmap, QPainter
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtSvg import QSvgRenderer

# Set up basic logging for resource loading issues
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def _get_resource_path(filename: str) -> str:
    """Gets the absolute path to a resource file within the package."""
    try:
        # The context manager ensures the file is available, even from a zip archive
        with importlib.resources.path('vika.resources', filename) as path:
            return str(path)
    except FileNotFoundError:
        logging.error(f"Resource file not found: '{filename}' in 'vika.resources'")
        # Return the filename as a fallback, which might work in a dev environment
        return filename

def render_logo_pixmap(logo_file: str, width: int, height: int) -> QPixmap:
    """Renders the logo to a QPixmap, finding it within the package resources."""
    logo_path = _get_resource_path(logo_file)
    pm = QPixmap(width, height)
    pm.fill(Qt.GlobalColor.transparent)
    
    try:
        if logo_path.lower().endswith(".svg"):
            renderer = QSvgRenderer(logo_path)
            if not renderer.isValid():
                raise IOError(f"QSvgRenderer could not load file: {logo_path}")
            painter = QPainter(pm)
            renderer.render(painter)
            painter.end()
        else:
            base_pm = QPixmap(logo_path)
            if base_pm.isNull():
                 raise IOError(f"QPixmap could not load file: {logo_path}")
            pm = base_pm.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    except (IOError, Exception) as e:
        logging.error(f"Failed to render logo '{logo_path}': {e}")
        # Return a transparent pixmap on failure
        
    return pm

def create_app_icon() -> QIcon:
    """Creates the application icon from package resources."""
    for icon_file in ["logo.svg", "logo.png"]:
        try:
            path = _get_resource_path(icon_file)
            icon = QIcon(path)
            if not icon.isNull():
                return icon
        except Exception as e:
            logging.warning(f"Could not create app icon from '{icon_file}': {e}")
    return QIcon()

def make_light_icon(icon: QIcon) -> QIcon:
    """Returns a white-tinted (light) version of the given QIcon."""
    if icon.isNull():
        return icon

    light_icon = QIcon()
    sizes = icon.availableSizes()
    if not sizes:
        sizes = [QSize(16, 16), QSize(20, 20), QSize(24, 24), QSize(32, 32)]

    for sz in sizes:
        base = icon.pixmap(sz)
        if base.isNull():
            continue
        pm = QPixmap(sz)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.drawPixmap(0, 0, base)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        p.fillRect(pm.rect(), Qt.GlobalColor.white)
        p.end()
        light_icon.addPixmap(pm)
    return light_icon