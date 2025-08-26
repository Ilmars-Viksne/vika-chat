# scripts/run_vika.py
import sys
from PyQt6.QtWidgets import QApplication

# Import necessary components from the vika package
from vika.ui import VikaUI, STYLE_SHEETS
from vika.engine import DemoConversationEngine
from vika.utils import create_app_icon

def main():
    """Main function to initialize and run the Vika Chat application."""
    app = QApplication(sys.argv)

    # --- Dependency Injection in Action ---
    # 1. Create an instance of the desired conversation engine.
    #    This could be easily swapped with another engine, e.g., an API-based one.
    demo_engine = DemoConversationEngine()

    # 2. Pass the engine instance to the UI.
    main_window = VikaUI(conversation_engine=demo_engine)
    
    # 3. Set application-level styles and icons
    app.setStyleSheet(STYLE_SHEETS['app'])
    app.setWindowIcon(create_app_icon())
    
    main_window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()