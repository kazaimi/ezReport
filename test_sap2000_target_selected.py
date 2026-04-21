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
model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\PvModel-basic.sdb'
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

# 获取所有节点
joints = extractor.get_all_joints()
print(f'节点数量: {len(joints)}')

# 用户选择的目标节点和荷载工况
# 这里可以由用户在 UI 中选择
selected_nodes = joints[:5] if len(joints) >= 5 else joints  # 选择前 5 个节点作为示例
selected_load_cases = load_cases[:3] if len(load_cases) >= 3 else load_cases  # 选择前 3 个荷载工况

print(f'\n选择的节点数量: {len(selected_nodes)}')
print(f'选择的荷载工况数量: {len(selected_load_cases)}')

# 获取选中的节点力
print('\n获取选中的节点力...')
target_forces = extractor.get_selected_node_forces(selected_nodes, selected_load_cases)

print(f'目标节点力数量: {len(target_forces)}')

# 显示结果
print('\n目标节点力结果:')
for i, force in enumerate(target_forces, 1):
    print(f'\n{i}. 节点: {force.node_label}, 荷载工况: {force.load_case}')
    print(f'   Fx = {force.fx:.4f} kN')
    print(f'   Fy = {force.fy:.4f} kN')
    print(f'   Fz = {force.fz:.4f} kN')
    print(f'   Mx = {force.mx:.4f} kN·m')
    print(f'   My = {force.my:.4f} kN·m')
    print(f'   Mz = {force.mz:.4f} kN·m')

# 汇总每个节点的最大力
max_forces = extractor.get_max_node_forces(target_forces)
print(f'\n\n每个节点的最大力 ({len(max_forces)} 个):')
for key, force in max_forces.items():
    print(f'\n  节点: {force.node_label}, 荷载工况: {force.load_case}')
    print(f'    合力大小: {(force.fx**2 + force.fy**2 + force.fz**2 + force.mx**2 + force.my**2 + force.mz**2)**0.5:.4f} kN')

sap.disconnect()

print('\n' + '=' * 60)
print('测试完成')
print('=' * 60)
