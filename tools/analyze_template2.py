import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.mathcad_interface import MathcadInterface

print('=' * 60)
print('Mathcad 模板详细分析')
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

# 检查 worksheet 对象的属性和方法
print('-' * 60)
print('Worksheet 对象属性和方法')
print('-' * 60)

try:
    worksheet = mathcad.worksheet
    print(f'Worksheet 对象类型: {type(worksheet)}')
    print(f'Worksheet 是否存在: {worksheet is not None}')
    
    # 尝试获取属性
    try:
        inputs = worksheet.Inputs
        print(f'Inputs 属性存在: {inputs is not None}')
        if inputs:
            print(f'Inputs 数量: {inputs.Count if hasattr(inputs, "Count") else "未知"}')
    except Exception as e:
        print(f'获取 Inputs 失败: {e}')
    
    try:
        outputs = worksheet.Outputs
        print(f'Outputs 属性存在: {outputs is not None}')
        if outputs:
            print(f'Outputs 数量: {outputs.Count if hasattr(outputs, "Count") else "未知"}')
    except Exception as e:
        print(f'获取 Outputs 失败: {e}')
    
    try:
        regions = worksheet.Regions
        print(f'Regions 属性存在: {regions is not None}')
        if regions:
            print(f'Regions 数量: {regions.Count if hasattr(regions, "Count") else "未知"}')
    except Exception as e:
        print(f'获取 Regions 失败: {e}')
    
    try:
        filename = worksheet.FileName
        print(f'FileName: {filename}')
    except Exception as e:
        print(f'获取 FileName 失败: {e}')
    
    try:
        modified = worksheet.IsModified
        print(f'IsModified: {modified}')
    except Exception as e:
        print(f'获取 IsModified 失败: {e}')
    
except Exception as e:
    print(f'获取 worksheet 属性失败: {e}')

print('\n' + '-' * 60)
print('尝试使用 MathcadPy（如果已安装）')
print('-' * 60)

try:
    import MathcadPy
    print('MathcadPy 已安装')
    
    from MathcadPy import Mathcad
    mathcad2 = Mathcad()
    ws2 = mathcad2.open(template_path)
    
    print(f'输入变量: {ws2.inputs()}')
    print(f'输出变量: {ws2.outputs()}')
    
    mathcad2.close()
    
except ImportError:
    print('MathcadPy 未安装')
except Exception as e:
    print(f'MathcadPy 错误: {e}')

print('\n' + '=' * 60)
print('分析完成')
print('=' * 60)

mathcad.close()
mathcad.quit()
