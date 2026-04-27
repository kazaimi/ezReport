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

# 设置模型路径
model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\PvModel-basic.sdb'
window.sap_model_path_edit.setText(model_path)

# 连接 SAP2000
window._connect_sap2000()

print(f'连接后 SAP2000 连接状态: {window.sap2000.is_connected}')
print(f'SAP2000 状态标签: {window.sap_status_label.text()}')
print(f'Group 数量: {len(window.group_selector.get_selected_groups()) if window.group_selector else 0}')

sys.exit(app.exec())
