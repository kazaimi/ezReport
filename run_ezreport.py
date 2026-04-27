import os
import sys

# Add project root to path (directory containing this script)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ezReport.ui.main_window import MainWindow
from PySide6.QtWidgets import QApplication

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
