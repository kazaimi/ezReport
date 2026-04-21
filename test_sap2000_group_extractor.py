import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.sap2000_interface import SAP2000Interface
from ezReport.core.sap2000_group_extractor import SAP2000GroupExtractor

print('=' * 60)
print('SAP2000 Group 内力提取测试')
print('=' * 60)

sap = SAP2000Interface()

if not sap.connect(visible=False):
    print('无法连接到 SAP2000')
    sys.exit(1)

print('SAP2000 已连接\n')

model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\PvModel-basic.sdb'
print(f'打开模型: {model_path}\n')

if not sap.open_file(model_path):
    print('无法打开模型文件')
    sap.disconnect()
    sys.exit(1)

print('模型已打开\n')

# 创建 Group 提取器
extractor = SAP2000GroupExtractor(sap)

# 获取所有 Group
groups = extractor.get_all_groups()
print(f'Group 数量: {len(groups)}')
print('Group 列表:')
for i, group in enumerate(groups, 1):
    print(f'  {i}. {group}')

# 测试第一个 Group
if groups:
    test_group = groups[0]
    print(f'\n测试 Group: {test_group}')
    
    # 获取 Group 中的对象
    objects = extractor.get_objects_in_group(test_group)
    print(f'  Frame 数量: {len(objects["Frame"])}')
    print(f'  Joint 数量: {len(objects["Joint"])}')
    
    # 获取截面规格
    sections = extractor.get_sections_in_group(test_group)
    print(f'  截面规格数量: {len(sections)}')
    if sections:
        print(f'  截面规格列表: {sections}')
    
    # 获取荷载工况
    load_cases = sap._get_all_load_cases()
    print(f'\n荷载工况数量: {len(load_cases)}')
    
    # 提取 Frame 内力
    if objects['Frame']:
        print(f'\n提取 Frame 内力...')
        frame_forces = extractor.extract_frame_forces(objects['Frame'][:5], load_cases[:3])
        print(f'  提取了 {len(frame_forces)} 条 Frame 内力')
        if frame_forces:
            print(f'  示例: {frame_forces[0]}')
    
    # 提取 Joint 力
    if objects['Joint']:
        print(f'\n提取 Joint 力...')
        joint_forces = extractor.extract_joint_forces(objects['Joint'][:5], load_cases[:3])
        print(f'  提取了 {len(joint_forces)} 条 Joint 力')
        if joint_forces:
            print(f'  示例: {joint_forces[0]}')

sap.disconnect()

print('\n' + '=' * 60)
print('测试完成')
print('=' * 60)
