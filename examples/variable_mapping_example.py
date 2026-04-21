"""
Mathcad 变量映射使用示例

本示例演示如何使用变量映射系统将 SAP2000 节点力数据传递到 Mathcad 模板。
"""

import sys
sys.path.insert(0, r'c:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1')

from ezReport.core.mathcad_interface import MathcadInterface
from ezReport.core.sap2000_interface import SAP2000Interface
from ezReport.models.project_info import ProjectInfo, NodeForce
from ezReport.models.mathcad_variable_manager import variable_manager


def example_1_basic_variable_mapping():
    """示例 1: 基本变量映射"""
    print("=" * 60)
    print("示例 1: 基本变量映射")
    print("=" * 60)
    
    # 显示变量映射关系
    print("\n内部变量名 → Mathcad 别名:")
    mapping = variable_manager.map_internal_to_mathcad("project_name")
    print(f"  project_name → {mapping}")
    
    mapping = variable_manager.map_internal_to_mathcad("major_moment")
    print(f"  major_moment → {mapping}")
    
    # 显示变量详细信息
    print("\n变量详细信息:")
    var = variable_manager.get_variable_by_alias("Mmajor")
    if var:
        print(f"  别名: {var.mathcad_alias}")
        print(f"  中文名: {var.chinese_name}")
        print(f"  英文名: {var.english_name}")
        print(f"  类型: {var.var_type.value}")
        print(f"  单位: {var.units}")


def example_2_project_info_mapping():
    """示例 2: 项目信息映射"""
    print("\n" + "=" * 60)
    print("示例 2: 项目信息映射")
    print("=" * 60)
    
    # 创建项目信息
    project_info = ProjectInfo(
        project_name="某桥梁工程",
        project_code="BR-2024-001",
        checker="张三",
        approver="李四",
        revision_date="2024-04-17",
        version="V1.0"
    )
    
    # 映射到 Mathcad 变量
    print("\n项目信息 → Mathcad 变量:")
    mathcad_vars = [
        ("project_name", "Project_Name"),
        ("project_code", "Code"),
        ("checker", "Reviser"),
        ("approver", "Approver"),
        ("revision_date", "Rev_Date"),
        ("version", "Ver")
    ]
    
    for internal_name, mathcad_alias in mathcad_vars:
        value = getattr(project_info, internal_name, "")
        print(f"  {internal_name}: {value} → {mathcad_alias}")


def example_3_node_force_mapping():
    """示例 3: 节点力映射"""
    print("\n" + "=" * 60)
    print("示例 3: 节点力映射")
    print("=" * 60)
    
    # 创建节点力数据
    node_force = NodeForce(
        node_id=1001,
        node_label="NODE-1001",
        fx=10.5,
        fy=20.3,
        fz=100.0,
        mx=5.0,
        my=8.0,
        mz=15.0,
        load_case="D+L+W"
    )
    
    # 映射到 Mathcad 变量
    print("\n节点力 → Mathcad 变量:")
    force_mapping = [
        ("fx", "FX"),  # 待确认：模板中是否有 FX
        ("fy", "FY"),  # 待确认：模板中是否有 FY
        ("fz", "FZ"),  # 待确认：模板中是否有 FZ
        ("mx", "MX"),  # 待确认：模板中是否有 MX
        ("my", "MY"),  # 待确认：模板中是否有 MY
        ("mz", "MZ"),  # 待确认：模板中是否有 MZ
    ]
    
    for internal_name, mathcad_alias in force_mapping:
        value = getattr(node_force, internal_name, 0)
        print(f"  {internal_name}: {value} → {mathcad_alias}")


def example_4_full_workflow():
    """示例 4: 完整工作流程"""
    print("\n" + "=" * 60)
    print("示例 4: 完整工作流程")
    print("=" * 60)
    
    print("\n工作流程:")
    print("  1. 连接 SAP2000 并读取节点力")
    print("  2. 连接 Mathcad 并打开模板")
    print("  3. 设置项目信息变量")
    print("  4. 设置节点力变量")
    print("  5. 触发计算")
    print("  6. 获取计算结果")
    print("  7. 保存或导出报告")
    
    print("\n代码示例:")
    print("""
    # 1. 连接 SAP2000
    sap = SAP2000Interface()
    sap.connect()
    sap.open_model("model.sdb")
    
    # 2. 读取节点力
    node_forces = sap.get_node_forces(node_id=1001)
    
    # 3. 连接 Mathcad
    mathcad = MathcadInterface()
    mathcad.connect()
    mathcad.open_worksheet("template.mcdx")
    
    # 4. 设置项目信息
    mathcad.set_string_input("Project_Name", "项目名称")
    mathcad.set_string_input("Code", "项目编号")
    
    # 5. 设置节点力
    mathcad.set_real_input("Mmajor", node_forces.mz, "kN·m")
    mathcad.set_real_input("Vmajor", node_forces.fy, "kN")
    
    # 6. 计算
    mathcad.calculate()
    
    # 7. 获取结果
    result = mathcad.get_real_output("ThboltvR")
    print(f"计算结果: {result}")
    
    # 8. 保存
    mathcad.save_as("output.mcdx")
    mathcad.save_as_pdf("report.pdf")
    """)


def example_5_variable_manager_usage():
    """示例 5: 变量管理器使用"""
    print("\n" + "=" * 60)
    print("示例 5: 变量管理器使用")
    print("=" * 60)
    
    print("\n获取所有输入变量:")
    inputs = variable_manager.get_input_variables()
    for var in inputs[:5]:  # 只显示前 5 个
        print(f"  - {var.mathcad_alias}: {var.chinese_name}")
    
    print("\n获取所有输出变量:")
    outputs = variable_manager.get_output_variables()
    for var in outputs[:5]:  # 只显示前 5 个
        print(f"  - {var.mathcad_alias}: {var.chinese_name}")
    
    print("\n搜索变量:")
    search_results = variable_manager.get_variables_by_chinese_name("螺栓")
    for var in search_results:
        print(f"  - {var.mathcad_alias}: {var.chinese_name}")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Mathcad 变量映射使用示例")
    print("=" * 60)
    
    example_1_basic_variable_mapping()
    example_2_project_info_mapping()
    example_3_node_force_mapping()
    example_4_full_workflow()
    example_5_variable_manager_usage()
    
    print("\n" + "=" * 60)
    print("示例完成")
    print("=" * 60)
