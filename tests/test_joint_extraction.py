"""
测试 Joint 数据提取功能
"""
import sys
import os
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')

from ezReport.core.sap2000_exporter import SAP2000AutomatedExporter
from ezReport.core.sap2000_csv_parser import SAP2000CSVParser

# 测试配置
MODEL_PATH = r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\ezReport\PvModel-basic.sdb'
OUTPUT_DIR = r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\test_output'

def test_export():
    """测试导出功能"""
    print("=" * 60)
    print("步骤 1: 导出 SAP2000 数据")
    print("=" * 60)

    if not os.path.exists(MODEL_PATH):
        print(f"错误: 模型文件不存在: {MODEL_PATH}")
        return False

    # 创建输出目录
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
    else:
        # 清理旧文件
        import shutil
        for f in os.listdir(OUTPUT_DIR):
            os.remove(os.path.join(OUTPUT_DIR, f))

    exporter = SAP2000AutomatedExporter()

    def progress_callback(msg):
        print(f"  {msg}")

    # 尝试附加到现有实例
    print("尝试附加到现有 SAP2000 实例...")
    if exporter.attach():
        print("成功附加到 SAP2000")
        success = exporter.auto_dump_all_caches(OUTPUT_DIR, callback=progress_callback)
    else:
        print("没有找到运行中的 SAP2000，尝试启动新实例...")
        if exporter.start_sap2000(visible=True):
            if exporter.open_model(MODEL_PATH):
                success = exporter.auto_dump_all_caches(OUTPUT_DIR, callback=progress_callback)
            else:
                print("无法打开模型")
                return False
        else:
            print("无法启动 SAP2000")
            return False

    if success:
        print("\n导出成功!")
        return True
    else:
        print("\n导出失败!")
        return False


def test_parse():
    """测试解析功能"""
    print("\n" + "=" * 60)
    print("步骤 2: 解析 CSV 文件")
    print("=" * 60)

    parser = SAP2000CSVParser(OUTPUT_DIR)

    def progress_callback(msg):
        print(f"  {msg}")

    if not parser.connect(progress_callback=progress_callback):
        print("解析失败!")
        return None

    print("\n解析成功!")
    return parser


def test_tables(parser):
    """测试表数据"""
    print("\n" + "=" * 60)
    print("步骤 3: 检查表数据")
    print("=" * 60)

    # 检查各表数据量
    tables = ['GroupAssignments', 'FrameSections', 'FrameForces',
              'JointReactions', 'JointCoordinates', 'Connectivity',
              'JointLoadAssignments']

    for table in tables:
        try:
            parser.cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = parser.fetchone()[0] if hasattr(parser, 'fetchone') else parser.cursor.fetchone()[0]
            print(f"  {table}: {count} 条记录")
        except Exception as e:
            print(f"  {table}: 错误 - {e}")

    # 检查 JointCoordinates 表内容
    print("\n检查 JointCoordinates 表内容:")
    try:
        parser.cursor.execute("SELECT * FROM JointCoordinates LIMIT 5")
        rows = parser.cursor.fetchall()
        if rows:
            print(f"  列名: Joint, X, Y, Z")
            for row in rows:
                print(f"  {row}")
        else:
            print("  表为空!")
    except Exception as e:
        print(f"  错误: {e}")

    # 检查 Connectivity 表内容
    print("\n检查 Connectivity 表内容:")
    try:
        parser.cursor.execute("SELECT * FROM Connectivity LIMIT 5")
        rows = parser.cursor.fetchall()
        if rows:
            print(f"  列名: Frame, Joint1, Joint2")
            for row in rows:
                print(f"  {row}")
        else:
            print("  表为空!")
    except Exception as e:
        print(f"  错误: {e}")

    # 检查 JointLoadAssignments 表内容
    print("\n检查 JointLoadAssignments 表内容:")
    try:
        parser.cursor.execute("SELECT * FROM JointLoadAssignments LIMIT 5")
        rows = parser.cursor.fetchall()
        if rows:
            print(f"  列名: Joint, LoadCase, CoordSys, F1-F3, M1-M3")
            for row in rows:
                print(f"  {row}")
        else:
            print("  表为空!")
    except Exception as e:
        print(f"  错误: {e}")


def test_coordinate_filter(parser):
    """测试坐标筛选功能"""
    print("\n" + "=" * 60)
    print("步骤 4: 测试坐标筛选")
    print("=" * 60)

    # 测试查找最近节点
    print("测试 find_nearest_joints():")
    try:
        # 使用一个测试坐标
        results = parser.find_nearest_joints(0, 0, 0, radius=None, max_count=5)
        if results:
            print(f"  找到 {len(results)} 个节点:")
            for joint, x, y, z, dist in results:
                print(f"    {joint}: ({x:.2f}, {y:.2f}, {z:.2f}), 距离={dist:.2f}")
        else:
            print("  未找到节点!")
    except Exception as e:
        print(f"  错误: {e}")

    # 测试获取 Frame 端点节点
    print("\n测试 get_joints_for_frames():")
    try:
        # 先获取一些 Frame
        parser.cursor.execute("SELECT DISTINCT Frame FROM FrameSections LIMIT 5")
        frames = [r[0] for r in parser.cursor.fetchall()]
        if frames:
            print(f"  测试 Frame: {frames}")
            joints = parser.get_joints_for_frames(frames)
            if joints:
                print(f"  找到 {len(joints)} 个端点节点: {joints[:10]}...")
            else:
                print("  未找到端点节点!")
        else:
            print("  没有 Frame 数据!")
    except Exception as e:
        print(f"  错误: {e}")


def test_joint_loads(parser):
    """测试节点荷载提取"""
    print("\n" + "=" * 60)
    print("步骤 5: 测试节点荷载提取")
    print("=" * 60)

    # 获取一些节点
    parser.cursor.execute("SELECT DISTINCT Joint FROM JointCoordinates LIMIT 5")
    joints = [r[0] for r in parser.cursor.fetchall()]

    if not joints:
        # 尝试从 JointReactions 获取
        parser.cursor.execute("SELECT DISTINCT Joint FROM JointReactions LIMIT 5")
        joints = [r[0] for r in parser.cursor.fetchall()]

    if joints:
        print(f"测试节点: {joints}")
        loads = parser.get_joint_loads(joints)
        if loads:
            print(f"找到 {len(loads)} 条节点荷载:")
            for load in loads[:5]:
                print(f"  {load}")
        else:
            print("未找到节点荷载数据!")
    else:
        print("没有节点数据!")


def list_csv_files():
    """列出导出的 CSV 文件"""
    print("\n" + "=" * 60)
    print("导出的 CSV 文件:")
    print("=" * 60)

    if os.path.exists(OUTPUT_DIR):
        for f in sorted(os.listdir(OUTPUT_DIR)):
            if f.endswith('.csv') or f.endswith('.txt'):
                filepath = os.path.join(OUTPUT_DIR, f)
                size = os.path.getsize(filepath)
                print(f"  {f}: {size} bytes")
    else:
        print("  输出目录不存在!")


def main():
    print("开始测试 Joint 数据提取功能\n")

    # 步骤 1: 导出
    if not test_export():
        print("\n导出失败，尝试直接解析现有文件...")
        # 检查是否有现有文件
        if os.path.exists(OUTPUT_DIR):
            csv_files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith('.csv')]
            if not csv_files:
                print("没有找到 CSV 文件，测试终止!")
                return

    # 列出 CSV 文件
    list_csv_files()

    # 步骤 2: 解析
    parser = test_parse()
    if not parser:
        return

    # 步骤 3: 检查表数据
    test_tables(parser)

    # 步骤 4: 测试坐标筛选
    test_coordinate_filter(parser)

    # 步骤 5: 测试节点荷载
    test_joint_loads(parser)

    # 清理
    parser.disconnect()

    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()
