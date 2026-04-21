# Mathcad 变量映射配置总结

## 📋 完成的工作

### 1. 模板变量分析 ✅

从 Mathcad 模板中成功提取了所有变量：

- **输入变量**: 18 个
  - 项目信息: Project_Name, Code, Reviser, Approver, Rev_Date, Ver
  - 荷载数据: Mmajor, Mminor, Vmajor, Vminor, Tmax, FSNOWMAX, FWINDDMAX, VWINDDMAX, MWINDDMAX, FWINDUMAX, VWINDUMAX, FDEADMAX

- **输出变量**: 16 个
  - 螺栓计算: ThboltvR, ThbolttR, ThboltCOMR1, ThboltCOMR2, FaboltvR, FaboltTR, FaboltCOMR1, FaboltCOMR2
  - 基材计算: BasemetalbR1, BasemetalbR2, Emin, UboltvR, UbolttR, UboltCOMR, UBasemetalbR, UBasemetalpR

### 2. 变量映射系统 ✅

创建了完整的变量映射系统：

#### 文件结构
```
ezReport/
├── models/
│   ├── mathcad_variables.py          # 变量定义
│   ├── mathcad_variable_manager.py   # 变量管理器
│   └── project_info.py               # 项目信息模型（已更新）
├── core/
│   └── mathcad_interface.py          # Mathcad 接口（已更新）
└── examples/
    └── variable_mapping_example.py   # 使用示例
```

#### 核心功能
1. **变量定义**: `mathcad_variables.py`
   - 定义所有模板变量的详细信息
   - 包含中文名、英文名、单位、类型等属性

2. **变量管理器**: `mathcad_variable_manager.py`
   - 统一管理所有变量
   - 提供变量查询、映射等功能

3. **映射关系**: `INTERNAL_VARIABLE_MAPPING`
   - 内部变量名 ↔ Mathcad 别名
   - 例如: `project_name` ↔ `Project_Name`

### 3. 变量命名规范 ✅

#### 内部变量命名
- 使用小写字母和下划线
- 例如: `project_name`, `major_moment`

#### Mathcad 模板变量命名
- 使用大写字母和下划线
- 例如: `Project_Name`, `Mmajor`

#### 映射规则
- 内部变量名转换为小写
- 单词之间使用下划线分隔
- Mathcad 别名保持首字母大写

### 4. 使用方法 ✅

#### 基本使用
```python
from ezReport.models.mathcad_variable_manager import variable_manager

# 内部变量名 → Mathcad 别名
mathcad_alias = variable_manager.map_internal_to_mathcad("project_name")
# 返回: "Project_Name"

# Mathcad 别名 → 内部变量名
internal_name = variable_manager.map_mathcad_to_internal("Project_Name")
# 返回: "project_name"

# 获取变量详细信息
var = variable_manager.get_variable_by_alias("Mmajor")
print(var.chinese_name)  # "主要弯矩"
print(var.units)         # "kN·m"
```

#### 完整工作流程
```python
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

# 8. 保存
mathcad.save_as("output.mcdx")
mathcad.save_as_pdf("report.pdf")
```

### 5. 文档 ✅

创建了完整的文档：

1. **VARIABLE_MAPPING.md** - 变量映射配置文档
   - 所有变量的详细列表
   - 映射关系表
   - 使用方法
   - 命名规范

2. **TEMPLATE_ANALYSIS.md** - 模板分析报告
   - 模板变量分析结果
   - API 限制说明
   - 解决方案

3. **examples/variable_mapping_example.py** - 使用示例
   - 基本变量映射
   - 项目信息映射
   - 节点力映射
   - 完整工作流程
   - 变量管理器使用

---

## 🎯 关键特性

### 1. 统一变量管理
- 所有变量集中管理
- 提供统一的查询接口
- 支持变量搜索和过滤

### 2. 双向映射
- 内部变量名 ↔ Mathcad 别名
- 自动转换变量名称
- 减少手动配置错误

### 3. 详细信息
- 每个变量包含详细信息
- 中文名、英文名、单位、类型
- 便于 UI 显示和文档生成

### 4. 易用性
- 简单的 API 接口
- 完整的使用示例
- 详细的文档说明

---

## 📝 后续工作

### 1. UI 集成
- 在 UI 中使用内部变量名
- 自动转换为 Mathcad 别名
- 支持变量值的双向绑定

### 2. 自动映射
- 从 SAP2000 读取节点力
- 自动映射到 Mathcad 变量
- 支持荷载组合

### 3. 报告生成
- 从 Mathcad 获取计算结果
- 自动生成计算报告
- 支持多种格式导出

---

## 🔍 验证结果

### 变量映射测试 ✅
```
内部变量名 → Mathcad 别名:
  project_name → Project_Name
  major_moment → Mmajor
  minor_moment → Mminor

Mathcad 别名 → 内部变量名:
  Project_Name → project_name
  Mmajor → major_moment
  Mminor → minor_moment
```

### 变量详细信息 ✅
```
变量: Mmajor
  中文名: 主要弯矩
  英文名: Major Moment
  类型: input
  单位: kN·m
```

---

## ⚠️ 注意事项

1. **变量别名必须唯一**
   - 每个变量在模板中必须有唯一的别名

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

---

## 📚 相关文件

- `ezReport/models/mathcad_variables.py` - 变量定义
- `ezReport/models/mathcad_variable_manager.py` - 变量管理器
- `ezReport/models/project_info.py` - 项目信息模型
- `ezReport/core/mathcad_interface.py` - Mathcad 接口
- `VARIABLE_MAPPING.md` - 变量映射配置文档
- `TEMPLATE_ANALYSIS.md` - 模板分析报告
- `examples/variable_mapping_example.py` - 使用示例

---

## ✅ 总结

已完成 Mathcad 模板变量的统一管理，建立了完整的变量映射系统。所有变量都已从模板中提取并配置了详细的元数据，支持双向映射和统一查询。后续可以基于此系统实现 SAP2000 节点力的自动映射和计算报告的自动生成。
