# ezReport 技术架构文档

> 版本: v1.1.0 | 作者: Alex Xu | 语言: Python 3.14

---

## 1. 项目概述

ezReport 是一款桌面应用程序，用于从 SAP2000 结构分析软件中提取内力数据，并将计算结果回填到 Mathcad Prime 计算书模板中生成最终报告。

### 1.1 核心能力

- 通过 COM API 与 SAP2000 实时交互，自动导出模型数据到 CSV
- 离线模式：解析 SAP2000 手动导出的 CSV 文件到 SQLite 高速缓存
- 按 Group（组）、Section（截面）、Load Case（荷载工况）多维度提取内力
- 坐标筛选：支持按坐标范围/节点编号/多点邻近查找定位目标节点
- 调用 Mathcad Prime COM API 批量设值、触发计算、读取结果
- 变量映射系统：连接 SAP2000 输出与 Mathcad 模板输入

### 1.2 运行环境要求

| 组件 | 用途 | 是否必须 |
|------|------|----------|
| Windows 10/11 x64 | 操作系统 | 必须 |
| SAP2000 v20+ | 结构分析软件（COM 服务器） | 在线模式必须 |
| Mathcad Prime 7+ | 计算书软件（COM 服务器） | 报告生成必须 |
| ezReport.exe | 本程序（PyInstaller 单文件） | 必须 |

---

## 2. 技术栈

### 2.1 技术栈总览

```
┌──────────────────────────────────────────────────────────────┐
│                      技术栈架构                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                 应用层 (ezReport)                     │   │
│  │  Python 3.14  ·  PySide6  ·  dataclasses             │   │
│  └──────────┬───────────────┬───────────────────────────┘   │
│             │               │                               │
│  ┌──────────▼───────┐ ┌─────▼──────────────────────────┐   │
│  │    SAP2000 通道   │ │       Mathcad 通道              │   │
│  │                   │ │                                │   │
│  │  comtypes (COM)   │ │  win32com.client (COM)         │   │
│  │  subprocess       │ │  MathcadPy (备选回退)           │   │
│  │  sqlite3          │ │                                │   │
│  └──────────┬───────┘ └─────┬──────────────────────────┘   │
│             │               │                               │
│  ┌──────────▼───────────────▼──────────────────────────┐   │
│  │                Windows 平台层                        │   │
│  │  SAP2000.exe        MathcadPrime.exe                 │   │
│  │  COM/STA 运行时      COM/STA 运行时                   │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                 打包分发层                             │   │
│  │  PyInstaller (onefile)  ·  UPX 压缩                   │   │
│  └──────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────┘
```

### 2.2 各技术选型说明

#### Python 3.14

选择 Python 作为开发语言的原因：
- `comtypes` 和 `pywin32` 提供了成熟的 Windows COM 互操作能力
- `PySide6` 提供完整的 Qt 6 绑定，UI 开发效率高
- `sqlite3` 标准库原生支持，无需额外安装数据库引擎
- `subprocess` 标准库可用于进程隔离解决 COM 线程冲突

#### PySide6 (Qt 6)

选择 Qt 框架的原因：
- 成熟的信号/槽机制，天然支持跨线程安全通信
- QThread 封装了线程管理，配合 Signal 实现 UI 安全更新
- QFileDialog、QMessageBox 等组件符合 Windows 用户习惯
- Fusion 风格在所有 Windows 版本上外观一致

#### comtypes

SAP2000 的官方 API 基于 COM，`comtypes` 提供了轻量级的 COM 类型库支持：
- `CreateObject("CSI.SAP2000.API.SapObject")` 创建 SAP2000 实例
- 自动生成 COM 接口的 Python 绑定
- 相比 `win32com`，`comtypes` 对 SAP2000 的 API 兼容性更好

#### win32com

Mathcad Prime 的 COM API 通过 `win32com.client.Dispatch("MathcadPrime.Application")` 调用：
- MathcadPy 库内置依赖 `win32com`
- 支持后期绑定（late binding），无需类型库
- `Dispatch` 和 `GetActiveObject` 提供灵活的连接方式

#### SQLite

离线模式的核心存储引擎：
- 零配置，与应用程序一同分发
- SQL 查询支持 GROUP BY、JOIN、聚合函数等复杂操作
- `check_same_thread=False` 允许多线程读取
- 文件级缓存（`ezReport_fast_cache.sqlite3`）支持跨会话复用

#### PyInstaller

将 Python 应用打包为独立 Windows 可执行文件：
- Onefile 模式：所有依赖（含 PySide6 Qt DLL、comtypes、Python 运行时）打入单个 exe
- 启动时自解压到临时目录，用户无感知
- 支持 `--export-worker` 子进程模式：exe 可 spawn 自身执行 SAP2000 导出

---

## 3. 分层架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                    UI 层 (ezReport/ui/)                              │
│  MainWindow · GroupSelector · LoadCaseSelector · ForcesDataViewer   │
│  CoordinateFilterWidget · TargetNodeSelector                        │
│                                                                     │
│  内置 QThread Workers:                                              │
│    FileExportWorker  ·  ExtractionWorker  ·  DBLoaderWorker         │
├─────────────────────────────────────────────────────────────────────┤
│                   Core 层 (ezReport/core/)                           │
│  SAP2000Interface          — COM API 实时连接                        │
│  SAP2000CSVParser          — CSV → SQLite 解析缓存                   │
│  SAP2000GroupExtractor     — 按 Group/截面/工况提取内力               │
│  SAP2000TargetExtractor    — 目标节点力提取                          │
│  SAP2000AutomatedExporter  — 自动导出流水线                          │
│  MathcadInterface          — Mathcad COM 封装                        │
│  sap2000_export_worker.py  — 独立子进程脚本（COM 隔离）               │
│  logging_config.py         — 统一日志                                │
├─────────────────────────────────────────────────────────────────────┤
│                  Models 层 (ezReport/models/)                        │
│  data_types.py              — FrameForce, NodeForce, JointLoad       │
│  project_info.py            — 项目信息、节点/工况选择、报告设置        │
│  mathcad_variables.py       — 模板变量定义 + 映射字典 (35 个变量)     │
│  mathcad_variable_manager.py — 变量管理器单例                         │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.1 UI 层

UI 层仅持有 Model 层的状态引用和 Core 层的接口对象，不包含业务逻辑。

**MainWindow** 包含 5 个功能 Tab：
| Tab | 功能 | 关联的 Core 对象 |
|-----|------|------------------|
| 项目信息 | 填写项目元数据、选择模型/模板路径 | `project_info` |
| SAP2000 数据 | 选择 Group/截面/工况，触发提取 | `SAP2000GroupExtractor` |
| 数据过滤 | 检视提取结果，查看统计信息 | 无（纯展示） |
| Mathcad 设置 | 连接模板、映射变量、设值/读取 | `MathcadInterface` |
| 生成报告 | 触发计算、导出 PDF | `MathcadInterface` |

### 3.2 Core 层

Core 层不依赖 PySide6，可独立测试。所有外部系统交互（COM、文件 I/O、SQL）在此层完成。

### 3.3 Models 层

Models 层使用 Python `dataclass`，无任何外部依赖，仅定义数据结构和简单转换逻辑。

---

## 4. 信息流动

### 4.1 在线模式：SAP2000 导出 → 数据提取 → Mathcad 报告

```
                          ┌──────────────┐
                          │   用户操作     │
                          │ 选择 .sdb 文件 │
                          └──────┬───────┘
                                 │
                                 ▼
              ┌──────────────────────────────────────┐
              │         FileExportWorker (QThread)    │
              │                                      │
              │  ① subprocess.Popen 启动子进程        │
              │     ┌─────────────────────────────┐  │
              │     │  sap2000_export_worker.py   │  │
              │     │  (独立进程，独立 COM STA)     │  │
              │     │                             │  │
              │     │  ② 启动 SAP2000 COM          │  │
              │     │  ③ 打开 .sdb 模型            │  │
              │     │  ④ 选择所有荷载工况           │  │
              │     │  ⑤ 逐表导出 CSV              │  │
              │     │  ⑥ ApplicationExit(False)   │  │
              │     │                             │  │
              │     │  ← JSON over stdout →       │  │
              │     └─────────────────────────────┘  │
              │                                      │
              │  ⑦ 解析 JSON 消息，Signal 更新 UI     │
              └──────────────────────────────────────┘
                                 │
                                 ▼ (CSV 文件落盘到 model_dir/extraction results/)
              ┌──────────────────────────────────────┐
              │         DBLoaderWorker (QThread)      │
              │                                      │
              │  ⑧ CSV → SQLite (ezReport_fast_cache │
              │     .sqlite3)                         │
              │  ⑨ 建立索引 (Group/Section/LoadCase)  │
              └──────────────────────────────────────┘
                                 │
                                 ▼
              ┌──────────────────────────────────────┐
              │       ExtractionWorker (QThread)      │
              │                                      │
              │  ⑩ 按选中 Group/Section/LoadCase     │
              │     查询 SQLite                       │
              │  ⑪ 可选：坐标筛选                      │
              │  ⑫ 产出 FrameForce[] + NodeForce[]   │
              │     + JointLoad[]                    │
              └──────────────────────────────────────┘
                                 │
                                 ▼ (Signal 传递数据到 UI 线程)
              ┌──────────────────────────────────────┐
              │    ForcesDataViewer (数据检视)         │
              │                                      │
              │  ⑬ 表格展示 + 统计面板                │
              │  ⑭ 用户确认数据                        │
              └──────────────────────────────────────┘
                                 │
                                 ▼
              ┌──────────────────────────────────────┐
              │      MathcadInterface (主线程)         │
              │                                      │
              │  ⑮ 连接 Mathcad Prime COM            │
              │  ⑯ 打开 .mcdx 模板                    │
              │  ⑰ 读取模板的输入/输出变量别名          │
              │  ⑱ VariableManager 映射内力 → 输入变量 │
              │  ⑲ SetRealInput() 批量设值             │
              │  ⑳ Calculate() 触发计算               │
              │  ㉑ GetRealOutput() 读取结果            │
              │  ㉒ SaveAsPdf() 导出报告              │
              └──────────────────────────────────────┘
```

### 4.2 离线模式：手动导出 CSV → SQLite → 提取

离线模式跳过了 SAP2000 COM 交互，用户需手动在 SAP2000 中导出 CSV 文件：

```
用户手动操作:
  SAP2000 → Display Tables → 选择表格 → Export to CSV
                │
                ▼ (CSV 文件放入同一文件夹)
  ┌──────────────────────────┐
  │  SAP2000CSVParser        │
  │                          │
  │  扫描 CSV 文件             │
  │  模糊匹配文件名（支持多语言） │
  │  流式灌入 SQLite           │
  │  建立索引                  │
  │  持久化缓存                 │
  └──────────┬───────────────┘
             │
             ▼ (后续与在线模式相同)
  SAP2000GroupExtractor → UI 展示 → Mathcad 报告
```

### 4.3 子进程 IPC 协议

GUI 进程与 SAP2000 导出子进程之间通过 stdout JSON 行协议通信：

```
消息格式 (每行一条完整的 JSON):

{"type": "progress", "msg": "【步骤 1/7】连接 SAP2000..."}
{"type": "progress", "msg": "  -> SAP2000 已启动"}
{"type": "error", "msg": "无法启动 SAP2000，请检查是否正确安装。"}
{"type": "success", "files": ["Group Assignments.csv", "Element Forces - Frames.csv", ...]}
```

父进程读取方式：
1. 专用 daemon 线程逐行读取 `process.stdout`
2. 每行放入 `queue.Queue`
3. QThread 主循环以 1 秒超时轮询 Queue
4. 同时检查 `process.poll()` 判断子进程是否已退出
5. 10 分钟总超时 + `process.kill()` 防止永久挂起

---

## 5. COM 线程安全方案

### 5.1 问题根因

COM 的单线程单元（STA）模型要求：对象在哪个线程创建，就只能在那个线程调用。而 PySide6 的 GUI 事件循环必须运行在主线程，且不能阻塞。

如果 SAP2000 COM 调用（可能耗时数分钟且可能永久挂起）直接在主线程执行，整个 GUI 就会冻结。

### 5.2 三层防御

#### 第 1 层：子进程隔离（主要方案）

```
GUI 进程                              SAP2000 子进程
(Qt 事件循环)                         (独立进程，独立 STA)
───────                              ──────────
FileExportWorker (QThread)
  │
  ├─ subprocess.Popen ──────────►  SAP2000Interface
  │    │                            ├─ connect()
  │    │  ◄── JSON/line ──          ├─ open_file()
  │    │                            ├─ export_table() × 7
  │    ▼                            └─ disconnect()
  │  Signal → MainWindow UI
  │
  └─ 10min timeout → kill()
```

子进程完全隔离 COM 单元，即使 SAP2000 锁死，只影响子进程。

#### 第 2 层：QThread Worker（无 COM 的耗时操作）

```python
class ExtractionWorker(QThread):
    finished_success = Signal(list, list, list)

    def run(self):
        # 纯 SQLite 查询，无 COM
        extractor = SAP2000GroupExtractor(self.sap_db)
        result = extractor.extract_multiple_groups(...)
        self.finished_success.emit(*result)
```

Qt 信号/槽自动处理线程安全：worker 线程 emit 信号，Qt 自动将槽调度到主线程。

#### 第 3 层：内联线程 + 超时（保底）

```python
done = False
def _do():
    # COM 调用可能永久挂起
    tables.GetTableForDisplayCSVFile(...)
    done = True

thread = threading.Thread(target=_do, daemon=True)
thread.start()
thread.join(timeout=300)  # 最多等 5 分钟
```

仅作为保底手段，防止 COM 调用永久阻塞，不解决根本的线程安全问题。

### 5.3 Mathcad COM 为什么在主线程

Mathcad 操作（设值、计算、读值、保存 PDF）通常耗时 < 1 秒，且用户交互频率低（每次报告生成调用 1 次）。当前评估风险可接受。

---

## 6. 数据模型

### 6.1 核心数据类型

```python
@dataclass
class FrameForce:
    """杆件内力"""
    frame: str          # 杆件标签，如 "1"
    station: float      # 截面位置 (0.0 ~ 1.0)
    output_case: str    # 荷载工况名称，如 "DEAD"
    step_type: str      # 步类型: "Step", "Max", "Min"
    p: float            # 轴力
    v2: float           # 剪力 V2 (1-2 面内)
    v3: float           # 剪力 V3 (1-3 面内)
    t: float            # 扭矩
    m2: float           # 弯矩 M2 (绕 2 轴)
    m3: float           # 弯矩 M3 (绕 3 轴)
    element_id: int     # 内部 ID
    section_name: str   # 截面名称
    group_name: str     # 所属 Group

@dataclass
class NodeForce:
    """节点反力/荷载"""
    joint: str          # 节点标签
    output_case: str    # 荷载工况
    step_type: str      # 步类型
    f1, f2, f3: float   # 力 (X, Y, Z 方向)
    m1, m2, m3: float   # 弯矩 (绕 X, Y, Z 轴)

@dataclass
class JointLoad:
    """节点荷载分配"""
    joint: str
    load_case: str
    f1, f2, f3, m1, m2, m3: float
```

### 6.2 Mathcad 变量映射

变量映射系统连接两个命名空间：

```
内部命名 (snake_case)          Mathcad 模板别名 (PascalCase)
─────────────────────          ──────────────────────────
major_moment          ←──────→  Mmajor
minor_moment          ←──────→  Mminor
max_shear_v2          ←──────→  Vmajor
max_shear_v3          ←──────→  Vminor
max_torsion           ←──────→  Tmax
group_count           ←──────→  N_Groups
node_force_max_fx     ←──────→  Fx_max
...
```

映射字典定义在 `ezReport/models/mathcad_variables.py` 的 `INTERNAL_VARIABLE_MAPPING` 中，共 30+ 条映射。`MathcadVariableManager` 单例提供双向查询：

```python
from ezReport.models.mathcad_variable_manager import variable_manager

# 正向映射: 内部名 → Mathcad 别名
alias = variable_manager.map_internal_to_mathcad("major_moment")  # → "Mmajor"

# 反向映射: Mathcad 别名 → 内部名
internal = variable_manager.map_mathcad_to_internal("Mmajor")      # → "major_moment"
```

数据来源分为 4 类：
1. **项目信息字段** — `Project_Name`, `Code`, `Ver`, `Reviser`, `Date` 等
2. **Frame 内力统计** — 从 `FrameForce[]` 中统计 max/min/abs_max
3. **Joint 荷载统计** — 从 `JointLoad[]` 中统计
4. **Joint 反力统计** — 从 `NodeForce[]` 中统计

---

## 7. SQLite 缓存设计

### 7.1 表结构

| 表名 | 来源 CSV | 主要字段 | 用途 |
|------|----------|---------|------|
| `GroupAssignments` | Group Assignments | ObjectLabel, GroupName | 对象与分组的归属关系 |
| `FrameSections` | Frame Section Assignments | FrameLabel, SectionName | 杆件截面分配 |
| `FrameForces` | Element Forces - Frames | Frame, Station, OutputCase, StepType, P, V2, V3, T, M2, M3 | 杆件内力明细 |
| `JointReactions` | Joint Reactions | Joint, OutputCase, StepType, F1~F3, M1~M3 | 节点反力 |
| `JointCoordinates` | Joint Coordinates | Joint, X, Y, Z | 节点空间坐标 |
| `Connectivity` | Connectivity - Frame | Frame, Joint1, Joint2 | 杆件端点关联 |
| `JointLoadAssignments` | Joint Load Assignments | Joint, LoadCase, F1~F3, M1~M3 | 节点荷载分配 |

### 7.2 生命周期

```
首次加载:
  CSV 目录 → SAP2000CSVParser.connect()
    ├── 扫描 CSV 文件（模糊匹配表名）
    ├── CREATE TABLE + INSERT (流式, csv.reader)
    ├── CREATE INDEX (Group, Section, LoadCase)
    └── 写入 ezReport_fast_cache.sqlite3

后续加载:
  检查 ezReport_fast_cache.sqlite3 是否存在且完整
    ├── 是 → 直接打开，跳过解析 (秒级)
    └── 否 → 重新解析 (分钟级)

重新导出:
  删除旧 ezReport_fast_cache.sqlite3 → 重新解析
```

### 7.3 模糊文件匹配

SAP2000 不同版本/语言导出的 CSV 文件名可能有差异：

```python
# 例如所有这些都可能存在：
# "Element Forces - Frames.csv"
# "Frame Forces.csv"
# "Element Forces - Frame.csv"

frame_force_csv = self._find_best_match(csv_files, ["Element", "Force", "Frame"])
```

---

## 8. 打包与分发

### 8.1 PyInstaller 配置

使用 **onefile 模式**，`ezReport.spec` 关键配置：

```python
exe = EXE(
    pyz,               # Python 字节码压缩包
    a.scripts,         # 入口脚本
    a.binaries,        # 所有 .dll/.pyd (含 PySide6 Qt DLLs)
    a.datas,           # 所有数据文件 (图标等)
    exclude_binaries=False,  # 不排除二进制，嵌入 exe
    console=False,           # Windows GUI 模式（无控制台）
    target_arch='x86_64',    # 64 位
    icon='ezReport/assets/ezReport.ico',
)
```

### 8.2 分发给他人

**只需发送一个文件：** `dist/ezReport.exe`（~246 MB）

对方电脑需要：
1. **Windows 10/11 x64**
2. **SAP2000 已安装**（如需在线导出）
3. **Mathcad Prime 已安装**（如需生成报告）
4. 将 `ezReport.exe` 保存到本地目录（不要从企业微信/邮件临时目录直接运行）
5. **模型文件 (.sdb/.sbk) 同样需要保存到本地目录**

### 8.3 子进程自调用

Onefile 模式下，`--export-worker` 参数使 exe 能 self-spawn：

```
ezReport.exe                          → 启动 GUI
ezReport.exe --export-worker a.sdb ./out  → 作为导出子进程运行
```

这保证了 SAP2000 COM 隔离在打包模式下同样有效。

---

## 9. 日志系统

统一日志模块 `ezReport/core/logging_config.py`：

```python
def get_logger(name: str) -> logging.Logger:
    # 模块级单例缓存
    logger = logging.getLogger(name)
    logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))
    # 格式: 2026-04-28 14:30:00,123 [INFO] ezReport.ui.main_window: 消息
```

日志输出到 stderr，在打包模式下可通过重定向捕获。

---

## 10. 关键设计决策

| 决策 | 原因 | 影响 |
|------|------|------|
| SAP2000 导出走子进程 | COM STA 模型与 Qt 主线程互斥 | 增加 IPC 复杂度，但彻底消除 COM 死锁风险 |
| SQLite 离线缓存 | 支持无 SAP2000 环境查看数据 | 增加缓存管理逻辑，但大幅提升二次加载速度 |
| 变量双向映射 | UI 内部用 snake_case，模板用用户定义的别名 | 增加映射层，但解耦了 UI 和模板的命名约定 |
| Onefile 打包 | 简化分发，防止 DLL 缺失 | 首次启动需解压，但在 SSD 上 < 3 秒 |
| Mathcad 在主线程调用 | 操作快（< 1s），引入子进程得不偿失 | 如果 Mathcad 计算耗时增长需重新评估 |

---

## 11. 文件索引

| 文件 | 职责 |
|------|------|
| `main.py` | 应用入口，支持 GUI 和 `--export-worker` 模式 |
| `ezReport/__init__.py` | 包版本 v1.1.0 |
| `ezReport/models/data_types.py` | FrameForce, NodeForce, JointLoad |
| `ezReport/models/project_info.py` | ProjectInfo, NodeSelection, LoadCaseSelection, ReportSettings |
| `ezReport/models/mathcad_variables.py` | MATHCAD_TEMPLATE_VARIABLES, INTERNAL_VARIABLE_MAPPING |
| `ezReport/models/mathcad_variable_manager.py` | MathcadVariableManager 单例 |
| `ezReport/core/sap2000_interface.py` | SAP2000 COM API 封装 (实时连接) |
| `ezReport/core/sap2000_csv_parser.py` | CSV → SQLite 离线引擎 |
| `ezReport/core/sap2000_group_extractor.py` | 按 Group/Section/LoadCase 提取 |
| `ezReport/core/sap2000_exporter.py` | 自动导出流水线 |
| `ezReport/core/sap2000_export_worker.py` | 子进程导出脚本 (COM 隔离) |
| `ezReport/core/mathcad_interface.py` | Mathcad Prime COM 封装 |
| `ezReport/core/logging_config.py` | 统一日志 |
| `ezReport/ui/main_window.py` | 主窗口 + 4 个 QThread Worker |
| `ezReport/ui/group_selector.py` | Group/Section/Type 选择器 |
| `ezReport/ui/load_case_selector.py` | 荷载工况选择器 |
| `ezReport/ui/data_viewer_tab.py` | 数据检视器 |
| `ezReport/ui/target_selector.py` | 目标节点选择器 |
| `ezReport.spec` | PyInstaller 打包配置 |
| `requirements.txt` | Python 依赖清单 |
