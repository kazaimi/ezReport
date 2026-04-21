import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.sap2000_interface import SAP2000Interface
from ezReport.core.sap2000_group_extractor import SAP2000GroupExtractor

print('直接测试 SAP2000 连接和 Group 提取...', flush=True)

sap = SAP2000Interface()

# 连接 SAP2000
if not sap.connect(visible=False):
    print('无法连接 SAP2000', flush=True)
    sys.exit(1)

print('SAP2000 已连接', flush=True)

# 打开模型文件
model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\PvModel-basic.sdb'
if not sap.open_file(model_path):
    print('无法打开模型文件', flush=True)
    sap.disconnect()
    sys.exit(1)

print('模型已打开', flush=True)

# 获取 Group 列表
extractor = SAP2000GroupExtractor(sap)
groups = extractor.get_all_groups()

print(f'Group 数量：{len(groups)}', flush=True)
if groups:
    for i, group in enumerate(groups, 1):
        print(f'  {i}. {group}', flush=True)
else:
    print('模型中没有 Group', flush=True)

sap.disconnect()
print('测试完成', flush=True)
