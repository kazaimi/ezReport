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

# 检查 SAP2000 连接
if not window.sap2000.is_connected:
    print('SAP2000 未连接，尝试连接...')
    
    # 设置模型路径
    model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\PvModel-basic.sdb'
    window.sap_model_path_edit.setText(model_path)
    
    # 尝试连接
    result = window._connect_sap2000()
    print(f'连接结果: {result}')
    print(f'连接后 SAP2000 连接状态: {window.sap2000.is_connected}')

sys.exit(app.exec())
