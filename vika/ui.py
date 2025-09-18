# vika/ui.py
import datetime
import sys
import difflib
import re
import html
from typing import Dict, Any, Optional, Tuple, List

# --- Local Package Imports ---
from .data import Conversation, ChatManager, Message, CHAT_HISTORY_FILE
from .engine import IConversationEngine
from .utils import render_logo_pixmap, make_light_icon

# --- PyQt6 Imports ---
try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QListWidget, QTextEdit, QLineEdit, QPushButton, QLabel, QSplitter,
        QListWidgetItem, QMenu, QInputDialog, QMessageBox,
        QComboBox, QCheckBox, QDateEdit, QSlider, QFrame, QSizePolicy,
        QFileDialog,
        QStyledItemDelegate, QStyle
    )
    from PyQt6.QtGui import QAction, QIcon, QPixmap, QPainter, QTextDocument
    from PyQt6.QtCore import Qt, QDate, QSize, pyqtSignal, QRectF
    from PyQt6.QtSvg import QSvgRenderer
except ImportError:
    print("PyQt6 is not installed. Please install it using: pip install PyQt6")
    sys.exit()

# --- CONFIGURATION CONSTANTS ---
LOGO_FILE = "logo.svg"
RECENT_CONVERSATIONS_COUNT = 5
APP_TITLE = "Vika Three-Panel Chat UI"
WINDOW_GEOMETRY = (100, 100, 1200, 700)
FUZZY_SEARCH_DEFAULT_THRESHOLD = 60

# --- STYLE SHEETS ---
STYLE_SHEETS = {
    'list_widget': """
        QListWidget {
            border: none;
            background-color: #202123;
            color: #FFF;
            font-size: 14px;
        }
        QListWidget::item {
            padding: 10px;
            border-radius: 5px;
        }
        QListWidget::item:hover {
            background-color: #343541;
        }
        QListWidget::item:selected {
            background-color: #444654;
            color: #FFF;
            border: 1px solid #4A90E2;
        }
    """,
    'button': """
        QPushButton {
            background-color: #4A90E2;
            color: white;
            border: none;
            border-radius: 8px;
            padding: 10px 15px;
            font-size: 14px;
        }
        QPushButton:hover { background-color: #0A8A6C; }
        QPushButton:pressed { background-color: #097A5E; }
    """,
    'input': """
        background-color: #40414F;
        color: #FFF;
        border: 1px solid #555;
        border-radius: 15px;
        padding: 10px 12px;
        font-size: 16px;
    """,
    'app': """
        QPushButton {
            background-color: #4A90E2;
            color: white;
            border: none;
            border-radius: 8px;
            padding: 10px 15px;
            font-size: 14px;
        }
        QPushButton:hover { background-color: #0A8A6C; }
        QPushButton:pressed { background-color: #097A5E; }
        QLabel { color: #FFF; }
        QSplitter::handle { background-color: #444654; }
        QSplitter::handle:horizontal { width: 2px; }
        QSplitter::handle:vertical { height: 2px; }
    """
}

# --- CUSTOM WIDGETS ---
class ChatInputTextEdit(QTextEdit):
    """A custom QTextEdit that emits a signal on Enter and adds a new line on Shift+Enter."""
    sendMessage = pyqtSignal()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAcceptRichText(False)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)

    def show_context_menu(self, position):
        """Shows a context menu with light icons for better visibility."""
        menu = self.createStandardContextMenu()
        for action in menu.actions():
            if action and action.isEnabled():
                icn = action.icon()
                if not icn.isNull():
                    action.setIcon(make_light_icon(icn))
        menu.exec(self.mapToGlobal(position))

    def keyPressEvent(self, event):
        """Overrides the key press event to handle Enter and Shift+Enter."""
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.sendMessage.emit()
        else:
            super().keyPressEvent(event)


class SearchResultDelegate(QStyledItemDelegate):
    """Paints search result items in the right panel efficiently and accessibly."""
    PADDING = 8
    ID_ROLE = int(Qt.ItemDataRole.UserRole)
    TITLE_HTML_ROLE = ID_ROLE + 1
    DATE_STR_ROLE = ID_ROLE + 2
    SCORE_STR_ROLE = ID_ROLE + 3
    SNIPPET_HTML_ROLE = ID_ROLE + 4
    ROLE_LABEL_ROLE = ID_ROLE + 5

    _DOC_CSS = """
        .title { font-weight:600; color:#FFF; }
        .meta  { color:#AAB; font-size:12px; }
        .chip  { background:#2A2B32; padding:6px 8px; border-radius:6px; margin-top:6px; }
        .role  { color:#D1D5DB; font-weight:600; font-size:12px; }
        .snippet { color:#ECECEC; white-space:pre-wrap; }
        .mark { background-color:#F6E58D; color:#000; border-radius:3px; padding:0 2px; }
    """

    def _build_doc(self, index, text_width):
        title_html   = index.data(self.TITLE_HTML_ROLE) or ""
        date_str     = index.data(self.DATE_STR_ROLE) or ""
        score_str    = index.data(self.SCORE_STR_ROLE) or ""
        snippet_html = index.data(self.SNIPPET_HTML_ROLE) or ""
        role_label   = index.data(self.ROLE_LABEL_ROLE) or ""

        snippet_block = (
            f"<div class='chip'><div class='role'>{role_label}</div>"
            f"<div class='snippet'>{snippet_html}</div></div>"
            if snippet_html else ""
        )
        html = (
            f"<div class='title'>{title_html}</div>"
            f"<div class='meta'>Created: {date_str}{score_str}</div>"
            f"{snippet_block}"
        )

        doc = QTextDocument()
        doc.setDefaultStyleSheet(self._DOC_CSS)
        doc.setHtml(html)
        doc.setTextWidth(max(0, text_width))
        return doc

    def paint(self, painter, option, index):
        painter.save()
        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())

        text_rect = option.rect.adjusted(self.PADDING, self.PADDING, -self.PADDING, -self.PADDING)
        doc = self._build_doc(index, text_rect.width())

        painter.translate(text_rect.topLeft())
        clip = QRectF(0, 0, text_rect.width(), doc.size().height())
        doc.drawContents(painter, clip)
        painter.restore()

    def sizeHint(self, option, index):
        view = option.widget
        view_width = view.viewport().width() if view else 480
        text_width = max(0, view_width - 2 * self.PADDING)

        doc = self._build_doc(index, text_width)
        height = int(doc.size().height()) + 2 * self.PADDING
        return QSize(view_width, height)


# --- MAIN GUI APPLICATION ---
class VikaUI(QMainWindow):
    """
    The main PyQt6 GUI for the Vika Chat Application.

    This class builds and manages the user interface, handling user interactions
    and displaying conversation data. It is designed to be subclassed for UI
    customization.

    Args:
        conversation_engine (IConversationEngine): An object that conforms to the
            IConversationEngine protocol, used to generate assistant responses.
    """
    def __init__(self, conversation_engine: IConversationEngine, style_sheets: Dict[str, str] = None):
        super().__init__()
        self.conversation_engine = conversation_engine
        self._style_sheets = style_sheets or STYLE_SHEETS
        self.setWindowTitle(APP_TITLE)
        self.setGeometry(*WINDOW_GEOMETRY)
        self.setStyleSheet("background-color: #202123;")
        
        # Use the CHAT_HISTORY_FILE path from the data module
        self.chat_manager = ChatManager(CHAT_HISTORY_FILE)
        self.active_conversation: Optional[Conversation] = None

        # Search state
        self.current_search_query: Optional[str] = None
        self.search_is_active: bool = False

        self._setup_ui()
        self.connect_signals()
        self.refresh_ui_lists()

        if self.chat_manager.conversations:
            self.load_conversation_by_id(self.chat_manager.conversations[0].id)
        else:
            self.start_new_chat()

    def _create_styled_list(self) -> QListWidget:
        """Creates and returns a QListWidget with configurable styling."""
        list_widget = QListWidget()
        list_widget.setStyleSheet(self._style_sheets['list_widget'])
        return list_widget

    def _setup_ui(self):
        """Initializes and arranges all UI components. Can be overridden by derived classes."""
        self.left_panel = self._setup_left_panel()
        self.center_panel = self._setup_center_panel()
        self.right_panel = self._setup_right_history_panel()

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        right_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        right_splitter.addWidget(self.center_panel)
        right_splitter.addWidget(self.right_panel)
        right_splitter.setSizes([800, 200])
        
        main_splitter.addWidget(self.left_panel)
        main_splitter.addWidget(right_splitter)
        main_splitter.setSizes([220, 980])
        
        self.setCentralWidget(main_splitter)

    # ---------- Helpers for search/highlight ----------
    def _casefold(self, s: str) -> str:
        return s.casefold()

    def _fuzzy_score(self, query: str, text: str) -> float:
        """
        Compute fuzzy similarity between query and text using casefolded strings.
        Exact substring yields 1.0. Otherwise use difflib.SequenceMatcher ratio.
        """
        if not query or not text:
            return 0.0
        q = self._casefold(query)
        t = self._casefold(text)
        if q in t:
            return 1.0
        return difflib.SequenceMatcher(None, q, t).ratio()

    def _highlight_html(self, text: str, query: Optional[str]) -> str:
        """
        Escape text and (if query) highlight all occurrences (case-insensitive).
        """
        if text is None:
            return ""
        escaped = html.escape(text)
        if not query or not query.strip():
            return escaped
        pattern = re.compile(re.escape(query), re.IGNORECASE)
        return pattern.sub(
            r"<span style='background-color:#F6E58D;color:#000;border-radius:3px;padding:0 2px;'>\g<0></span>",
            escaped
        )

    # ---------- UI Builders ----------
    def _create_left_panel_header(self) -> QWidget:
        """Creates the customizable header widget."""
        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(4, 0, 4, 0)
        header_layout.setSpacing(8)

        self.logo_label = QLabel()
        # Use the utility function to render the logo from package resources
        logo_pm = render_logo_pixmap(LOGO_FILE, 96, 96)
        self.logo_label.setPixmap(logo_pm)
        self.logo_label.setFixedSize(96, 96)

        self.title_label = QLabel('VIKA')
        self.title_label.setStyleSheet('color: #FFF; font-weight: bold; font-size: 16px;')

        header_layout.addWidget(self.logo_label)
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        return header_widget

    def _setup_left_panel(self) -> QWidget:
        """Protected method for left panel setup."""
        left_panel_widget = QWidget()
        left_layout = QVBoxLayout(left_panel_widget)
        left_layout.setContentsMargins(10, 10, 10, 10)
        left_layout.setSpacing(10)

        header_widget = self._create_left_panel_header()

        self.new_chat_button = QPushButton("New Chat")
        self.new_chat_button.setStyleSheet("""
            QPushButton { background-color: #555; }
            QPushButton:hover { background-color: #666; }
            QPushButton:pressed { background-color: #777; }
        """)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search…")
        self.search_input.setStyleSheet("background-color: #343541; color: #FFF; border: 1px solid #444; border-radius: 5px; padding: 8px;")

        search_buttons_widget = self._create_search_buttons()

        self.advanced_toggle_button = QPushButton("Advanced ▸")
        self.advanced_toggle_button.setCheckable(True)
        self.advanced_toggle_button.setChecked(False)
        self.advanced_toggle_button.setStyleSheet("""
            QPushButton { background-color: #343541; color: #FFF; border: 1px solid #444; border-radius: 5px; padding: 6px 10px; text-align: left; }
            QPushButton:checked { background-color: #2b2c33; }
        """)
        self.advanced_panel = self._build_advanced_panel()
        self.advanced_panel.setVisible(False)

        recent_label = QLabel("Recent:")
        recent_label.setStyleSheet("color: #FFF; font-size: 16px; font-weight: bold;")

        self.latest_convo_list = self._create_styled_list()

        left_layout.addWidget(header_widget)
        left_layout.addWidget(self.new_chat_button)
        left_layout.addWidget(self.search_input)
        left_layout.addWidget(search_buttons_widget)
        left_layout.addWidget(self.advanced_toggle_button)
        left_layout.addWidget(self.advanced_panel)
        left_layout.addWidget(recent_label)
        left_layout.addWidget(self.latest_convo_list)

        return left_panel_widget

    def _create_search_buttons(self) -> QWidget:
        """Creates the widget containing the 'Search' and 'Clear' buttons."""
        top_row = QWidget()
        top_row_layout = QHBoxLayout(top_row)
        top_row_layout.setContentsMargins(0, 0, 0, 0)
        top_row_layout.setSpacing(8)

        self.search_chat_button = QPushButton("Search")
        self.search_chat_button.setStyleSheet("""
            QPushButton { background-color: #555; }
            QPushButton:hover { background-color: #666; }
            QPushButton:pressed { background-color: #777; }
        """)
        self.clear_search_button = QPushButton("Clear")
        self.clear_search_button.setStyleSheet("""
            QPushButton { background-color: #555; }
            QPushButton:hover { background-color: #666; }
            QPushButton:pressed { background-color: #777; }
        """)

        top_row_layout.addWidget(self.search_chat_button)
        top_row_layout.addWidget(self.clear_search_button)
        return top_row

    def _build_advanced_panel(self) -> QWidget:
        """Constructs the collapsible panel for advanced search options."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        panel.setStyleSheet("QWidget { background-color: #2A2B32; border: 1px solid #444; border-radius: 6px; } QLabel { color: #FFF; }")

        # Scope
        row_scope = QWidget()
        row_scope_l = QHBoxLayout(row_scope); row_scope_l.setContentsMargins(0,0,0,0)
        lbl_scope = QLabel("Scope:")
        self.scope_combo = QComboBox()
        self.scope_combo.addItems(["Titles", "Messages"])
        self.scope_combo.setStyleSheet("""
        QComboBox { background-color: #40414F; color: #FFF; border: 1px solid #555; border-radius: 5px; padding: 4px; }
        QComboBox QAbstractItemView {background-color: #2A2B32; color: #FFF; selection-background-color: #444654; selection-color: #FFF; }
        """)
        row_scope_l.addWidget(lbl_scope); row_scope_l.addWidget(self.scope_combo)

        # Roles
        row_roles = QWidget()
        row_roles_l = QHBoxLayout(row_roles); row_roles_l.setContentsMargins(0,0,0,0)
        lbl_roles = QLabel("Roles:")
        self.role_user_cb = QCheckBox("User"); self.role_user_cb.setChecked(True)
        self.role_assistant_cb = QCheckBox("Assistant"); self.role_assistant_cb.setChecked(True)
        for cb in (self.role_user_cb, self.role_assistant_cb):
            cb.setStyleSheet("QCheckBox { color: #FFF; }")
        row_roles_l.addWidget(lbl_roles); row_roles_l.addWidget(self.role_user_cb); row_roles_l.addWidget(self.role_assistant_cb); row_roles_l.addStretch()

        # Date range
        row_dates = QWidget()
        row_dates_l = QHBoxLayout(row_dates); row_dates_l.setContentsMargins(0,0,0,0)
        self.from_cb = QCheckBox("From")
        self.to_cb = QCheckBox("To")
        for cb in (self.from_cb, self.to_cb):
            cb.setStyleSheet("QCheckBox { color: #FFF; }")
        self.from_date = QDateEdit(); self.from_date.setCalendarPopup(True); self.from_date.setDate(QDate.currentDate())
        self.to_date = QDateEdit(); self.to_date.setCalendarPopup(True); self.to_date.setDate(QDate.currentDate())

        for de in (self.from_date, self.to_date):
            de.setEnabled(False)
            de.setStyleSheet("""
                QDateEdit {
                    background-color: #40414F; color: #FFF; border: 1px solid #555;
                    border-radius: 5px; padding: 4px;
                }
                QCalendarWidget QWidget { background-color: #2A2B32; color: #FFF; }
                QCalendarWidget QAbstractItemView {
                    background-color: #2A2B32; color: #FFF;
                    selection-background-color: #444654; selection-color: #FFF;
                }
            """)

        row_dates_l.addWidget(self.from_cb); row_dates_l.addWidget(self.from_date)
        row_dates_l.addSpacing(10)
        row_dates_l.addWidget(self.to_cb); row_dates_l.addWidget(self.to_date)
        row_dates_l.addStretch()

        # Fuzzy threshold slider
        row_slider = QWidget()
        row_slider_l = QHBoxLayout(row_slider); row_slider_l.setContentsMargins(0,0,0,0)
        self.threshold_label = QLabel(f"Fuzzy threshold: {FUZZY_SEARCH_DEFAULT_THRESHOLD}")
        self.threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self.threshold_slider.setMinimum(0); self.threshold_slider.setMaximum(100); self.threshold_slider.setValue(FUZZY_SEARCH_DEFAULT_THRESHOLD)
        self.threshold_slider.setStyleSheet("""
            QSlider::groove:horizontal { height: 6px; background: #444; border-radius: 3px; }
            QSlider::handle:horizontal { background: #4A90E2; width: 14px; margin: -4px 0; border-radius: 7px; }
            QSlider::sub-page:horizontal { background: #4A90E2; }
        """)
        row_slider_l.addWidget(self.threshold_label); row_slider_l.addWidget(self.threshold_slider)

        layout.addWidget(row_scope)
        layout.addWidget(row_roles)
        layout.addWidget(row_dates)
        layout.addWidget(row_slider)

        return panel

    def _setup_center_panel(self) -> QWidget:
        """Protected method for center panel setup."""
        center_panel_widget = QWidget()
        center_panel_widget.setStyleSheet("background-color: #343541;")
        center_layout = QVBoxLayout(center_panel_widget)
        center_layout.setContentsMargins(10, 10, 10, 6)
        center_layout.setSpacing(12)

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setStyleSheet("background-color: #343541; color: #ECECEC; border: none; font-size: 16px;")
        self.chat_display.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

        input_widget = QWidget()
        input_layout = QHBoxLayout(input_widget)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(10)
        input_widget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        self.message_input = ChatInputTextEdit()
        self.message_input.setPlaceholderText("Type your message here...")
        self.message_input.setStyleSheet(STYLE_SHEETS['input'])
        self.message_input.setFixedHeight(72)

        self.send_button = QPushButton("Send")
        self.send_button.setStyleSheet("""
            QPushButton { background-color: #555; }
            QPushButton:hover { background-color: #666; }
            QPushButton:pressed { background-color: #777; }
        """)

        self.upload_button = QPushButton("Upload")
        self.upload_button.setStyleSheet("""
            QPushButton { background-color: #555; }
            QPushButton:hover { background-color: #666; }
            QPushButton:pressed { background-color: #777; }
        """)

        input_layout.addWidget(self.message_input)
        input_layout.addWidget(self.send_button)
        input_layout.addWidget(self.upload_button)

        center_layout.addWidget(self.chat_display)
        spacer = QWidget()
        spacer.setFixedHeight(24)
        center_layout.addWidget(spacer)
        center_layout.addWidget(input_widget)
        center_layout.setStretch(0, 1)
        center_layout.setStretch(2, 0)
        return center_panel_widget

    def _setup_right_history_panel(self) -> QWidget:
        """Protected method for right panel setup."""
        right_panel_widget = QWidget()
        right_layout = QVBoxLayout(right_panel_widget)
        right_layout.setContentsMargins(10, 10, 10, 10)
        right_layout.setSpacing(10)

        self.history_label = QLabel("Conversation History")
        self.history_label.setStyleSheet("color: #FFF; font-size: 16px; font-weight: bold;")

        self.full_history_list = self._create_styled_list()
        self.full_history_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

        self._default_history_delegate = self.full_history_list.itemDelegate()
        self._search_result_delegate = SearchResultDelegate(self.full_history_list)

        right_layout.addWidget(self.history_label)
        right_layout.addWidget(self.full_history_list)
        return right_panel_widget

    def _update_right_panel_title(self):
        self.history_label.setText("Search Results" if self.search_is_active else "Conversation History")

    # ---------- Connections ----------
    def connect_signals(self):
        """Connects all widget signals to their corresponding slots."""
        self.chat_display.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.chat_display.customContextMenuRequested.connect(self.show_chat_display_context_menu)
        self.new_chat_button.clicked.connect(self.start_new_chat)
        self.send_button.clicked.connect(self.send_message)
        self.upload_button.clicked.connect(self.upload_file)
        self.message_input.sendMessage.connect(self.send_message)
        self.latest_convo_list.itemClicked.connect(self.on_conversation_selected)
        self.full_history_list.itemClicked.connect(self.on_conversation_selected)
        self.full_history_list.customContextMenuRequested.connect(self.show_history_context_menu)
        self.search_chat_button.clicked.connect(self.search_chat_history)
        self.search_input.returnPressed.connect(self.search_chat_history)
        self.clear_search_button.clicked.connect(self.clear_search)

        self.advanced_toggle_button.toggled.connect(self.toggle_advanced_panel)
        self.threshold_slider.valueChanged.connect(self.on_threshold_changed)
        self.scope_combo.currentIndexChanged.connect(self.on_scope_changed)
        self.from_cb.toggled.connect(self.from_date.setEnabled)
        self.to_cb.toggled.connect(self.to_date.setEnabled)

    def on_threshold_changed(self, value: int):
        self.threshold_label.setText(f"Fuzzy threshold: {value}")

    def toggle_advanced_panel(self, checked: bool):
        self.advanced_panel.setVisible(checked)
        self.advanced_toggle_button.setText("Advanced ▾" if checked else "Advanced ▸")

    def on_scope_changed(self, idx: int):
        is_messages = (self.scope_combo.currentText() == "Messages")
        self.role_user_cb.setEnabled(is_messages)
        self.role_assistant_cb.setEnabled(is_messages)

    def show_history_context_menu(self, position):
        item = self.full_history_list.itemAt(position)
        if not item: return
        convo_id = item.data(Qt.ItemDataRole.UserRole)
        menu = QMenu()
        menu.setStyleSheet("""
            QMenu { background-color: #343541; color: #FFF; } 
            QMenu::item:selected { background-color: #444654; }
        """)
        rename_action = QAction("Rename", self)
        delete_action = QAction("Delete", self)
        rename_action.triggered.connect(lambda: self.rename_conversation(convo_id))
        delete_action.triggered.connect(lambda: self.delete_conversation(convo_id))
        menu.addAction(rename_action)
        menu.addAction(delete_action)
        menu.exec(self.full_history_list.mapToGlobal(position))

    def show_chat_display_context_menu(self, position):
        menu = self.chat_display.createStandardContextMenu()
        for action in menu.actions():
            if action and action.isEnabled():
                icn = action.icon()
                if not icn.isNull():
                    action.setIcon(make_light_icon(icn))
        menu.exec(self.chat_display.mapToGlobal(position))

    def rename_conversation(self, convo_id: str):
        convo = self.chat_manager.get_conversation(convo_id)
        if not convo: return
        dialog = QInputDialog(self)
        dialog.setWindowTitle("Rename Conversation")
        dialog.setLabelText("Enter new title:")
        dialog.setTextValue(convo.title)
        dialog.setStyleSheet("""
            QInputDialog { background-color: #343541; color: #FFF; }
            QLineEdit { background-color: #40414F; color: #FFF; border: 1px solid #555; }
            QPushButton { background-color: #555; color: #FFF; }
        """)
        if dialog.exec():
            new_title = dialog.textValue().strip()
            if new_title:
                convo.title = new_title
                self.chat_manager.save_conversations()
                self.refresh_ui_lists()
                self.load_conversation_by_id(convo_id)

    def delete_conversation(self, convo_id: str):
        convo = self.chat_manager.get_conversation(convo_id)
        if not convo: return
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Delete Conversation")
        msg_box.setText(f"Are you sure you want to delete '{convo.title}'?")
        msg_box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        msg_box.setDefaultButton(QMessageBox.StandardButton.No)
        msg_box.setStyleSheet("""
            QMessageBox { background-color: #343541; }
            QMessageBox QLabel { color: #FFF; }
            QPushButton { background-color: #555; color: #FFF; min-width: 80px; }
        """)
        if msg_box.exec() == QMessageBox.StandardButton.Yes:
            was_active = self.active_conversation and self.active_conversation.id == convo_id
            self.chat_manager.delete_conversation(convo_id)
            self.refresh_ui_lists()
            if was_active:
                if self.chat_manager.conversations:
                    self.load_conversation_by_id(self.chat_manager.conversations[0].id)
                else:
                    self.start_new_chat()

    # ---------- Search / Filter / Highlight ----------
    def _get_filters(self) -> Tuple:
        query = self.search_input.text().strip()
        scope = self.scope_combo.currentText()
        roles = [role for cb, role in [(self.role_user_cb, "user"), (self.role_assistant_cb, "assistant")] if cb.isChecked()]
        from_dt = datetime.datetime.combine(self.from_date.date().toPyDate(), datetime.datetime.min.time()) if self.from_cb.isChecked() else None
        to_dt = datetime.datetime.combine(self.to_date.date().toPyDate(), datetime.datetime.max.time()) if self.to_cb.isChecked() else None
        threshold = self.threshold_slider.value() / 100.0
        return query, scope, roles, from_dt, to_dt, threshold

    def _filter_and_score_conversations(self, query, scope, roles, from_dt, to_dt, threshold) -> List[Tuple[Conversation, float, Optional[Message]]]:
        results = []
        q_active = bool(query)

        for convo in self.chat_manager.conversations:
            if (from_dt and convo.created_at < from_dt) or (to_dt and convo.created_at > to_dt):
                continue

            score = 0.0
            best_msg_for_display: Optional[Message] = None

            if q_active:
                if scope == "Titles":
                    score = self._fuzzy_score(query, convo.title)
                else:
                    score, best_msg_for_display = self._best_message_score_and_snippet(convo, query, roles)
                
                if score >= threshold:
                    results.append((convo, score, best_msg_for_display))
            else:
                results.append((convo, 0.0, None))
        
        return results

    def _best_message_score_and_snippet(self, convo: Conversation, query: str, roles: List[str]) -> Tuple[float, Optional[Message]]:
        best_score = 0.0
        best_msg: Optional[Message] = None
        for msg in convo.messages:
            if msg.role not in roles:
                continue
            score = self._fuzzy_score(query, msg.content)
            if score > best_score:
                best_score = score
                best_msg = msg
        return best_score, best_msg


    def search_chat_history(self):
        query, scope, roles, from_dt, to_dt, threshold = self._get_filters()
        self.current_search_query = query if query else None
        self.search_is_active = bool(query or from_dt or to_dt)

        self.full_history_list.clear()
        self._update_right_panel_title()

        if not self.search_is_active:
            self.full_history_list.setItemDelegate(self._default_history_delegate)
            self.refresh_ui_lists()
            if self.active_conversation:
                self.display_conversation(self.active_conversation)
            return

        self.full_history_list.setItemDelegate(self._search_result_delegate)

        results = self._filter_and_score_conversations(query, scope, roles, from_dt, to_dt, threshold)
        results.sort(key=lambda t: (t[1], t[0].created_at), reverse=True)
        self._populate_search_results(results, query, scope)

        if self.active_conversation:
            self.display_conversation(self.active_conversation)


    def _populate_search_results(
        self,
        results: List[Tuple[Conversation, float, Optional[Message]]],
        query: str,
        scope: str
    ):
        R = SearchResultDelegate
        for convo, score, msg_opt in results:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, convo.id)

            title_html = self._highlight_html(convo.title, query) if query else html.escape(convo.title)
            date_str = convo.created_at.strftime('%Y-%m-%d %H:%M')
            score_pct_str = f" • Score: {int(round(score*100))}%" if query else ""

            snippet_html = ""
            role_label = ""
            if scope == "Messages" and msg_opt and query:
                snippet_text = msg_opt.content
                if len(snippet_text) > 240:
                    snippet_text = snippet_text[:240] + "…"
                snippet_html = self._highlight_html(snippet_text, query)
                role_label = "You" if msg_opt.role == "user" else "Assistant"

            item.setData(R.TITLE_HTML_ROLE, title_html)
            item.setData(R.DATE_STR_ROLE, date_str)
            item.setData(R.SCORE_STR_ROLE, score_pct_str)
            item.setData(R.SNIPPET_HTML_ROLE, snippet_html)
            item.setData(R.ROLE_LABEL_ROLE, role_label)

            self.full_history_list.addItem(item)

    def clear_search(self):
        self.search_input.clear()
        self.current_search_query = None
        self.search_is_active = False
        self._update_right_panel_title()

        self.full_history_list.setItemDelegate(self._default_history_delegate)
        self.refresh_ui_lists()

        if self.active_conversation:
            self.display_conversation(self.active_conversation)

    # ---------- Chat flow ----------
    def start_new_chat(self):
        self.active_conversation = Conversation()
        self.chat_manager.add_conversation(self.active_conversation)
        self.chat_display.clear()
        self.refresh_ui_lists()
        self.load_conversation_by_id(self.active_conversation.id)

    def upload_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select a File")
        if file_path:
            self.message_input.setText(file_path)

    def send_message(self):
        """
        Adds the user's message to the active conversation, sends the full
        conversation context to the engine, gets a response, and updates the UI.
        """
        user_text = self.message_input.toPlainText().strip()
        if not user_text or not self.active_conversation:
            return

        is_new_convo = not self.active_conversation.messages

        # 1. Add the user's new message to the conversation history first.
        #    This ensures the engine sees the most up-to-date context.
        self.active_conversation.messages.append(Message(role="user", content=user_text))
        
        # 2. Get response from the conversation engine by passing the entire object.
        assistant_response = self.conversation_engine.get_response(self.active_conversation)
        
        # 3. Add the assistant's response to the history.
        self.active_conversation.messages.append(Message(role="assistant", content=assistant_response))

        # If this was the first message, set a title for the conversation.
        if is_new_convo:
            self.active_conversation.title = ' '.join(user_text.split()[:5])

        # 4. Save, refresh the UI, and clear the input.
        self.chat_manager.save_conversations()
        self.refresh_ui_lists()
        self.load_conversation_by_id(self.active_conversation.id)
        self.display_conversation(self.active_conversation)
        self.message_input.clear()
        
    def on_conversation_selected(self, item: QListWidgetItem):
        convo_id = item.data(Qt.ItemDataRole.UserRole)
        if convo_id:
            self.load_conversation_by_id(convo_id)

    def load_conversation_by_id(self, convo_id: str):
        convo = self.chat_manager.get_conversation(convo_id)
        if not convo:
            return

        self.active_conversation = convo
        self.display_conversation(convo)

        for list_widget in [self.latest_convo_list, self.full_history_list]:
            found = False
            for i in range(list_widget.count()):
                item = list_widget.item(i)
                if item and item.data(Qt.ItemDataRole.UserRole) == convo_id:
                    list_widget.setCurrentRow(i)
                    found = True
                    break
            if not found:
                list_widget.setCurrentRow(-1)

    def display_conversation(self, convo: Optional[Conversation]):
        if not convo:
            self.chat_display.clear()
            return
            
        self.chat_display.clear()
        query = self.current_search_query if self.search_is_active else None

        for message in convo.messages:
            color = "#2A2B32" if message.role == 'user' else "#444654"
            author = "You" if message.role == 'user' else "Assistant"
            content_html = self._highlight_html(message.content, query) if query else html.escape(message.content)

            html_block = f"""
            <div style='background-color: {color}; padding: 10px; border-radius: 5px; margin-bottom: 10px;'>
              <p style='color: #D1D5DB; font-weight: bold;'>{author}</p>
              <p style='color: #ECECEC; white-space: pre-wrap;'>{content_html}</p>
            </div>"""
            self.chat_display.append(html_block)

        self.chat_display.verticalScrollBar().setValue(self.chat_display.verticalScrollBar().maximum())

    def refresh_ui_lists(self):
        self._update_right_panel_title()
        current_id = self.active_conversation.id if self.active_conversation else None
        
        self.latest_convo_list.clear()
        recent_convos = self.chat_manager.get_recent_conversations(RECENT_CONVERSATIONS_COUNT)
        for convo in recent_convos:
            item = QListWidgetItem(convo.title)
            item.setData(Qt.ItemDataRole.UserRole, convo.id)
            self.latest_convo_list.addItem(item)

        if not self.search_is_active:
            self.full_history_list.clear()
            for convo in self.chat_manager.conversations:
                item = QListWidgetItem(f"{convo.title} ({convo.created_at.strftime('%Y-%m-%d')})")
                item.setData(Qt.ItemDataRole.UserRole, convo.id)
                self.full_history_list.addItem(item)

        if current_id:
            self.load_conversation_by_id(current_id)