import os

print('检查 SAP2000 进程...')

# 使用 tasklist 命令查看进程
result = os.popen('tasklist /FI "IMAGENAME eq SAP2000*.exe"').read()
print(result)

if 'SAP2000' in result:
    print('\n发现 SAP2000 进程正在运行')
else:
    print('\n未发现 SAP2000 进程')

# 查看系统信息
print('\n系统信息:')
os.system('ver')
