import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.mathcad_interface import MathcadInterface

print('=' * 60)
print('Mathcad 输入变量测试')
print('=' * 60)

mathcad = MathcadInterface()

if not mathcad.connect(visible=True):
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
for i, inp in enumerate(inputs, 1):
    print(f'  {i}. {inp}')

# 尝试设置输入值
print('\n设置输入值测试:')
test_values = {
    'Project_Name': '测试项目',
    'Code': 'TEST-001',
    'Mmajor': 100.0,
    'Mminor': 50.0,
    'Vmajor': 30.0,
    'Vminor': 20.0
}

for alias, value in test_values.items():
    if isinstance(value, str):
        success = mathcad.set_string_input(alias, value)
        print(f'  {alias}: "{value}" - {"成功" if success else "失败"}')
    else:
        success = mathcad.set_real_input(alias, value)
        print(f'  {alias}: {value} - {"成功" if success else "失败"}')

# 计算
print('\n计算测试:')
if mathcad.calculate():
    print('计算成功！')
    
    # 获取输出结果
    outputs = mathcad.get_outputs()
    print(f'\n输出变量结果 ({len(outputs)} 个):')
    for i, alias in enumerate(outputs, 1):
        value = mathcad.get_real_output(alias)
        if value is not None:
            print(f'  {alias}: {value:.6f}')
        else:
            str_value = mathcad.get_string_output(alias)
            if str_value is not None:
                print(f'  {alias}: {str_value}')
            else:
                print(f'  {alias}: 无法获取值')
else:
    print('计算失败！')

mathcad.close()
mathcad.quit()

print('\n' + '=' * 60)
print('测试完成')
print('=' * 60)
