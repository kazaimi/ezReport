import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.sap2000_interface import SAP2000Interface

print('测试 SAP2000 连接...')

sap = SAP2000Interface()

# 测试连接
result = sap.connect(visible=True)
print(f'连接结果: {result}')
print(f'连接状态: {sap.is_connected}')

if sap.is_connected:
    print('SAP2000 已连接')
    sap.disconnect()
    print('已断开连接')
else:
    print('SAP2000 连接失败')
