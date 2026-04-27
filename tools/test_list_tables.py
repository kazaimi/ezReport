"""
列出 SAP2000 模型中所有可用的表格名称
用于调试导出问题
"""
import comtypes.client
import time
import os

def list_available_tables(model_path: str):
    """列出模型中所有可用的表格"""

    # 连接 SAP2000
    print("启动 SAP2000...")
    try:
        helper = comtypes.client.CreateObject('csiAPIv1.Helper')
        sap_app = helper.CreateObjectProgID("CSI.SAP2000.API.SapObject")
    except:
        sap_app = comtypes.client.CreateObject("CSI.SAP2000.API.SapObject")

    sap_app.ApplicationStart(2, 0)  # 可见模式
    time.sleep(5)

    sap_model = sap_app.SapModel

    # 打开模型
    print(f"打开模型: {model_path}")
    model_path = os.path.abspath(model_path)
    ret = sap_model.File.OpenFile(model_path)
    print(f"OpenFile 返回: {ret}")
    time.sleep(3)

    # 获取数据库表格接口
    db_tables = sap_model.DatabaseTables

    # 尝试获取所有表格列表
    print("\n" + "="*60)
    print("尝试获取表格列表...")
    print("="*60)

    try:
        # 方法1: GetAllTablesInDatabase
        ret = db_tables.GetAllTablesInDatabase()
        print(f"GetAllTablesInDatabase 返回类型: {type(ret)}")
        print(f"返回值: {ret}")

        if isinstance(ret, (list, tuple)):
            for i, item in enumerate(ret):
                print(f"  [{i}]: {type(item)} = {item if not isinstance(item, (list, tuple)) else f'列表({len(item)}项)'}")
                if isinstance(item, (list, tuple)) and len(item) < 50:
                    for j, sub in enumerate(item):
                        print(f"    [{j}]: {sub}")
    except Exception as e:
        print(f"GetAllTablesInDatabase 失败: {e}")

    # 尝试一些常见的表格名称 - 直接尝试导出
    print("\n" + "="*60)
    print("测试常见表格名称（直接导出测试）...")
    print("="*60)

    import tempfile
    temp_dir = tempfile.gettempdir()

    test_tables = [
        "Groups 2 - Assignments",
        "Group Assignments",
        "Groups - Assignments",
        "Groups",
        "Frame Section Assignments",
        "Frame Section Prop Assignments",
        "Joint Reactions",
        "Element Forces - Frames",
        "Frame Forces",
        "Element Forces - Frame",
        "Joint Loads - Force",
        "Joint Loads",
        "Connectivity - Frame",
        "Connectivity",
        "Joint Coordinates",
        "Point Coordinates",
    ]

    available_tables = []

    for table_name in test_tables:
        print(f"\n测试: {table_name}")
        test_file = os.path.join(temp_dir, f"test_{table_name.replace(' ', '_').replace('-', '')}.csv")

        # 删除旧文件
        if os.path.exists(test_file):
            try:
                os.remove(test_file)
            except:
                pass

        try:
            # 设置较短超时
            print(f"  尝试导出到: {test_file}")
            ret = db_tables.GetTableForDisplayCSVFile(table_name, [], 'ALL', 0, test_file)
            print(f"  返回值: {ret}")

            # 检查文件是否生成
            if os.path.exists(test_file):
                size = os.path.getsize(test_file)
                print(f"  [OK] 成功! 文件大小: {size} bytes")
                available_tables.append((table_name, size))

                # 删除测试文件
                try:
                    os.remove(test_file)
                except:
                    pass
            else:
                print(f"  [X] 文件未生成")

        except Exception as e:
            print(f"  [X] 错误: {e}")

    # 汇总结果
    print("\n" + "="*60)
    print("可用的表格:")
    print("="*60)
    for table_name, size in available_tables:
        print(f"  [OK] {table_name} ({size} bytes)")

    # 关闭
    print("\n关闭 SAP2000...")
    try:
        sap_app.Exit()
    except:
        try:
            sap_app.ApplicationQuit()
        except:
            pass

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        # 使用默认模型路径
        model_path = r"C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\PvModel-basic.sdb"
    else:
        model_path = sys.argv[1]

    if not os.path.exists(model_path):
        print(f"模型文件不存在: {model_path}")
        sys.exit(1)

    list_available_tables(model_path)
