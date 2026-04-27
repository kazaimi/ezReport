import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from PySide6.QtWidgets import QApplication
from ezReport.ui.group_selector import GroupSelector, ElementTypeSelector, SectionSelector

app = QApplication(sys.argv)

# 创建主窗口
from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout

window = QMainWindow()
window.setWindowTitle("Group 选择器测试")
window.resize(600, 500)

central_widget = QWidget()
main_layout = QVBoxLayout(central_widget)

# 创建选择器
group_selector = GroupSelector()
element_selector = ElementTypeSelector()
section_selector = SectionSelector()

# 添加到布局
main_layout.addWidget(group_selector)
main_layout.addWidget(element_selector)
main_layout.addWidget(section_selector)

window.setCentralWidget(central_widget)

# 模拟数据
groups = ["G1", "G2", "G3", "G4", "G5"]
sections = ["IPE100", "IPE120", "HEA100", "HEA120"]

group_selector.set_groups(groups)
section_selector.set_sections(sections)

window.show()

print('Group 选择器测试窗口已打开')
print(f'Groups: {groups}')
print(f'Sections: {sections}')

sys.exit(app.exec())
