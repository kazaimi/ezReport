# SAP2000 Group 内力提取功能

## 📋 功能说明

已成功实现 SAP2000 Group 内力提取功能，支持按三层分类提取内力数据：
1. **第一层：Group 分类** - 从模型中获取所有 Group，用户可多选
2. **第二层：单元类型** - 区分 Frame（杆件）和 Joint（节点）
3. **第三层：截面规格** - 仅 Frame 有截面规格，支持多选

## 🎯 实现的功能

### 1. 核心功能
- ✅ 获取所有 Group 列表
- ✅ 获取 Group 中的对象（Frame 和 Joint）
- ✅ 获取截面规格列表
- ✅ 提取 Frame 内力（轴力、剪力、扭矩、弯矩）
- ✅ 提取 Joint 力（Fx, Fy, Fz, Mx, My, Mz）
- ✅ 支持批量选择多个 Group
- ✅ 支持批量选择截面规格
- ✅ 进度条显示提取状态

### 2. UI 组件
- ✅ `GroupSelector` - Group 选择器（支持多选）
- ✅ `ElementTypeSelector` - 单元类型选择器（Frame/Joint）
- ✅ `SectionSelector` - 截面规格选择器（支持多选）
- ✅ `ExtractionProgressWidget` - 提取进度显示

### 3. 数据结构
- ✅ `ElementType` - 单元类型枚举
- ✅ `FrameForce` - 杆件内力数据
- ✅ `NodeForce` - 节点力数据
- ✅ `GroupElement` - Group 中的单元

## 📂 文件结构

### 新增文件
```
ezReport/
├── core/
│   ├── sap2000_group_extractor.py      # Group 内力提取器
│   └── sap2000_interface.py            # 已更新，添加 Group 方法
├── ui/
│   └── group_selector.py               # Group 选择器 UI 组件
└── models/
    └── project_info.py                 # 已更新

test_sap2000_group_extractor.py         # Group 提取器测试
test_group_selector_ui.py               # UI 组件测试
```

### 修改文件
```
ezReport/ui/main_window.py              # 集成 Group 选择功能
```

## 🚀 使用方法

### 1. 连接 SAP2000
1. 在"项目信息"标签页中选择 SAP2000 模型文件
2. 切换到"SAP2000 数据"标签页
3. 点击"连接 SAP2000"按钮

### 2. 选择 Group
- 在"Group 选择"区域勾选需要的 Group
- 支持全选/清除选择

### 3. 选择单元类型
- 勾选需要的单元类型（Frame / Joint）
- 如果只选择 Joint，截面规格选择器将被禁用

### 4. 选择截面规格（仅 Frame）
- 在"截面规格选择"区域勾选需要的截面
- 支持全选/清除选择

### 5. 提取内力
- 点击"提取 Group 内力"按钮
- 程序会按选择的条件提取内力数据
- 进度条显示提取进度
- 提取完成后在"生成报告"标签页查看结果

## 📊 提取的数据

### Frame 内力
- 杆件标签和 ID
- 截面规格
- 荷载工况
- 轴力 (Axial)
- 剪力2 (Shear2)
- 剪力3 (Shear3)
- 扭矩 (Torsion)
- 弯矩2 (Moment2)
- 弯矩3 (Moment3)

### Joint 力
- 节点标签和 ID
- 荷载工况
- X 方向力 (Fx)
- Y 方向力 (Fy)
- Z 方向力 (Fz)
- X 方向弯矩 (Mx)
- Y 方向弯矩 (My)
- Z 方向弯矩 (Mz)

## 🔧 技术实现

### 分类机制
```
Group (第一层)
  └─ 单元类型 (第二层)
      ├─ Frame
      │   └─ 截面规格 (第三层)
      │       └─ 提取 Frame 内力
      └─ Joint
          └─ 提取 Joint 力
```

### 批量选择
- 支持多选 Group
- 支持多选截面规格
- 支持同时选择 Frame 和 Joint

### 进度显示
- 进度条显示提取进度
- 状态标签显示当前提取的 Group 名称
- 完成后显示总提取数量

## ✅ 测试

### 单元测试
- ✅ `test_sap2000_group_extractor.py` - Group 提取器功能测试
- ✅ `test_group_selector_ui.py` - UI 组件测试

### 集成测试
- ✅ 主程序导入测试通过
- ✅ SAP2000 连接测试通过
- ✅ Group 列表获取测试通过

## 📝 注意事项

1. **性能考虑**
   - 大型模型可能需要较长时间提取数据
   - 建议一次不要选择过多 Group
   - 可以先选择少量数据测试

2. **数据量控制**
   - 报告预览最多显示 20 条数据
   - 超过 20 条会显示"... (共 X 条)"

3. **荷载工况**
   - 自动提取 D, L, EX, EY, WIND_X, WIND_Y 等常见荷载工况
   - 如果模型中没有这些荷载，会提取前 5 个荷载工况

## 🎨 未来扩展

可能的改进方向：
1. 支持自定义荷载工况选择
2. 支持更多单元类型（Cable, Solid, Area 等）
3. 支持内力组合
4. 支持导出到 Excel
5. 支持内力图显示
