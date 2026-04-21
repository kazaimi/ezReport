import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.sap2000_interface import SAP2000Interface

print('测试 SAP2000 连接...')

sap = SAP2000Interface()

if not sap.connect(visible=True):
    print('无法连接到 SAP2000')
    sys.exit(1)

print('SAP2000 已连接')

sap.disconnect()
print('测试完成')
