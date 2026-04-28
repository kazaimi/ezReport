# COM 线程安全与 GUI 响应性：经验总结

本文档总结 ezReport 项目在 SAP2000/Mathcad COM 集成中遇到的复杂问题、根因分析及经过验证的解决方案，供后续类似项目参考。

---

## 1. 核心矛盾

SAP2000 和 Mathcad 是基于 **COM（Component Object Model）** 的 Windows 应用。COM 对象遵循 **STA（单线程单元）模型**——对象在哪个线程创建，其方法调用就必须发生在同一个线程。跨线程直接调用 COM 对象会导致访问冲突、RPC 错误或难以调试的挂起。

与此同时，GUI 框架（PySide6/Qt）要求**主线程保持空闲**以处理事件循环。任何在主线程中执行的阻塞调用都会冻结界面。

这是根本矛盾：**COM 要求线程亲和性，GUI 要求主线程永不阻塞**。

### 具体表现

| 场景 | 症状 | 根因 |
|------|------|------|
| 主线程调用 SAP2000 导出 | 界面完全冻结，点击无响应 | COM 调用阻塞事件循环 |
| QThread 中创建/访问 COM 对象 | 随机崩溃、RPC 错误 | 跨线程使用 STA 对象 |
| SAP2000 弹对话框（保存提示、许可证过期等） | 子进程永久挂起 | 模式对话框等待用户输入 |
| `ApplicationStart()` 后立即调用 API | 操作失败或超时 | COM 服务尚未完成初始化 |
| 用户快速重复点击按钮 | 竞态条件、双重操作 | UI 未在操作期间禁用 |

---

## 2. 三层防御方案

### 第 1 层：子进程隔离（最彻底，用于 SAP2000 导出）

**核心思想：COM 交互绝不发生在 GUI 进程内。**

```
GUI 进程 (Qt 事件循环)              子进程 (独立 Python 进程)
──────────────────────────         ──────────────────────────
FileExportWorker (QThread)
  │
  ├─ subprocess.Popen ──────────▶  CoInitialize (隐式)
  │                                  │
  │                                  ├─ 创建 SAP2000 COM 对象
  │                                  ├─ ApplicationStart()
  │                                  ├─ time.sleep(5) 等待初始化
  │                                  ├─ 打开模型文件
  │                                  ├─ 导出所有表格到 CSV
  │                                  ├─ ApplicationExit(False)
  │                                  └─ CoUninitialize (隐式)
  │
  │  ◀── JSON over stdout ──────  每步 print(json.dumps({...}))
  │
  ├─ 读取线程解析 JSON 行
  ├─ queue.Queue 传递给主循环
  └─ Signal 通知主线程更新 UI
```

**为什么进程隔离是最佳方案：**
- 进程边界天然隔离 COM 单元，无需手动 marshaling
- 子进程崩溃不会影响 GUI 进程
- 即使 SAP2000 完全锁死，只有子进程受影响
- 10 分钟超时后 `process.kill()` 即可恢复

**实现要点（`sap2000_export_worker.py`）：**

- JSON 行协议：每行一条完整的 JSON 消息，`sys.stdout.flush()` 确保即时发送
- 三种消息类型：`{"type": "progress", "msg": "..."}`、`{"type": "error", "msg": "..."}`、`{"type": "success", "files": [...]}`
- 父进程用专用 reader 线程读取 stdout，通过 `queue.Queue` 传递给 QThread 主循环
- 同时支持开发模式（`python sap2000_export_worker.py`）和 PyInstaller 冻结模式（`sys.executable --export-worker`）

**防御 `ApplicationExit` 弹出保存对话框：**

```python
# False = 不保存更改，静默退出。这是关键参数。
# 如果不传 False，SAP2000 可能弹出"是否保存"对话框，
# 导致子进程永久挂起（无用户交互）。
self.sap_app.ApplicationExit(False)
```

### 第 2 层：QThread Worker（用于非 COM 的耗时操作）

SQLite 查询、CSV 解析、坐标筛选等纯 Python 操作放在 QThread 中，通过 Qt 信号/槽与主线程通信：

```python
class ExtractionWorker(QThread):
    progress_changed = Signal(int, int, str)    # current, total, message
    finished_success = Signal(list, list, list)  # frame_forces, joint_reactions, joint_loads
    finished_error = Signal(str)                 # error message

    def run(self):
        try:
            # 纯 SQLite 查询，不含任何 COM 调用
            extractor = SAP2000GroupExtractor(self.sap_db)
            result = extractor.extract(...)
            self.finished_success.emit(*result)
        except Exception as e:
            self.finished_error.emit(str(e))
```

**为什么安全：**
- Qt 信号/槽机制自动处理线程安全
- worker 线程 emit 信号时，Qt 自动将槽的执行调度回接收者所在的线程（主线程）
- 不需要手动加锁或使用 `QMetaObject.invokeMethod`

**项目中使用的 Worker 类型：**

| Worker | 用途 | 线程中执行的操作 |
|--------|------|-----------------|
| `FileExportWorker` | SAP2000 数据导出 | `subprocess.Popen` + stdout 读取 |
| `ExtractionWorker` | 内力数据提取 | SQLite 查询 + 坐标筛选 |
| `DBLoaderWorker` | CSV 解析入库 | 文件 I/O + SQLite INSERT |
| `AutoExportWorker` | 自动导出 | SAP2000 COM（存风险，见第 5 节） |

### 第 3 层：内联线程 + 超时（保底手段）

当 COM 调用必须在当前线程执行时，用 `threading.Thread` 包装 + `join(timeout)` 防止永久挂起：

```python
result = {'success': False, 'error': None, 'done': False}

def _do_export():
    try:
        tables = self.sap_model.DatabaseTables
        ret = tables.GetTableForDisplayCSVFile(table_key, [], 'ALL', 0, filepath)
        if ret == 0:
            result['success'] = True
    except Exception as e:
        result['error'] = str(e)
    finally:
        result['done'] = True

thread = threading.Thread(target=_do_export, daemon=True)
thread.start()
thread.join(timeout=300)

if not result['done']:
    logger.error(f"导出 {table_key} 超时 (300秒)")
    return False
```

**注意事项：**
- 这本质上仍是 COM 线程违规（从非创建线程访问 COM 对象）
- 部分 comtypes 实现可能容忍此场景，但不保证
- 仅作为**保底手段**使用——超时防止了永久挂起，但不解决根本的线程安全
- 新项目应优先使用第 1 层（子进程隔离）

---

## 3. 信号丢失的防御机制

QThread 的 `finished` 信号在极端情况下可能不触发。本项目使用双重保险：

```
正常路径：finished_success / finished_error 信号
            │
            └─ 正常情况：槽函数被调用，处理结果
            │
备用路径：worker.finished → _on_worker_finished
            │
            └─ QTimer.singleShot(100, _check_worker_result)
            │
            └─ 轮询检查 worker.isFinished() && worker 结果状态
            │
            └─ 如果正常路径未触发，手动调用处理函数
```

---

## 4. 操作期间的 UI 状态管理

所有耗时操作遵循统一的状态管理协议：

```
操作前:
  - 禁用相关按钮（防止重复点击）
  - 更新状态标签（"正在处理..."）
  - 可选：显示进度条或 spinner

操作中:
  - Worker 通过信号报告进度
  - 主线程仅更新 UI，不执行业务逻辑

操作后（无论成功或失败）:
  - 恢复按钮状态
  - 更新状态标签
  - 显示结果或错误信息
```

这是最简单也最有效的防竞态手段——不需要复杂的锁或状态机。

---

## 5. 遗留风险与注意事项

### 5.1 AutoExportWorker 中的 COM 线程违规

`AutoExportWorker` 在 QThread 内创建 `SAP2000AutomatedExporter()` 并调用 COM。comtypes 的隐式 COM 初始化可能在某些场景下容忍此行为，但严格来说这是对 STA 模型的违反。如果 SAP2000 COM 对象在主线程 STA 中创建而在 QThread 中使用，可能导致可用性问题。

### 5.2 Mathcad COM 运行在主线程

Mathcad 操作（`calculate()`、`save_as_pdf()`、`open_worksheet()`）直接在主线程执行。当前可接受的原因：
- 操作通常较快（<1 秒）
- 用户交互频率低

但如果 Mathcad 因复杂计算、大型模型或内部错误而卡住，GUI 将完全锁死且无超时恢复。建议在后续迭代中也为 Mathcad 操作引入子进程隔离或至少超时保护。

### 5.3 没有显式的 CoInitialize/CoUninitialize

项目依赖 comtypes 的隐式 COM 初始化，而非显式调用 `pythoncom.CoInitialize()` / `CoUninitialize()`。虽然实践中可行，但显式管理 COM 生命周期更健壮，尤其在子进程入口处。

### 5.4 SQLite concurrent access

使用了 `check_same_thread=False` 允许多线程共享同一连接。这对只读操作安全，但如果有并发写入，存在损坏风险。当前设计将写入隔离到 `DBLoaderWorker`，应保持此约束。

---

## 6. 设计决策清单（供新项目参考）

### 必须做的

1. **COM 交互一律走子进程**——不要试图在 GUI 进程中用线程隔离 COM 调用
2. **子进程 IPC 用 JSON over stdout**——简单、可调试、跨语言
3. **非 COM 耗时操作用 QThread + Signal/Slot**——Qt 已处理好线程安全
4. **每层都要有超时**——COM 调用可能永久挂起（弹对话框、等许可证、内部死锁）
5. **操作期间禁用 UI**——比任何锁都好用的防竞态方案
6. **退出 COM 应用时避免保存对话框**——`ApplicationExit(False)` 或等效参数

### 应该做的

7. **双重信号保障**——正常信号 + 定时器轮询兜底
8. **子进程支持两种运行模式**——开发模式（直接跑脚本）和冻结模式（`sys.executable + 参数`）
9. **清除陈旧缓存**——每次重新加载前删除旧的缓存文件
10. **显式管理 COM 生命周期**——在子进程入口调用 `CoInitialize`/`CoUninitialize`

### 避免做的

11. **不要在主线程 sleep**——SAP2000 的 `ApplicationStart()` 后需要等 5 秒，但这只能在子进程里做
12. **不要在 QThread 里创建 COM 对象**——即使 comtypes 可能容忍，也不该依赖未定义行为
13. **不要让 COM 退出时弹对话框**——永远传 `False` 给任何"保存？"参数

---

## 7. 架构示意图

```
┌─────────────────────────────────────────────────────────┐
│                    GUI 进程 (main.py)                      │
│                                                         │
│  ┌───────────────────────────────────────────────────┐  │
│  │              主线程 (Qt Event Loop)                 │  │
│  │                                                   │  │
│  │  UI 组件 ←→ 信号/槽 ←→ QThread Workers            │  │
│  │  (按钮、表格、状态栏)     (纯 Python/SQLite)        │  │
│  │                                                   │  │
│  │  Mathcad COM (主线程直接调用, 操作快)               │  │
│  └───────────────────────────────────────────────────┘  │
│                         │                               │
│                         │ subprocess.Popen              │
│                         ▼                               │
│  ┌───────────────────────────────────────────────────┐  │
│  │  FileExportWorker (QThread)                       │  │
│  │  - 管理子进程生命周期                               │  │
│  │  - 读取 stdout JSON                                │  │
│  │  - 10 分钟超时 + kill                              │  │
│  └───────────────────────────────────────────────────┘  │
│                         │                               │
│                         │ JSON over stdout              │
│                         ▼                               │
│              ┌─────────────────────┐                    │
│              │     子进程           │                    │
│              │  sap2000_export_    │                    │
│              │  worker.py          │                    │
│              │                     │                    │
│              │  SAP2000 COM ───────┼── SAP2000.exe     │
│              │  (独立 STA)         │                    │
│              └─────────────────────┘                    │
└─────────────────────────────────────────────────────────┘
```

---

## 8. 关键代码文件索引

| 文件 | 内容 |
|------|------|
| `ezReport/core/sap2000_interface.py` | SAP2000 COM API 封装，含超时保护 |
| `ezReport/core/sap2000_export_worker.py` | 子进程入口，独立的 COM 操作 |
| `ezReport/core/sap2000_exporter.py` | 自动导出逻辑，创建 COM 连接 |
| `ezReport/core/sap2000_csv_parser.py` | CSV → SQLite 解析，纯 I/O |
| `ezReport/core/mathcad_interface.py` | Mathcad COM API（主线程） |
| `ezReport/ui/main_window.py` | GUI 主窗口，所有 Worker 定义和使用 |
| `main.py` | 入口点，支持 `--export-worker` 参数 |
