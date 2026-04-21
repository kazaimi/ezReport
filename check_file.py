import os

# 检查模型文件是否存在
model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\PvModel-basic-2026-04-16-14-24-55\PvModel-basic.sdb'

print(f'检查文件是否存在: {model_path}')
print(f'文件存在: {os.path.exists(model_path)}')
print(f'文件大小: {os.path.getsize(model_path) if os.path.exists(model_path) else "N/A"} bytes')

# 检查文件路径是否正确
print(f'绝对路径: {os.path.abspath(model_path)}')
