import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.mathcad_interface import MathcadInterface

print('=' * 60)
print('Mathcad 模板变量分析')
print('=' * 60)

template_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\connection check report template EC CODE test .mcdx'
print(f'\n模板路径: {template_path}\n')

mathcad = MathcadInterface()

if not mathcad.connect(visible=True):
    print('无法连接到 Mathcad Prime')
    sys.exit(1)

print('Mathcad Prime 已连接\n')

if not mathcad.open_worksheet(template_path):
    print('无法打开模板文件')
    mathcad.quit()
    sys.exit(1)

print('模板已打开\n')

# 获取所有变量信息
print('-' * 60)
print('模板中的所有变量')
print('-' * 60)

inputs = mathcad.get_inputs()
outputs = mathcad.get_outputs()

print(f'\n输入变量 ({len(inputs)} 个):')
for i, var in enumerate(inputs, 1):
    print(f'  {i}. {var}')

print(f'\n输出变量 ({len(outputs)} 个):')
for i, var in enumerate(outputs, 1):
    print(f'  {i}. {var}')

# 获取变量详细信息（如果 API 支持）
print('\n' + '-' * 60)
print('变量详细信息')
print('-' * 60)

if mathcad.mathcad_py:
    print('使用 MathcadPy 获取变量信息')
    # MathcadPy 可能不支持获取详细信息
else:
    print('使用 win32com 获取变量信息')
    # 尝试获取更多详细信息

mathcad.close()
mathcad.quit()

print('\n' + '=' * 60)
print('分析完成')
print('=' * 60)
