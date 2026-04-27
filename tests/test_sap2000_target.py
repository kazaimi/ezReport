import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.sap2000_interface import SAP2000Interface
from ezReport.core.sap2000_target_extractor import SAP2000TargetExtractor

print('=' * 60)
print('SAP2000 目标节点力提取测试')
print('=' * 60)

sap = SAP2000Interface()

if not sap.connect(visible=True):
    print('无法连接到 SAP2000')
    sys.exit(1)

print('SAP2000 已连接\n')

# 打开测试模型
model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\PvModel-basic.sdb'
print(f'打开模型: {model_path}\n')

if not sap.open_file(model_path):
    print('无法打开模型文件')
    sap.disconnect()
    sys.exit(1)

print('模型已打开\n')

# 创建目标提取器
extractor = SAP2000TargetExtractor(sap)

# 获取所有荷载工况
load_cases = extractor.get_all_load_cases()
print(f'荷载工况数量: {len(load_cases)}')
print('荷载工况列表:')
for i, case in enumerate(load_cases, 1):
    print(f'  {i}. {case}')

# 获取所有节点
joints = extractor.get_all_joints()
print(f'\n节点数量: {len(joints)}')
print('节点列表 (前 10 个):')
for i, joint in enumerate(joints[:10], 1):
    print(f'  {i}. {joint}')

# 获取所有节点力
print('\n获取所有节点力...')
all_forces = extractor.get_node_forces()

print(f'节点力数据数量: {len(all_forces)}')

# 获取汇总信息
summary = extractor.get_node_force_summary(all_forces)
print('\n节点力汇总:')
print(f'  节点数量: {len(summary["nodes"])}')
print(f'  荷载工况数量: {len(summary["load_cases"])}')
print(f'  Fx 范围: {summary["fx_range"]["min"]:.2f} ~ {summary["fx_range"]["max"]:.2f} kN')
print(f'  Fy 范围: {summary["fy_range"]["min"]:.2f} ~ {summary["fy_range"]["max"]:.2f} kN')
print(f'  Fz 范围: {summary["fz_range"]["min"]:.2f} ~ {summary["fz_range"]["max"]:.2f} kN')
print(f'  Mx 范围: {summary["mx_range"]["min"]:.2f} ~ {summary["mx_range"]["max"]:.2f} kN·m')
print(f'  My 范围: {summary["my_range"]["min"]:.2f} ~ {summary["my_range"]["max"]:.2f} kN·m')
print(f'  Mz 范围: {summary["mz_range"]["min"]:.2f} ~ {summary["mz_range"]["max"]:.2f} kN·m')

# 获取最大节点力
max_forces = extractor.get_max_node_forces(all_forces)
print(f'\n最大节点力数量: {len(max_forces)}')

# 显示部分结果
print('\n部分节点力结果 (前 5 条):')
for i, (key, force) in enumerate(list(max_forces.items())[:5], 1):
    print(f'\n  {i}. 节点: {force.node_label}, 荷载工况: {force.load_case}')
    print(f'     Fx = {force.fx:.4f} kN')
    print(f'     Fy = {force.fy:.4f} kN')
    print(f'     Fz = {force.fz:.4f} kN')
    print(f'     Mx = {force.mx:.4f} kN·m')
    print(f'     My = {force.my:.4f} kN·m')
    print(f'     Mz = {force.mz:.4f} kN·m')

sap.disconnect()

print('\n' + '=' * 60)
print('测试完成')
print('=' * 60)
