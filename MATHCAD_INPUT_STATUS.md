# Mathcad 输入变量状态说明

## 📋 当前状态

### ✅ 已完成
- Mathcad 连接正常
- 模板打开正常
- 输入变量识别正常（19 个输入变量）
- 输出变量识别正常（16 个输出变量）
- 计算功能正常
- 设置输入值功能正常

### ⚠️ 当前限制

**Mathcad 模板中的输入变量没有默认值**

这是因为：
1. Mathcad 模板中的输入变量需要用户根据实际项目来设置
2. 不同的项目有不同的荷载、材料等参数
3. Mathcad API 无法自动获取输入变量的默认值

## 💡 使用方法

### 方法 1：手动输入（推荐用于测试）

1. 连接 Mathcad
2. 在 UI 的 "Mathcad 设置" 标签页中
3. 在输入变量表格的"值"列中手动输入数值
4. 点击"更新 Mathcad"按钮
5. 点击"计算"按钮

### 方法 2：使用快速校核面板

1. 连接 Mathcad
2. 切换到"快速校核"标签页
3. 在表格中手动设置输入值
4. 点击"刷新结果"按钮

### 方法 3：通过代码设置（推荐用于自动化）

```python
from ezReport.core.mathcad_interface import MathcadInterface

mathcad = MathcadInterface()
mathcad.connect()
mathcad.open_worksheet("template.mcdx")

# 设置输入值
mathcad.set_string_input("Project_Name", "项目名称")
mathcad.set_string_input("Code", "项目编号")
mathcad.set_real_input("Mmajor", 100.0, "kN·m")
mathcad.set_real_input("Vmajor", 30.0, "kN")

# 计算
mathcad.calculate()

# 获取结果
result = mathcad.get_real_output("ThboltvR")
```

## 📝 当前输入变量列表

### 项目信息 (6 个)
- Project_Name - 项目名称
- Code - 项目编号
- Reviser - 审核人
- Approver - 批准人
- Rev_Date - 修订日期
- Ver - 版本号

### 荷载数据 (13 个)
- Mmajor - 主要弯矩
- Mminor - 次要弯矩
- Vmajor - 主要剪力
- Vminor - 次要剪力
- Tmax - 最大扭矩
- FSNOWMAX - 最大雪荷载
- FWINDDMAX - 最大风荷载（顺风）
- VWINDDMAX - 最大风剪力（顺风）
- MWINDDMAX - 最大风弯矩（顺风）
- FWINDUMAX - 最大风荷载（上拔）
- VWINDUMAX - 最大风剪力（上拔）
- MWINDUMAX - 最大风弯矩（上拔）
- FDEADMAX - 最大自重荷载

## 🔧 下一步建议

### 选项 1：在 UI 中添加默认值
可以在 UI 中为输入变量设置默认值，例如：
- 项目信息使用模板中的默认值
- 荷载数据设置为 0 或默认值

### 选项 2：从 SAP2000 自动读取
当连接 SAP2000 后，自动将节点力数据填充到 Mathcad 输入变量中

### 选项 3：用户手动输入
保持当前状态，让用户手动输入所有值

## ✅ 测试验证

Mathcad API 功能已验证：
- ✅ 连接 Mathcad
- ✅ 打开模板
- ✅ 识别输入/输出变量
- ✅ 设置输入值
- ✅ 计算
- ✅ 获取输出结果
