import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from PySide6.QtWidgets import QApplication
from ezReport.ui.main_window import MainWindow
import time

app = QApplication(sys.argv)

print('启动主程序...', flush=True)
window = MainWindow()
window.show()

# 先设置模型路径
model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\PvModel-basic.sdb'
window.sap_model_path_edit.setText(model_path)
print(f'已设置模型路径：{model_path}', flush=True)

# 等待一下
time.sleep(2)

# 然后连接 SAP2000
print('\n点击连接 SAP2000...', flush=True)
window._connect_sap2000()

# 等待模型加载
time.sleep(5)

print(f'\n=== 检查结果 ===', flush=True)
print(f'SAP2000 连接状态：{window.sap2000.is_connected}', flush=True)
print(f'SAP2000 状态标签：{window.sap_status_label.text()}', flush=True)
print(f'状态栏消息：{window.statusBar().currentMessage()}', flush=True)

# 检查 Group 选择器
if window.group_selector:
    groups = window.group_selector.get_selected_groups()
    print(f'Group 数量：{len(groups)}', flush=True)
    print(f'Group 列表：{groups}', flush=True)
    
    # 检查表格行数
    print(f'Group 表格行数：{window.group_selector.group_table.rowCount()}', flush=True)
else:
    print('Group 选择器不存在', flush=True)

print('\n测试完成', flush=True)

sys.exit(app.exec())
