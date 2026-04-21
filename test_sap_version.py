import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.sap2000_interface import SAP2000Interface

sap = SAP2000Interface()

if not sap.connect(visible=False):
    print('无法连接到 SAP2000')
    sys.exit(1)

print('SAP2000 已连接')

# 获取版本信息
try:
    ret, prog, ver = sap.sap_model.GetVersion()
    print(f'SAP2000 版本: {prog} {ver}')
except Exception as e:
    print(f'获取版本失败: {e}')

# 获取模型文件名
try:
    ret, name = sap.sap_model.GetModelFilename()
    print(f'当前模型文件: {name}')
except Exception as e:
    print(f'获取模型文件失败: {e}')

sap.disconnect()
print('测试完成')
