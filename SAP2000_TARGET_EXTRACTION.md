# SAP2000 目标值提取功能说明

## 📋 功能概述

从 SAP2000 模型中提取用户指定的目标节点力数据，用于后续的 Mathcad 计算和报告生成。

## 🎯 核心功能

### 1. 目标节点选择器 (TargetNodeSelector)

**文件位置**: `ezReport/ui/target_selector.py`

**功能特点**:
- ✅ 荷载工况选择（支持单选或全部）
- ✅ 节点列表显示（表格形式）
- ✅ 节点选择（复选框）
- ✅ 节点搜索功能
- ✅ 全选/清除选择按钮
- ✅ 已选择节点数量统计

**使用方法**:
```python
from ezReport.ui.target_selector import TargetNodeSelector

selector = TargetNodeSelector()
selector.set_load_cases(["D", "L", "WIND_X"])
selector.set_nodes(["J1", "J2", "J3"])
selected_nodes = selector.get_selected_nodes()
selected_load_cases = selector.get_selected_load_cases()
```

### 2. 目标值提取器 (SAP2000TargetExtractor)

**文件位置**: `ezReport/core/sap2000_target_extractor.py`

**功能特点**:
- ✅ 获取所有荷载工况
- ✅ 获取所有节点
- ✅ 获取节点力数据
- ✅ 按条件过滤节点力
- ✅ 节点力汇总统计
- ✅ 获取每个节点的最大力
- ✅ 按荷载工况或节点查询

**使用方法**:
```python
from ezReport.core.sap2000_interface import SAP2000Interface
from ezReport.core.sap2000_target_extractor import SAP2000TargetExtractor

sap = SAP2000Interface()
sap.connect()
sap.open_file("model.sdb")

extractor = SAP2000TargetExtractor(sap)

# 获取所有节点力
all_forces = extractor.get_node_forces()

# 获取选中的节点力
selected_nodes = ["J1", "J2"]
selected_load_cases = ["D", "L"]
target_forces = extractor.get_selected_node_forces(selected_nodes, selected_load_cases)

# 获取汇总信息
summary = extractor.get_node_force_summary(target_forces)

# 获取每个节点的最大力
max_forces = extractor.get_max_node_forces(target_forces)
```

### 3. 数据结构

#### NodeForce (已废弃)
```python
@dataclass
class NodeForce:
    node_label: str
    node_id: int
    fx: float
    fy: float
    fz: float
    mx: float
    my: float
    mz: float
    load_case: str
```

#### TargetNodeForce (推荐)
```python
@dataclass
class TargetNodeForce:
    node_label: str
    node_id: int
    fx: float
    fy: float
    fz: float
    mx: float
    my: float
    mz: float
    load_case: str
    combination: str = ""  # 组合工况
    description: str = ""  # 描述
```

## 📊 完整使用流程

### 步骤 1: 连接 SAP2000
```python
sap = SAP2000Interface()
sap.connect(visible=True)
sap.open_file("model.sdb")
```

### 步骤 2: 创建目标提取器
```python
extractor = SAP2000TargetExtractor(sap)
```

### 步骤 3: 获取荷载工况和节点列表
```python
load_cases = extractor.get_all_load_cases()
joints = extractor.get_all_joints()
```

### 步骤 4: 用户选择目标节点和荷载工况
```python
# 在 UI 中使用 TargetNodeSelector
selector = TargetNodeSelector()
selector.set_load_cases(load_cases)
selector.set_nodes(joints)

# 用户选择后获取结果
selected_nodes = selector.get_selected_nodes()
selected_load_cases = selector.get_selected_load_cases()
```

### 步骤 5: 提取目标节点力
```python
target_forces = extractor.get_selected_node_forces(selected_nodes, selected_load_cases)
```

### 步骤 6: 处理结果
```python
# 汇总统计
summary = extractor.get_node_force_summary(target_forces)

# 获取每个节点的最大力
max_forces = extractor.get_max_node_forces(target_forces)

# 按荷载工况筛选
wind_forces = extractor.get_node_force_by_load_case(target_forces, "WIND_X")

# 按节点筛选
node_j1_forces = extractor.get_node_force_by_node(target_forces, "J1")
```

### 步骤 7: 断开连接
```python
sap.disconnect()
```

## 🔧 UI 集成

### 在主窗口中使用

```python
from ezReport.ui.target_selector import TargetNodeSelector

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.target_selector = TargetNodeSelector()
        # 将 target_selector 添加到布局中
    
    def _connect_sap2000(self):
        if self.sap.connect():
            extractor = SAP2000TargetExtractor(self.sap)
            load_cases = extractor.get_all_load_cases()
            joints = extractor.get_all_joints()
            
            self.target_selector.set_load_cases(load_cases)
            self.target_selector.set_nodes(joints)
    
    def _get_target_forces(self):
        selected_nodes = self.target_selector.get_selected_nodes()
        selected_load_cases = self.target_selector.get_selected_load_cases()
        
        extractor = SAP2000TargetExtractor(self.sap)
        target_forces = extractor.get_selected_node_forces(selected_nodes, selected_load_cases)
        
        # 处理 target_forces
```

## 📈 数据示例

### 节点力数据格式
```python
TargetNodeForce(
    node_label="J1",
    node_id=1,
    fx=10.5,      # X 方向力 (kN)
    fy=20.3,      # Y 方向力 (kN)
    fz=100.8,     # Z 方向力 (kN)
    mx=5.2,       # X 方向弯矩 (kN·m)
    my=3.1,       # Y 方向弯矩 (kN·m)
    mz=15.6,      # Z 方向弯矩 (kN·m)
    load_case="D",  # 荷载工况
    combination="",   # 组合工况（可选）
    description=""    # 描述（可选）
)
```

### 汇总统计格式
```python
{
    'total_count': 150,  # 总数据量
    'nodes': {'J1', 'J2', 'J3'},  # 节点集合
    'load_cases': {'D', 'L', 'WIND_X'},  # 荷载工况集合
    'fx_range': {'min': -50.0, 'max': 100.0},  # Fx 范围
    'fy_range': {'min': -30.0, 'max': 80.0},   # Fy 范围
    'fz_range': {'min': 0.0, 'max': 200.0},    # Fz 范围
    'mx_range': {'min': -10.0, 'max': 30.0},   # Mx 范围
    'my_range': {'min': -5.0, 'max': 20.0},    # My 范围
    'mz_range': {'min': -15.0, 'max': 50.0}    # Mz 范围
}
```

## 🎨 用户界面布局建议

```
┌─────────────────────────────────────────────┐
│  SAP2000 数据                               │
├─────────────────────────────────────────────┤
│  [连接 SAP2000] [断开连接]  状态: 已连接   │
├─────────────────────────────────────────────┤
│  荷载工况选择                                │
│  ┌─────────────────────────────────────┐   │
│  │ ▼ 全部荷载工况                      │   │
│  └─────────────────────────────────────┘   │
├─────────────────────────────────────────────┤
│  节点选择                                    │
│  ┌─────────────────────────────────────┐   │
│  │ [搜索节点...] [全选] [清除选择]    │   │
│  ├─────────────────────────────────────┤   │
│  │ ☑ 1  J1                            │   │
│  │ ☐ 2  J2                            │   │
│  │ ☐ 3  J3                            │   │
│  │ ...                                 │   │
│  └─────────────────────────────────────┘   │
│                                             │
│  已选择: 1 个节点                          │
├─────────────────────────────────────────────┤
│  [获取节点力]                               │
└─────────────────────────────────────────────┘
```

## ✅ 测试验证

### 测试脚本
- `test_sap2000_target.py` - 基础功能测试
- `test_sap2000_target_selected.py` - 选中节点力测试
- `test_target_selector.py` - UI 选择器测试

### 运行测试
```bash
python test_sap2000_target.py
python test_sap2000_target_selected.py
python test_target_selector.py
```

## 🚀 下一步

### 功能扩展
1. **节点力组合** - 支持荷载工况组合
2. **节点力筛选** - 按力的大小筛选
3. **节点力排序** - 按不同方向的力排序
4. **节点力导出** - 导出到 Excel/CSV
5. **节点力可视化** - 在 3D 模型中显示

### UI 改进
1. **实时预览** - 选中节点时显示力的大小
2. **批量选择** - 支持按条件批量选择节点
3. **记忆功能** - 记住上次选择的节点和荷载工况
4. **快捷操作** - 右键菜单、快捷键等

## 📝 注意事项

1. **SAP2000 必须已打开模型文件**
2. **节点标签必须唯一**
3. **荷载工况必须存在**
4. **节点力数据可能很大，建议分批处理**
5. **建议使用 TargetNodeForce 而不是 NodeForce**

## 🎯 总结

SAP2000 目标值提取功能已完整实现，包括：
- ✅ 目标节点选择器 UI 组件
- ✅ 目标值提取器核心功能
- ✅ 完整的数据结构
- ✅ 测试脚本
- ✅ 使用文档

现在可以开始从 SAP2000 模型中提取目标节点力数据了！