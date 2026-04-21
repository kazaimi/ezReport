import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.models.mathcad_variable_manager import variable_manager

print('=' * 60)
print('Mathcad 变量映射测试')
print('=' * 60)

# 测试 1: 获取所有输入变量
print('\n1. 所有输入变量:')
inputs = variable_manager.get_input_variables()
for var in inputs:
    print(f'   {var.mathcad_alias:20s} - {var.chinese_name}')

# 测试 2: 获取所有输出变量
print('\n2. 所有输出变量:')
outputs = variable_manager.get_output_variables()
for var in outputs:
    print(f'   {var.mathcad_alias:20s} - {var.chinese_name}')

# 测试 3: 变量别名映射
print('\n3. 内部变量名 → Mathcad 别名:')
test_internal_names = ['project_name', 'major_moment', 'minor_moment', 
                       'bolt_shear_capacity', 'bolt_tensile_capacity']
for name in test_internal_names:
    mathcad_alias = variable_manager.map_internal_to_mathcad(name)
    print(f'   {name:30s} → {mathcad_alias}')

# 测试 4: Mathcad 别名 → 内部变量名
print('\n4. Mathcad 别名 → 内部变量名:')
test_aliases = ['Project_Name', 'Mmajor', 'Mminor', 
                'ThboltvR', 'ThbolttR']
for alias in test_aliases:
    internal_name = variable_manager.map_mathcad_to_internal(alias)
    print(f'   {alias:20s} → {internal_name}')

# 测试 5: 根据别名获取变量详细信息
print('\n5. 变量详细信息查询:')
test_aliases = ['Project_Name', 'Mmajor', 'ThboltvR']
for alias in test_aliases:
    var = variable_manager.get_variable_by_alias(alias)
    if var:
        print(f'   {alias}:')
        print(f'      中文名: {var.chinese_name}')
        print(f'      英文名: {var.english_name}')
        print(f'      类型: {var.var_type.value}')
        print(f'      单位: {var.units}')
    else:
        print(f'   {alias}: 未找到')

print('\n' + '=' * 60)
print('测试完成')
print('=' * 60)
