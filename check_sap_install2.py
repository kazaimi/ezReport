import os
import subprocess

print('检查 SAP2000 安装路径...')

# 尝试在常见位置查找 SAP2000
sap_paths = [
    r'C:\Program Files\Computers and Structures\SAP2000 24\SAP2000.exe',
    r'C:\Program Files\Computers and Structures\SAP2000 23\SAP2000.exe',
    r'C:\Program Files (x86)\Computers and Structures\SAP2000 24\SAP2000.exe',
    r'C:\Program Files (x86)\Computers and Structures\SAP2000 23\SAP2000.exe'
]

found = False
for path in sap_paths:
    if os.path.exists(path):
        print(f'✓ 找到 SAP2000: {path}')
        found = True
        
        # 尝试启动 SAP2000
        print('\n尝试启动 SAP2000...')
        try:
            subprocess.Popen(path)
            print('✓ SAP2000 已启动')
        except Exception as e:
            print(f'✗ 启动 SAP2000 失败: {e}')
        break

if not found:
    print('✗ 未找到 SAP2000 安装')
