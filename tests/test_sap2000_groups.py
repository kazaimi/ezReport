import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.sap2000_interface import SAP2000Interface

print('=' * 60)
print('SAP2000 Group 提取测试')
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

# 尝试获取所有 groups
try:
    ret, num_groups, group_names = sap.sap_model.GroupDef.GetNameList()
    if ret == 0:
        print(f'Group 数量: {num_groups}')
        print('Group 列表:')
        for i, name in enumerate(group_names, 1):
            print(f'  {i}. {name}')
            
            # 尝试获取 group 中的节点
            try:
                ret, num_objects, object_names, object_types = sap.sap_model.GroupDef.GetObjectsInGroup(name)
                if ret == 0:
                    print(f'     包含 {num_objects} 个对象:')
                    for j, obj_name in enumerate(object_names[:5], 1):
                        print(f'       {j}. {obj_name} (类型: {object_types[j-1] if j <= len(object_types) else "N/A"})')
                    if num_objects > 5:
                        print(f'       ... (共 {num_objects} 个)')
            except Exception as e:
                print(f'     获取对象失败: {e}')
    else:
        print('无法获取 Group 列表')
except Exception as e:
    print(f'获取 Group 失败: {e}')

sap.disconnect()

print('\n' + '=' * 60)
print('测试完成')
print('=' * 60)
