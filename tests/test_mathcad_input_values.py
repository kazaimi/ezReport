import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.mathcad_interface import MathcadInterface

print('=' * 60)
print('Mathcad 输入变量值测试')
print('=' * 60)

mathcad = MathcadInterface()

if not mathcad.connect(visible=False):
    print('无法连接到 Mathcad Prime')
    sys.exit(1)

print('Mathcad Prime 已连接\n')

template_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\connection check report template EC CODE test .mcdx'
print(f'打开模板: {template_path}\n')

if not mathcad.open_worksheet(template_path):
    print('无法打开模板文件')
    mathcad.quit()
    sys.exit(1)

print('模板已打开\n')

# 获取输入变量
inputs = mathcad.get_inputs()
print(f'输入变量数量: {len(inputs)}')

# 尝试获取每个输入变量的当前值
print('\n尝试获取输入变量的当前值:')
for i, alias in enumerate(inputs, 1):
    # 尝试获取实数值
    value = mathcad.get_real_output(alias)  # 注意：这里用 get_real_output 是因为 Mathcad 中输入变量也可以作为输出
    if value is not None:
        print(f'  {i}. {alias}: {value:.6f}')
    else:
        # 尝试获取字符串值
        str_value = mathcad.get_string_output(alias)
        if str_value is not None:
            print(f'  {i}. {alias}: "{str_value}"')
        else:
            print(f'  {i}. {alias}: (无值，需要用户设置)')

mathcad.close()
mathcad.quit()

print('\n' + '=' * 60)
print('测试完成')
print('=' * 60)
