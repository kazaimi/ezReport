import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from PySide6.QtWidgets import QApplication
from ezReport.ui.main_window import MainWindow

app = QApplication(sys.argv)

print('启动主程序...')
window = MainWindow()
window.show()

print('主程序已启动')
print(f'SAP2000 连接状态: {window.sap2000.is_connected}')

sys.exit(app.exec())
