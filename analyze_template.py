import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.mathcad_interface import MathcadInterface

print('=' * 60)
print('Mathcad 模板分析工具')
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

print('-' * 60)
print('1. 输入变量')
print('-' * 60)
inputs = mathcad.get_inputs()
if inputs:
    for i, inp in enumerate(inputs, 1):
        print(f'  {i}. {inp}')
else:
    print('  (无输入变量)')

print('\n' + '-' * 60)
print('2. 输出变量')
print('-' * 60)
outputs = mathcad.get_outputs()
if outputs:
    for i, out in enumerate(outputs, 1):
        print(f'  {i}. {out}')
else:
    print('  (无输出变量)')

print('\n' + '-' * 60)
print('3. 文档区域')
print('-' * 60)
regions = mathcad.get_all_regions()
if regions:
    print(f'  共找到 {len(regions)} 个区域:\n')
    for region in regions:
        print(f"  区域 #{region['index']}:")
        print(f"    类型: {region['type']}")
        print(f"    位置: Top={region['top']}, Left={region['left']}, Bottom={region['bottom']}, Right={region['right']}")
        
        if region['type'] == 'Text':
            content = mathcad.get_text_region(region['index'])
            if content:
                preview = content[:100] + '...' if len(content) > 100 else content
                print(f"    内容预览: {preview}")
        print()
else:
    print('  (无法获取区域信息)')

print('\n' + '-' * 60)
print('4. 文本框内容详情')
print('-' * 60)
text_regions = [r for r in regions if r['type'] == 'Text']
if text_regions:
    for region in text_regions:
        print(f"\n文本框 #{region['index']}:")
        content = mathcad.get_text_region(region['index'])
        if content:
            print(f"{content}")
else:
    print('  (无文本框)')

print('\n' + '=' * 60)
print('分析完成')
print('=' * 60)

mathcad.close()
mathcad.quit()
