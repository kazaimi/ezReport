import sys
import psutil

print('检查 SAP2000 进程...')

for proc in psutil.process_iter(['pid', 'name']):
    try:
        if 'SAP2000' in proc.info['name']:
            print(f'找到 SAP2000 进程: PID={proc.info["pid"]}, Name={proc.info["name"]}')
    except:
        pass

print('检查完成')
