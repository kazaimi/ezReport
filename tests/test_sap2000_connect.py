import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')
from ezReport.core.sap2000_interface import SAP2000Interface

print('=' * 60)
print('SAP2000 连接测试')
print('=' * 60)

sap = SAP2000Interface()

print('尝试连接 SAP2000...')
if not sap.connect(visible=True):
    print('连接失败！')
    
    print('\n尝试附加到现有实例...')
    if not sap.attach_to_instance():
        print('附加失败！')
        print('请确保 SAP2000 已安装并已打开模型文件')
        sys.exit(1)
    else:
        print('成功附加到 SAP2000 实例！')
else:
    print('成功连接到 SAP2000！')

print('\nSAP2000 已连接\n')

# 获取模型信息
info = sap.get_model_info()
print('模型信息:')
print(f'  程序: {info.get("program", "N/A")}')
print(f'  版本: {info.get("version", "N/A")}')
print(f'  文件名: {info.get("filename", "N/A")}')

# 打开模型文件
model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\PvModel-basic.sdb'
print(f'\n打开模型: {model_path}')

if sap.open_file(model_path):
    print('模型打开成功！')
    
    # 再次获取模型信息
    info = sap.get_model_info()
    print('\n模型信息 (打开后):')
    print(f'  程序: {info.get("program", "N/A")}')
    print(f'  版本: {info.get("version", "N/A")}')
    print(f'  文件名: {info.get("filename", "N/A")}')
else:
    print('模型打开失败！')

sap.disconnect()

print('\n' + '=' * 60)
print('测试完成')
print('=' * 60)
