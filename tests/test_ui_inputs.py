import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from PySide6.QtWidgets import QApplication
from ezReport.ui.main_window import MainWindow

app = QApplication(sys.argv)

window = MainWindow()
window.show()

print('UI 窗口已打开')
print(f'输入变量数量: {window.mathcad_inputs_table.rowCount()}')
print(f'输出变量数量: {window.mathcad_outputs_table.rowCount()}')

# 显示输入变量
print('\n输入变量列表:')
for i in range(window.mathcad_inputs_table.rowCount()):
    alias = window.mathcad_inputs_table.item(i, 0).text()
    value = window.mathcad_inputs_table.item(i, 1).text()
    print(f'  {i+1}. {alias}: {value if value else "(空)"}')

# 显示输出变量
print('\n输出变量列表:')
for i in range(window.mathcad_outputs_table.rowCount()):
    alias = window.mathcad_outputs_table.item(i, 0).text()
    value = window.mathcad_outputs_table.item(i, 1).text()
    print(f'  {i+1}. {alias}: {value if value else "(空)"}')

sys.exit(app.exec())
