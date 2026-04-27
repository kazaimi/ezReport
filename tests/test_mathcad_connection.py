import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.mathcad_interface import MathcadInterface

print('=' * 60)
print('Mathcad 连接测试')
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

# 获取输出变量
outputs = mathcad.get_outputs()
print(f'输出变量数量: {len(outputs)}')
for i, out in enumerate(outputs, 1):
    print(f'  {i}. {out}')

# 尝试计算
print('\n开始计算...')
if mathcad.calculate():
    print('计算成功！')
    
    # 获取所有输出结果
    print('\n输出变量结果:')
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
