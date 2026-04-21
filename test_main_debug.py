import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from PySide6.QtWidgets import QApplication
from ezReport.ui.main_window import MainWindow
import time

app = QApplication(sys.argv)

print('启动主程序...')
window = MainWindow()
window.show()

print('主程序已启动')
print(f'SAP2000 连接状态: {window.sap2000.is_connected}')

# 等待 3 秒
time.sleep(3)

# 尝试连接 SAP2000
print('\n尝试连接 SAP2000...')
window._connect_sap2000()

# 等待 3 秒
time.sleep(3)

print(f'连接后 SAP2000 连接状态: {window.sap2000.is_connected}')
print(f'SAP2000 状态标签: {window.sap_status_label.text()}')

sys.exit(app.exec())
