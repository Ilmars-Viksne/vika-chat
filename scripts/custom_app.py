# custom_app.py
from PyQt6.QtWidgets import QLabel, QWidget, QHBoxLayout
from vika.ui import VikaUI
from vika.engine import DemoConversationEngine

class CustomVikaUI(VikaUI):
    def _create_left_panel_header(self) -> QWidget:
        """
        Overrides the original header to create a simpler one.
        """
        header_widget = QWidget()
        layout = QHBoxLayout(header_widget)
        
        title = QLabel("My Custom Chat App")
        title.setStyleSheet("color: #FFD700; font-size: 20px; font-weight: bold;")
        
        layout.addWidget(title)
        return header_widget

# Now run this custom UI
if __name__ == "__main__":
    import sys
    from PyQt6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    engine = DemoConversationEngine()
    
    # Instantiate the custom UI class instead of the original
    window = CustomVikaUI(conversation_engine=engine)
    
    window.show()
    sys.exit(app.exec())