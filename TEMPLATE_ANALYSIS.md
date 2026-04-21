# Mathcad 模板分析报告

## 📋 模板信息
- **模板文件**: `connection check report template EC CODE test .mcdx`
- **分析日期**: 2026-04-17

---

## 🔍 分析结果

### 1. 输入变量 ✅
模板中已设置 **1 个输入变量**：

| 序号 | 变量别名 | 说明 |
|------|----------|------|
| 1 | `Mmajor` | 主要弯矩输入 |

### 2. 输出变量 ❌
模板中 **没有设置输出变量**

### 3. 文本框 ❌
Mathcad API **不支持直接访问文本框内容**，这是 API 的限制。

---

## 💡 重要发现

### Mathcad API 的限制

1. **只能操作输入/输出变量**
   - 通过 API 可以读写标记为 Input/Output 的变量
   - 无法直接读取或修改普通文本框内容

2. **文本框需要特殊处理**
   - 如果需要修改项目信息等文本内容，需要：
     - 在模板中创建变量（如 `project_name`）
     - 将变量标记为 Input/Output
     - 使用文本框引用该变量（如 `{project_name}`）

3. **推荐的模板结构**
```
[输入变量区域]
project_name := "项目名称"  (标记为 Input)
project_code := "项目编号"  (标记为 Input)
...

[计算区域]
Fx := 0 kN  (标记为 Input)
Fy := 0 kN  (标记为 Input)
...

[输出变量区域]
result := Fx + Fy  (标记为 Output)

[显示区域]
项目名称: {project_name}
计算结果: {result}
```

---

## 🛠️ 解决方案

### 方案 1：修改模板，使用变量代替文本框

在 Mathcad 中：
1. 创建变量 `project_name`，标记为 Input
2. 在文本框中使用 `{project_name}` 引用该变量
3. Python 中通过 `set_string_input("project_name", "新项目名称")` 修改

### 方案 2：使用占位符替换

1. 在模板中使用特殊标记，如 `{{PROJECT_NAME}}`
2. 先保存为 .mcdx
3. 用 Python 读取文件内容，替换占位符
4. 保存为新文件

### 方案 3：使用 Excel 作为中间层

1. 在 Excel 中准备项目信息
2. 将 Excel 数据传递给 Mathcad
3. Mathcad 读取 Excel 并生成报告

---

## 📝 下一步建议

1. **在 Mathcad 中添加更多输入变量**
   - 项目信息（项目名称、编号、人员等）
   - 节点力数据（Fx, Fy, Fz, Mx, My, Mz）
   - 计算参数

2. **设置输出变量**
   - 计算结果
   - 验算结论

3. **测试 API 功能**
   - 设置输入值
   - 计算
   - 获取输出结果

---

## 📚 相关代码

### 获取输入变量
```python
from ezReport.core.mathcad_interface import MathcadInterface

mathcad = MathcadInterface()
mathcad.connect()
mathcad.open_worksheet("template.mcdx")

inputs = mathcad.get_inputs()  # 返回 ['Mmajor']
```

### 设置输入值
```python
mathcad.set_real_input("Mmajor", 100.0, "kN·m")
```

### 计算并获取输出
```python
mathcad.calculate()
result = mathcad.get_real_output("result_alias")
```

---

## ⚠️ 注意事项

1. **Mathcad Prime API 主要用于变量操作**
2. **文本框内容无法通过 API 直接修改**
3. **建议将所有需要修改的内容定义为变量**
4. **使用 `{variable_name}` 语法在文本框中引用变量**
