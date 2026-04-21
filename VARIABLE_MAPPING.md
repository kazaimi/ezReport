# Mathcad 变量映射配置

## 📋 概述

本项目使用了变量映射系统，将软件内部变量名称与 Mathcad 模板变量别名进行统一管理。

---

## 🔍 模板变量列表

### 输入变量 (18 个)

| Mathcad 别名 | 中文名称 | 英文名称 | 单位 | 说明 |
|-------------|---------|---------|------|------|
| Project_Name | 项目名称 | Project Name | - | 项目名称 |
| Code | 项目编号 | Project Code | - | 项目编号或规范编号 |
| Reviser | 审核人 | Reviser | - | 审核人姓名 |
| Approver | 批准人 | Approver | - | 批准人姓名 |
| Rev_Date | 修订日期 | Revision Date | - | 修订日期 |
| Ver | 版本号 | Version | - | 版本号 |
| Mmajor | 主要弯矩 | Major Moment | kN·m | 主要方向弯矩 |
| Mminor | 次要弯矩 | Minor Moment | kn·m | 次要方向弯矩 |
| Vmajor | 主要剪力 | Major Shear | kN | 主要方向剪力 |
| Vminor | 次要剪力 | Minor Shear | kN | 次要方向剪力 |
| Tmax | 最大扭矩 | Maximum Torque | kN·m | 最大扭矩 |
| FSNOWMAX | 最大雪荷载 | Maximum Snow Load | kN | 最大雪荷载 |
| FWINDDMAX | 最大风荷载（顺风） | Maximum Wind Load (Downwind) | kN | 最大风荷载（顺风方向） |
| VWINDDMAX | 最大风剪力（顺风） | Maximum Wind Shear (Downwind) | kN | 最大风剪力（顺风方向） |
| MWINDDMAX | 最大风弯矩（顺风） | Maximum Wind Moment (Downwind) | kN·m | 最大风弯矩（顺风方向） |
| FWINDUMAX | 最大风荷载（上拔） | Maximum Wind Load (Uplift) | kN | 最大风荷载（上拔方向） |
| VWINDUMAX | 最大风剪力（上拔） | Maximum Wind Shear (Uplift) | kN | 最大风剪力（上拔方向） |
| FDEADMAX | 最大自重荷载 | Maximum Dead Load | kN | 最大自重荷载 |

### 输出变量 (16 个)

| Mathcad 别名 | 中文名称 | 英文名称 | 单位 | 说明 |
|-------------|---------|---------|------|------|
| ThboltvR | 螺栓抗剪承载力 | Bolt Shear Capacity | kN | 螺栓抗剪承载力 |
| ThbolttR | 螺栓抗拉承载力 | Bolt Tensile Capacity | kN | 螺栓抗拉承载力 |
| ThboltCOMR1 | 螺栓组合承载力 1 | Bolt Combined Capacity 1 | kN | 螺栓组合承载力（组合 1） |
| ThboltCOMR2 | 螺栓组合承载力 2 | Bolt Combined Capacity 2 | kN | 螺栓组合承载力（组合 2） |
| FaboltvR | 螺栓抗剪容许值 | Bolt Shear Allowable | kN | 螺栓抗剪容许值 |
| FaboltTR | 螺栓抗拉容许值 | Bolt Tensile Allowable | kN | 螺栓抗拉容许值 |
| FaboltCOMR1 | 螺栓组合容许值 1 | Bolt Combined Allowable 1 | kN | 螺栓组合容许值（组合 1） |
| FaboltCOMR2 | 螺栓组合容许值 2 | Bolt Combined Allowable 2 | kN | 螺栓组合容许值（组合 2） |
| BasemetalbR1 | 基材抗剪承载力 1 | Base Metal Shear Capacity 1 | kN | 基材抗剪承载力（组合 1） |
| BasemetalbR2 | 基材抗剪承载力 2 | Base Metal Shear Capacity 2 | kN | 基材抗剪承载力（组合 2） |
| Emin | 最小值 | Minimum Value | - | 最小值 |
| UboltvR | 螺栓抗剪使用比 | Bolt Shear Utilization | - | 螺栓抗剪使用比 |
| UbolttR | 螺栓抗拉使用比 | Bolt Tensile Utilization | - | 螺栓抗拉使用比 |
| UboltCOMR | 螺栓组合使用比 | Bolt Combined Utilization | - | 螺栓组合使用比 |
| UBasemetalbR | 基材抗剪使用比 | Base Metal Shear Utilization | - | 基材抗剪使用比 |
| UBasemetalpR | 基材抗拉使用比 | Base Metal Tensile Utilization | - | 基材抗拉使用比 |

---

## 🔄 变量映射关系

### 内部变量名 → Mathcad 别名

| 内部变量名 | Mathcad 别名 | 说明 |
|-----------|--------------|------|
| project_name | Project_Name | 项目名称 |
| project_code | Code | 项目编号 |
| reviser | Reviser | 审核人 |
| approver | Approver | 批准人 |
| revision_date | Rev_Date | 修订日期 |
| version | Ver | 版本号 |
| major_moment | Mmajor | 主要弯矩 |
| minor_moment | Mminor | 次要弯矩 |
| major_shear | Vmajor | 主要剪力 |
| minor_shear | Vminor | 次要剪力 |
| max_torque | Tmax | 最大扭矩 |
| snow_load | FSNOWMAX | 最大雪荷载 |
| wind_load_downwind | FWINDDMAX | 最大风荷载（顺风） |
| wind_shear_downwind | VWINDDMAX | 最大风剪力（顺风） |
| wind_moment_downwind | MWINDDMAX | 最大风弯矩（顺风） |
| wind_load_uplift | FWINDUMAX | 最大风荷载（上拔） |
| wind_shear_uplift | VWINDUMAX | 最大风剪力（上拔） |
| dead_load | FDEADMAX | 最大自重荷载 |
| bolt_shear_capacity | ThboltvR | 螺栓抗剪承载力 |
| bolt_tensile_capacity | ThbolttR | 螺栓抗拉承载力 |
| bolt_combined_capacity_1 | ThboltCOMR1 | 螺栓组合承载力 1 |
| bolt_combined_capacity_2 | ThboltCOMR2 | 螺栓组合承载力 2 |
| bolt_shear_allowable | FaboltvR | 螺栓抗剪容许值 |
| bolt_tensile_allowable | FaboltTR | 螺栓抗拉容许值 |
| bolt_combined_allowable_1 | FaboltCOMR1 | 螺栓组合容许值 1 |
| bolt_combined_allowable_2 | FaboltCOMR2 | 螺栓组合容许值 2 |
| base_metal_shear_capacity_1 | BasemetalbR1 | 基材抗剪承载力 1 |
| base_metal_shear_capacity_2 | BasemetalbR2 | 基材抗剪承载力 2 |
| minimum_value | Emin | 最小值 |
| bolt_shear_utilization | UboltvR | 螺栓抗剪使用比 |
| bolt_tensile_utilization | UbolttR | 螺栓抗拉使用比 |
| bolt_combined_utilization | UboltCOMR | 螺栓组合使用比 |
| base_metal_shear_utilization | UBasemetalbR | 基材抗剪使用比 |
| base_metal_tensile_utilization | UBasemetalpR | 基材抗拉使用比 |

---

## 💻 使用方法

### 1. 使用变量管理器

```python
from ezReport.models.mathcad_variable_manager import variable_manager

# 获取所有输入变量
inputs = variable_manager.get_input_variables()

# 获取所有输出变量
outputs = variable_manager.get_output_variables()

# 内部变量名 → Mathcad 别名
mathcad_alias = variable_manager.map_internal_to_mathcad("project_name")
# 返回: "Project_Name"

# Mathcad 别名 → 内部变量名
internal_name = variable_manager.map_mathcad_to_internal("Project_Name")
# 返回: "project_name"

# 根据别名获取变量详细信息
var = variable_manager.get_variable_by_alias("Mmajor")
print(var.chinese_name)  # "主要弯矩"
print(var.english_name)  # "Major Moment"
print(var.units)         # "kN·m"
```

### 2. 在 MathcadInterface 中使用

```python
from ezReport.core.mathcad_interface import MathcadInterface

mathcad = MathcadInterface()
mathcad.connect()
mathcad.open_worksheet("template.mcdx")

# 设置输入值
mathcad.set_string_input("Project_Name", "项目名称")
mathcad.set_real_input("Mmajor", 100.0, "kN·m")

# 计算
mathcad.calculate()

# 获取输出结果
result = mathcad.get_real_output("ThboltvR")
```

### 3. 在 UI 中使用

```python
# 在 UI 中使用内部变量名
self.project_name_input.setText("项目名称")

# 保存时转换为 Mathcad 别名
mathcad_alias = variable_manager.map_internal_to_mathcad("project_name")
mathcad.set_string_input(mathcad_alias, self.project_name_input.text())
```

---

## 📁 相关文件

- `ezReport/models/mathcad_variables.py` - 变量定义文件
- `ezReport/models/mathcad_variable_manager.py` - 变量管理器
- `ezReport/core/mathcad_interface.py` - Mathcad 接口
- `ezReport/models/project_info.py` - 项目信息模型

---

## 🎯 变量命名规范

### 内部变量命名规范
- 使用小写字母和下划线
- 例如: `project_name`, `major_moment`, `bolt_shear_capacity`

### Mathcad 模板变量命名规范
- 使用大写字母和下划线
- 例如: `Project_Name`, `Mmajor`, `ThboltvR`

### 映射规则
- 内部变量名转换为小写
- 单词之间使用下划线分隔
- Mathcad 别名保持首字母大写
- 例如: `project_name` → `Project_Name`

---

## ⚠️ 注意事项

1. **变量别名必须唯一**
   - 每个变量的别名在模板中必须是唯一的

2. **变量类型必须匹配**
   - 字符串变量使用 `set_string_input()`
   - 实数变量使用 `set_real_input()`
   - 矩阵变量使用 `set_matrix_input()`

3. **单位必须正确**
   - 设置输入值时，单位字符串要与模板中一致
   - 例如: `"kN·m"`, `"kN"`

4. **先设置输入，再计算**
   - 设置所有输入值后，调用 `calculate()`
   - 然后才能获取输出结果
