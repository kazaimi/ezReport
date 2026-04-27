"""
Mathcad 模板变量映射配置

此文件定义了软件内部变量名称与 Mathcad 模板变量别名之间的映射关系。

Mathcad 模板变量列表（从模板中自动提取）:
- 输入变量 (19 个):
  1. Mmajor - 主要弯矩
  2. Project_Name - 项目名称
  3. Code - 项目编号/规范
  4. Reviser - 审核人
  5. Approver - 批准人
  6. Rev_Date - 修订日期
  7. Ver - 版本号
  8. Mminor - 次要弯矩
  9. Vmajor - 主要剪力
  10. Vminor - 次要剪力
  11. Tmax - 最大扭矩
  12. FSNOWMAX - 最大雪荷载
  13. FWINDDMAX - 最大风荷载（风压）
  14. VWINDDMAX - 最大风剪力（风压）
  15. MWINDDMAX - 最大风弯矩（风压）
  16. FWINDUMAX - 最大风荷载（风吸）
  17. VWINDUMAX - 最大风剪力（风吸）
  18. MWINDUMAX - 最大风弯矩（风吸）
  18. FDEADMAX - 最大自重荷载

- 输出变量 (16 个):
  1. ThboltvR - 螺栓抗剪承载力
  2. ThbolttR - 螺栓抗拉承载力
  3. ThboltCOMR1 - 螺栓组合承载力 1
  4. ThboltCOMR2 - 螺栓组合承载力 2
  5. FaboltvR - 螺栓抗剪容许值
  6. FaboltTR - 螺栓抗拉容许值
  7. FaboltCOMR1 - 螺栓组合容许值 1
  8. FaboltCOMR2 - 螺栓组合容许值 2
  9. BasemetalbR1 - 基材抗剪承载力 1
  10. BasemetalbR2 - 基材抗剪承载力 2
  11. Emin - 最小值
  12. UboltvR - 螺栓抗剪使用比
  13. UbolttR - 螺栓抗拉使用比
  14. UboltCOMR - 螺栓组合使用比
  15. UBasemetalbR - 基材抗剪使用比
  16. UBasemetalpR - 基材抗拉使用比
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
from enum import Enum


class VariableType(Enum):
    """变量类型"""
    INPUT = "input"
    OUTPUT = "output"


@dataclass
class TemplateVariable:
    """模板变量定义"""
    mathcad_alias: str
    chinese_name: str
    english_name: str
    var_type: VariableType
    description: str = ""
    units: str = ""


# Mathcad 模板变量配置
MATHCAD_TEMPLATE_VARIABLES: List[TemplateVariable] = [
    # 输入变量 - 项目信息
    TemplateVariable(
        mathcad_alias="Project_Name",
        chinese_name="项目名称",
        english_name="Project Name",
        var_type=VariableType.INPUT,
        description="项目名称"
    ),
    TemplateVariable(
        mathcad_alias="Code",
        chinese_name="项目编号",
        english_name="Project Code",
        var_type=VariableType.INPUT,
        description="项目编号或规范编号"
    ),
    TemplateVariable(
        mathcad_alias="Reviser",
        chinese_name="审核人",
        english_name="Reviser",
        var_type=VariableType.INPUT,
        description="审核人姓名"
    ),
    TemplateVariable(
        mathcad_alias="Approver",
        chinese_name="批准人",
        english_name="Approver",
        var_type=VariableType.INPUT,
        description="批准人姓名"
    ),
    TemplateVariable(
        mathcad_alias="Rev_Date",
        chinese_name="修订日期",
        english_name="Revision Date",
        var_type=VariableType.INPUT,
        description="修订日期"
    ),
    TemplateVariable(
        mathcad_alias="Ver",
        chinese_name="版本号",
        english_name="Version",
        var_type=VariableType.INPUT,
        description="版本号"
    ),
    
    # 输入变量 - 荷载数据
    TemplateVariable(
        mathcad_alias="Mmajor",
        chinese_name="主要弯矩",
        english_name="Major Moment",
        var_type=VariableType.INPUT,
        description="主要方向弯矩",
        units="N*mm"
    ),
    TemplateVariable(
        mathcad_alias="Mminor",
        chinese_name="次要弯矩",
        english_name="Minor Moment",
        var_type=VariableType.INPUT,
        description="次要方向弯矩",
        units="N*mm"
    ),
    TemplateVariable(
        mathcad_alias="Vmajor",
        chinese_name="主要剪力",
        english_name="Major Shear",
        var_type=VariableType.INPUT,
        description="主要方向剪力",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="Vminor",
        chinese_name="次要剪力",
        english_name="Minor Shear",
        var_type=VariableType.INPUT,
        description="次要方向剪力",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="Tmax",
        chinese_name="最大扭矩",
        english_name="Maximum Torque",
        var_type=VariableType.INPUT,
        description="最大扭矩",
        units="N*mm"
    ),
    TemplateVariable(
        mathcad_alias="FSNOWMAX",
        chinese_name="最大雪荷载",
        english_name="Maximum Snow Load",
        var_type=VariableType.INPUT,
        description="最大雪荷载",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="FWINDDMAX",
        chinese_name="最大风荷载（风压）",
        english_name="Maximum Wind Load (Downforce)",
        var_type=VariableType.INPUT,
        description="最大风荷载（风压状态）",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="VWINDDMAX",
        chinese_name="最大风剪力（风压）",
        english_name="Maximum Wind Shear (Downforce)",
        var_type=VariableType.INPUT,
        description="最大风剪力（风压状态）",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="MWINDDMAX",
        chinese_name="最大风弯矩（风压）",
        english_name="Maximum Wind Moment (Downforce)",
        var_type=VariableType.INPUT,
        description="最大风弯矩（风压状态）",
        units="N*mm"
    ),
    TemplateVariable(
        mathcad_alias="FWINDUMAX",
        chinese_name="最大风荷载（风吸）",
        english_name="Maximum Wind Load (Uplift)",
        var_type=VariableType.INPUT,
        description="最大风荷载（风吸状态）",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="VWINDUMAX",
        chinese_name="最大风剪力（风吸）",
        english_name="Maximum Wind Shear (Uplift)",
        var_type=VariableType.INPUT,
        description="最大风剪力（风吸状态）",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="MWINDUMAX",
        chinese_name="最大风弯矩（风吸）",
        english_name="Maximum Wind Moment (Uplift)",
        var_type=VariableType.INPUT,
        description="最大风弯矩（风吸状态）",
        units="N*mm"
    ),
    TemplateVariable(
        mathcad_alias="FDEADMAX",
        chinese_name="最大自重荷载",
        english_name="Maximum Dead Load",
        var_type=VariableType.INPUT,
        description="最大自重荷载",
        units="N"
    ),
    
    # 输出变量 - 计算结果
    TemplateVariable(
        mathcad_alias="ThboltvR",
        chinese_name="螺栓抗剪承载力",
        english_name="Bolt Shear Capacity",
        var_type=VariableType.OUTPUT,
        description="螺栓抗剪承载力",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="ThbolttR",
        chinese_name="螺栓抗拉承载力",
        english_name="Bolt Tensile Capacity",
        var_type=VariableType.OUTPUT,
        description="螺栓抗拉承载力",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="ThboltCOMR1",
        chinese_name="螺栓组合承载力 1",
        english_name="Bolt Combined Capacity 1",
        var_type=VariableType.OUTPUT,
        description="螺栓组合承载力（组合 1）",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="ThboltCOMR2",
        chinese_name="螺栓组合承载力 2",
        english_name="Bolt Combined Capacity 2",
        var_type=VariableType.OUTPUT,
        description="螺栓组合承载力（组合 2）",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="FaboltvR",
        chinese_name="螺栓抗剪容许值",
        english_name="Bolt Shear Allowable",
        var_type=VariableType.OUTPUT,
        description="螺栓抗剪容许值",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="FaboltTR",
        chinese_name="螺栓抗拉容许值",
        english_name="Bolt Tensile Allowable",
        var_type=VariableType.OUTPUT,
        description="螺栓抗拉容许值",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="FaboltCOMR1",
        chinese_name="螺栓组合容许值 1",
        english_name="Bolt Combined Allowable 1",
        var_type=VariableType.OUTPUT,
        description="螺栓组合容许值（组合 1）",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="FaboltCOMR2",
        chinese_name="螺栓组合容许值 2",
        english_name="Bolt Combined Allowable 2",
        var_type=VariableType.OUTPUT,
        description="螺栓组合容许值（组合 2）",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="BasemetalbR1",
        chinese_name="基材抗剪承载力 1",
        english_name="Base Metal Shear Capacity 1",
        var_type=VariableType.OUTPUT,
        description="基材抗剪承载力（组合 1）",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="BasemetalbR2",
        chinese_name="基材抗剪承载力 2",
        english_name="Base Metal Shear Capacity 2",
        var_type=VariableType.OUTPUT,
        description="基材抗剪承载力（组合 2）",
        units="N"
    ),
    TemplateVariable(
        mathcad_alias="Emin",
        chinese_name="最小值",
        english_name="Minimum Value",
        var_type=VariableType.OUTPUT,
        description="最小值",
        units=""
    ),
    TemplateVariable(
        mathcad_alias="UboltvR",
        chinese_name="螺栓抗剪使用比",
        english_name="Bolt Shear Utilization",
        var_type=VariableType.OUTPUT,
        description="螺栓抗剪使用比",
        units=""
    ),
    TemplateVariable(
        mathcad_alias="UbolttR",
        chinese_name="螺栓抗拉使用比",
        english_name="Bolt Tensile Utilization",
        var_type=VariableType.OUTPUT,
        description="螺栓抗拉使用比",
        units=""
    ),
    TemplateVariable(
        mathcad_alias="UboltCOMR",
        chinese_name="螺栓组合使用比",
        english_name="Bolt Combined Utilization",
        var_type=VariableType.OUTPUT,
        description="螺栓组合使用比",
        units=""
    ),
    TemplateVariable(
        mathcad_alias="UBasemetalbR",
        chinese_name="基材抗剪使用比",
        english_name="Base Metal Shear Utilization",
        var_type=VariableType.OUTPUT,
        description="基材抗剪使用比",
        units=""
    ),
    TemplateVariable(
        mathcad_alias="UBasemetalpR",
        chinese_name="基材抗拉使用比",
        english_name="Base Metal Tensile Utilization",
        var_type=VariableType.OUTPUT,
        description="基材抗拉使用比",
        units=""
    ),
]


def get_variable_by_alias(alias: str) -> Optional[TemplateVariable]:
    """根据别名获取变量定义"""
    for var in MATHCAD_TEMPLATE_VARIABLES:
        if var.mathcad_alias == alias:
            return var
    return None


def get_input_variables() -> List[TemplateVariable]:
    """获取所有输入变量"""
    return [var for var in MATHCAD_TEMPLATE_VARIABLES if var.var_type == VariableType.INPUT]


def get_output_variables() -> List[TemplateVariable]:
    """获取所有输出变量"""
    return [var for var in MATHCAD_TEMPLATE_VARIABLES if var.var_type == VariableType.OUTPUT]


def get_input_alias_list() -> List[str]:
    """获取所有输入变量别名列表"""
    return [var.mathcad_alias for var in MATHCAD_TEMPLATE_VARIABLES if var.var_type == VariableType.INPUT]


def get_output_alias_list() -> List[str]:
    """获取所有输出变量别名列表"""
    return [var.mathcad_alias for var in MATHCAD_TEMPLATE_VARIABLES if var.var_type == VariableType.OUTPUT]


# 软件内部变量名称与模板变量的映射
# 这个映射用于在 UI 和业务逻辑中使用统一的变量名称
INTERNAL_VARIABLE_MAPPING: Dict[str, str] = {
    # 项目信息
    "project_name": "Project_Name",
    "project_code": "Code",
    "reviser": "Reviser",
    "approver": "Approver",
    "revision_date": "Rev_Date",
    "version": "Ver",
    
    # 荷载数据 - 节点力
    "fx": "FX",  # 待确认：模板中是否有 FX
    "fy": "FY",  # 待确认：模板中是否有 FY
    "fz": "FZ",  # 待确认：模板中是否有 FZ
    "mx": "MX",  # 待确认：模板中是否有 MX
    "my": "MY",  # 待确认：模板中是否有 MY
    "mz": "MZ",  # 待确认：模板中是否有 MZ
    
    # 荷载数据 - 其他
    "major_moment": "Mmajor",
    "minor_moment": "Mminor",
    "major_shear": "Vmajor",
    "minor_shear": "Vminor",
    "max_torque": "Tmax",
    "snow_load": "FSNOWMAX",
    "wind_load_downwind": "FWINDDMAX",
    "wind_shear_downwind": "VWINDDMAX",
    "wind_moment_downwind": "MWINDDMAX",
    "wind_load_uplift": "FWINDUMAX",
    "wind_shear_uplift": "VWINDUMAX",
    "wind_moment_uplift": "MWINDUMAX",
    "dead_load": "FDEADMAX",
    
    # 计算结果
    "bolt_shear_capacity": "ThboltvR",
    "bolt_tensile_capacity": "ThbolttR",
    "bolt_combined_capacity_1": "ThboltCOMR1",
    "bolt_combined_capacity_2": "ThboltCOMR2",
    "bolt_shear_allowable": "FaboltvR",
    "bolt_tensile_allowable": "FaboltTR",
    "bolt_combined_allowable_1": "FaboltCOMR1",
    "bolt_combined_allowable_2": "FaboltCOMR2",
    "base_metal_shear_capacity_1": "BasemetalbR1",
    "base_metal_shear_capacity_2": "BasemetalbR2",
    "minimum_value": "Emin",
    "bolt_shear_utilization": "UboltvR",
    "bolt_tensile_utilization": "UbolttR",
    "bolt_combined_utilization": "UboltCOMR",
    "base_metal_shear_utilization": "UBasemetalbR",
    "base_metal_tensile_utilization": "UBasemetalpR",
}


def map_internal_to_mathcad(internal_name: str) -> Optional[str]:
    """将内部变量名称映射到 Mathcad 模板变量别名"""
    return INTERNAL_VARIABLE_MAPPING.get(internal_name)


def map_mathcad_to_internal(mathcad_alias: str) -> Optional[str]:
    """将 Mathcad 模板变量别名映射到内部变量名称"""
    for internal_name, mathcad_alias_name in INTERNAL_VARIABLE_MAPPING.items():
        if mathcad_alias_name == mathcad_alias:
            return internal_name
    return None
