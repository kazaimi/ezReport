import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from PySide6.QtWidgets import QApplication
from ezReport.ui.main_window import MainWindow

print('启动主程序...')

app = QApplication(sys.argv)

# 创建窗口
window = MainWindow()
window.show()

print('主程序已启动')
print(f'SAP2000 连接状态: {window.sap2000.is_connected}')

# 尝试连接 SAP2000
print('\n尝试连接 SAP2000...')
window._connect_sap2000()

print(f'连接后 SAP2000 连接状态: {window.sap2000.is_connected}')

sys.exit(app.exec())
