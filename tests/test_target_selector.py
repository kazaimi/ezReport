import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from PySide6.QtWidgets import QApplication
from ezReport.ui.target_selector import TargetNodeSelector

app = QApplication(sys.argv)

selector = TargetNodeSelector()
selector.setWindowTitle("目标节点选择器")
selector.resize(600, 400)

# 模拟数据
load_cases = ["D", "L", "EX", "EY", "WIND_X", "WIND_Y"]
nodes = ["J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9", "J10"]

selector.set_load_cases(load_cases)
selector.set_nodes(nodes)

selector.show()

print('目标节点选择器已打开')
print(f'荷载工况: {load_cases}')
print(f'节点: {nodes}')

sys.exit(app.exec())
