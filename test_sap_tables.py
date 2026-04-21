"""
检查 SAP2000 中可用的表名
"""
import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')

from ezReport.core.sap2000_exporter import SAP2000AutomatedExporter

exporter = SAP2000AutomatedExporter()

if exporter.attach():
    print("已连接到 SAP2000")
    print("\n可用的数据库表:")

    try:
        # 获取可用的表名列表
        tables = exporter.sap_model.DatabaseTables.GetAllTables()
        print(f"返回类型: {type(tables)}")
        print(f"返回内容: {tables}")

        if isinstance(tables, (list, tuple)):
            for i, item in enumerate(tables):
                print(f"  [{i}] {item}")
    except Exception as e:
        print(f"错误: {e}")

        # 尝试另一种方法
        try:
            print("\n尝试 GetTableList...")
            result = exporter.sap_model.DatabaseTables.GetTableList()
            print(f"返回: {result}")
        except Exception as e2:
            print(f"错误: {e2}")

    exporter.sap_model = None
    exporter.sap_app = None
else:
    print("无法连接到 SAP2000")
