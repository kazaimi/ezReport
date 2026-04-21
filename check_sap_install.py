import winreg
import sys

def check_sap2000_registry():
    """检查 SAP2000 注册表项"""
    print('检查 SAP2000 注册表项...')
    
    # 检查 64 位注册表
    try:
        key = winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, 'CSI.SAP2000.API.SapObject', 0, winreg.KEY_READ)
        print('✓ 找到 CSI.SAP2000.API.SapObject 注册表项')
        winreg.CloseKey(key)
    except FileNotFoundError:
        print('✗ 未找到 CSI.SAP2000.API.SapObject 注册表项')
    
    # 检查 32 位注册表
    try:
        key = winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, 'CSI.SAP2000.API.SapObject.1', 0, winreg.KEY_READ)
        print('✓ 找到 CSI.SAP2000.API.SapObject.1 注册表项')
        winreg.CloseKey(key)
    except FileNotFoundError:
        print('✗ 未找到 CSI.SAP2000.API.SapObject.1 注册表项')

def check_comtypes():
    """检查 comtypes 是否可用"""
    print('\n检查 comtypes...')
    try:
        import comtypes
        print(f'✓ comtypes 已安装: {comtypes.__version__}')
        
        # 尝试获取 CLSID
        from comtypes.client import CreateObject
        print('✓ comtypes.client.CreateObject 可用')
        
    except ImportError as e:
        print(f'✗ comtypes 未安装: {e}')

def check_python_architecture():
    """检查 Python 架构"""
    print('\n检查 Python 架构...')
    print(f'Python 版本: {sys.version}')
    print(f'Python 架构: {"64位" if sys.maxsize > 2**32 else "32位"}')

if __name__ == '__main__':
    check_sap2000_registry()
    check_comtypes()
    check_python_architecture()
