import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from PySide6.QtWidgets import QApplication
from ezReport.ui.main_window import MainWindow

app = QApplication(sys.argv)

print('启动主程序...')
window = MainWindow()
window.show()

# 先设置模型路径
model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\PvModel-basic.sdb'
window.sap_model_path_edit.setText(model_path)
print(f'已设置模型路径：{model_path}')

# 等待一下
import time
time.sleep(1)

# 然后连接 SAP2000
print('\n点击连接 SAP2000...')
window._connect_sap2000()

# 等待模型加载
time.sleep(3)

print(f'\n=== 检查结果 ===')
print(f'SAP2000 连接状态：{window.sap2000.is_connected}')
print(f'SAP2000 状态标签：{window.sap_status_label.text()}')
print(f'状态栏消息：{window.statusBar().currentMessage()}')

# 检查 Group 选择器
if window.group_selector:
    groups = window.group_selector.get_selected_groups()
    print(f'Group 数量：{len(groups)}')
    print(f'Group 列表：{groups}')
else:
    print('Group 选择器不存在')

sys.exit(app.exec())
