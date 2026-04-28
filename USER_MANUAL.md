# ezReport v1.1 用户手册

## 软件简介

ezReport 是一款用于从 SAP2000 结构分析模型中提取内力数据，并自动生成 Mathcad Prime 计算报告的桌面工具。支持在线（COM API 直连）与离线（CSV 文件解析）两种数据获取方式。

**适用场景：** 光伏支架、钢结构节点等结构专业的 SAP2000 模型内力提取与报告编制。

---

## 系统要求

| 项目 | 要求 |
|------|------|
| 操作系统 | Windows 10 / 11（64 位） |
| SAP2000 | v14 及以上（在线模式必需，离线模式不需要） |
| Mathcad Prime | 用于报告生成（可选，仅生成报告时需要） |
| 硬盘空间 | ≥ 200 MB |

---

## 安装与启动

### 便携版（推荐）

直接解压 `ezReport.zip`，双击 `ezReport.exe` 即可运行，无需安装。

### 首次启动

如果 Windows 弹出 SmartScreen 警告，点击"更多信息" → "仍要运行"即可。

---

## 界面概览

主界面包含 5 个功能标签页，按从左到右的顺序对应完整的操作流程：

| 标签页 | 功能 |
|--------|------|
| **项目信息** | 填写项目基本信息和选择 SAP2000 模型文件 |
| **SAP2000 数据** | 连接 SAP2000、导出数据、设置荷载工况 |
| **数据过滤** | 预览、筛选和校核提取的内力数据 |
| **Mathcad 设置** | 连接 Mathcad Prime、选择模板、映射变量 |
| **生成报告** | 完成变量赋值、触发计算、获取输出结果 |

底部状态栏显示当前程序状态和版本信息。

---

## 操作流程

### 模式一：在线模式（推荐，需安装 SAP2000）

#### 第一步：项目信息

1. 启动 ezReport
2. 在 **项目信息** 标签页填写以下内容：
   - 项目名称、项目编号
   - 审核人、批准人
   - 修订日期、版本号
3. 点击 **SAP2000 模型** 旁的"浏览..."按钮，选择 `.sdb` 模型文件

#### 第二步：导出 SAP2000 数据

1. 切换到 **SAP2000 数据** 标签页
2. 设置 CSV 导出目录（点击"浏览..."选择文件夹）
3. 点击 **自动导出并解析** 按钮
4. 程序将自动完成：
   - 启动 SAP2000 并打开模型
   - 选择所有荷载工况/组合
   - 导出 7 张数据表为 CSV 文件
   - 建立 SQLite 缓存索引
5. 进度对话框显示各步骤状态，大型模型请耐心等待

> **提示：** 导出完成后，SAP2000 将自动关闭。如需再次导出，重复上述步骤即可。

#### 第三步：数据过滤与校核

1. 切换到 **数据过滤** 标签页
2. 按需筛选数据：
   - **Group 筛选：** 选择关注的构件组
   - **单元类型：** Frame（杆件）/ Joint（节点）
   - **截面筛选：** 按截面类型过滤
   - **坐标过滤：** 按节点坐标范围筛选（交集逻辑）
   - **荷载工况：** 勾选需要的荷载工况
3. 点击 **提取数据** 按钮
4. 在表格中查看结果，确认数据正确

#### 第四步：Mathcad 报告生成

1. 切换到 **Mathcad 设置** 标签页
2. 点击"连接 Mathcad Prime"按钮
3. 点击"打开模板"选择 `.mcdx` 模板文件
4. 程序自动读取模板中的输入/输出变量
5. 将提取的内力数据映射到对应变量

#### 第五步：生成报告

1. 切换到 **生成报告** 标签页
2. 确认变量映射无误，可在表格中手动调整数值
3. 点击 **生成报告** 按钮
4. 程序自动：
   - 将所有输入变量写入 Mathcad 模板
   - 触发 Mathcad 计算
   - 读取输出结果并显示
5. 在 Mathcad 中手动保存 `.mcdx` 或导出为 PDF

---

### 模式二：离线模式（无需安装 SAP2000）

适用于已有 SAP2000 导出 CSV 文件的场景。

1. 在 SAP2000 中手动导出以下 7 张表为 CSV 文件（放到同一文件夹）：
   - **Groups 2 - Assignments**（组分配）
   - **Frame Section Assignments**（截面分配）
   - **Joint Reactions**（节点反力）
   - **Element Forces - Frames**（单元内力）
   - **Joint Loads - Force**（节点荷载）
   - **Connectivity - Frame**（节点连接）
   - **Joint Coordinates**（节点坐标）

2. 在 ezReport 的 **SAP2000 数据** 标签页：
   - 选择"离线模式（CSV 文件夹）"
   - 点击"浏览..."选择 CSV 文件夹
   - 点击"加载 CSV 数据"

3. 后续步骤与在线模式第三步起一致

> **首次加载** 会建立 SQLite 缓存（`ezReport_fast_cache.sqlite3`），后续打开同一文件夹将秒级加载。

---

## 数据导出内容说明

| CSV 文件 | 包含内容 |
|----------|---------|
| Group Assignments | 构件分组信息 |
| Frame Section Assignments | 杆件截面属性 |
| Joint Reactions | 支座反力（F1/F2/F3 + M1/M2/M3） |
| Element Forces - Frames | 杆件内力（P/V2/V3/T/M2/M3） |
| Joint Load Assignments | 节点荷载 |
| Connectivity | 杆件节点连接关系 |
| Joint Coordinates | 节点坐标 |

---

## 与 Mathcad 模板集成说明

ezReport 内置了一套变量映射系统。模板中的变量采用 PascalCase 命名（如 `Mmajor`、`ThboltvR`），程序内部使用 snake_case 命名（如 `major_moment`、`bolt_shear_capacity`）。

### 输入变量（18 个）

| 变量名 | 含义 | 单位 |
|--------|------|------|
| Project_Name | 项目名称 | - |
| Code | 项目编号 | - |
| Reviser | 审核人 | - |
| Approver | 批准人 | - |
| Rev_Date | 修订日期 | - |
| Ver | 版本号 | - |
| Mmajor | 主要弯矩 | kN·m |
| Mminor | 次要弯矩 | kN·m |
| Vmajor | 主要剪力 | kN |
| Vminor | 次要剪力 | kN |
| Tmax | 最大扭矩 | kN·m |
| FSNOWMAX | 最大雪荷载 | kN |
| FWINDDMAX | 最大风荷载（顺风） | kN |
| VWINDDMAX | 最大风剪力（顺风） | kN |
| MWINDDMAX | 最大风弯矩（顺风） | kN·m |
| FWINDUMAX | 最大风荷载（上拔） | kN |
| VWINDUMAX | 最大风剪力（上拔） | kN |
| FDEADMAX | 最大自重荷载 | kN |

### 输出变量（16 个）

| 变量名 | 含义 | 单位 |
|--------|------|------|
| ThboltvR | 螺栓抗剪承载力 | kN |
| ThbolttR | 螺栓抗拉承载力 | kN |
| ThboltCOMR1 | 螺栓组合承载力 1 | kN |
| ThboltCOMR2 | 螺栓组合承载力 2 | kN |
| FaboltvR | 螺栓抗剪容许值 | kN |
| FaboltTR | 螺栓抗拉容许值 | kN |
| FaboltCOMR1 | 螺栓组合容许值 1 | kN |
| FaboltCOMR2 | 螺栓组合容许值 2 | kN |
| BasemetalbR1 | 基材抗剪承载力 1 | kN |
| BasemetalbR2 | 基材抗剪承载力 2 | kN |
| Emin | 最小值 | - |
| UboltvR | 螺栓抗剪使用比 | - |
| UbolttR | 螺栓抗拉使用比 | - |
| UboltCOMR | 螺栓组合使用比 | - |
| UBasemetalbR | 基材抗剪使用比 | - |
| UBasemetalpR | 基材抗拉使用比 | - |

---

## 常见问题

### Q: 点击"自动导出并解析"后 SAP2000 没有启动？

- 确认 SAP2000 已正确安装（非绿色版）
- 尝试手动启动一次 SAP2000 后再运行 ezReport
- 如果 SAP2000 弹出了"是否保存"对话框，请手动关闭后重试

### Q: 导出过程卡住不动？

- 大型模型的 Joint Reactions 和 Element Forces 表导出可能耗时数分钟，属正常现象
- 程序设有 10 分钟超时保护，超时后会自动终止
- 检查 SAP2000 是否弹出了对话框（如许可证警告）

### Q: 离线模式加载 CSV 后数据为空？

- 确认 CSV 文件名与标准导出名称匹配（参考上方"数据导出内容"表）
- 检查 CSV 文件编码是否为 UTF-8
- 删除文件夹中的 `ezReport_fast_cache.sqlite3`，让程序重建缓存

### Q: Mathcad 连接失败？

- 确认 Mathcad Prime 已安装
- 尝试先手动启动 Mathcad Prime，再用 ezReport 连接

### Q: 报告生成后变量值不对？

- 确认 Mathcad 模板中的变量名与上表一致
- 检查单位是否匹配（特别是 kN 与 N 的区别）
- 点击"读取当前值"刷新显示

---

## 版本历史

| 版本 | 日期 | 更新内容 |
|------|------|---------|
| v1.0 | 2025 | 初始版本：SAP2000 内力提取与 Mathcad 报告生成 |
| v1.1 | 2026 | 修复打包版 SAP2000 导出失败问题；新增应用图标与作者标记 |

---

## 版权

Copyright &copy; 2025 Alex Xu. All rights reserved.
