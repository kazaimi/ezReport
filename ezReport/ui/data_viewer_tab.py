import sys
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableView,
                               QLabel, QLineEdit, QHeaderView, QAbstractItemView,
                               QPushButton, QGroupBox, QGridLayout, QFrame, QTableWidget,
                               QTableWidgetItem)
from PySide6.QtCore import Qt, QAbstractTableModel, QSortFilterProxyModel, QModelIndex, Signal
from PySide6.QtGui import QFont, QColor
from typing import List, Any
from ezReport.models.data_types import FrameForce, JointLoad


class NumericSortProxyModel(QSortFilterProxyModel):
    """支持数值排序的代理模型"""
    def lessThan(self, left: QModelIndex, right: QModelIndex) -> bool:
        left_data = self.sourceModel().data(left, Qt.DisplayRole)
        right_data = self.sourceModel().data(right, Qt.DisplayRole)

        # 尝试数值比较
        try:
            left_num = float(str(left_data))
            right_num = float(str(right_data))
            return left_num < right_num
        except (ValueError, TypeError):
            pass

        # 回退到字符串比较
        return super().lessThan(left, right)


class FrameForceTableModel(QAbstractTableModel):
    """Frame 内力表格模型"""
    def __init__(self, data: List[FrameForce] = None):
        super().__init__()
        self._data = data or []
        self._headers = ["Frame", "Station", "OutputCase", "StepType", "P", "V2", "V3", "T", "M2", "M3"]

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if not index.isValid() or role != Qt.DisplayRole:
            return None

        row = index.row()
        col = index.column()
        item = self._data[row]

        if col == 0: return item.frame
        elif col == 1: return f"{item.station:.3f}"
        elif col == 2: return item.output_case
        elif col == 3: return item.step_type
        elif col == 4: return f"{item.p:.2f}"
        elif col == 5: return f"{item.v2:.2f}"
        elif col == 6: return f"{item.v3:.2f}"
        elif col == 7: return f"{item.t:.2f}"
        elif col == 8: return f"{item.m2:.2f}"
        elif col == 9: return f"{item.m3:.2f}"

        return None

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._data)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._headers)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole) -> Any:
        if role == Qt.DisplayRole:
            if orientation == Qt.Horizontal:
                if section < len(self._headers):
                    return self._headers[section]
            else:
                return str(section + 1)
        return None

    def update_data(self, new_data: List[FrameForce]):
        self.beginResetModel()
        self._data = new_data
        self.endResetModel()


class JointLoadTableModel(QAbstractTableModel):
    """Joint 荷载表格模型"""
    def __init__(self, data: List[JointLoad] = None):
        super().__init__()
        self._data = data or []
        self._headers = ["Joint", "LoadCase", "CoordSys", "Fx", "Fy", "Fz", "Mx", "My", "Mz"]

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if not index.isValid() or role != Qt.DisplayRole:
            return None

        row = index.row()
        col = index.column()
        item = self._data[row]

        if col == 0: return item.joint
        elif col == 1: return item.load_case
        elif col == 2: return item.coord_sys
        elif col == 3: return f"{item.f1:.2f}"
        elif col == 4: return f"{item.f2:.2f}"
        elif col == 5: return f"{item.f3:.2f}"
        elif col == 6: return f"{item.m1:.2f}"
        elif col == 7: return f"{item.m2:.2f}"
        elif col == 8: return f"{item.m3:.2f}"

        return None

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._data)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._headers)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole) -> Any:
        if role == Qt.DisplayRole:
            if orientation == Qt.Horizontal:
                if section < len(self._headers):
                    return self._headers[section]
            else:
                return str(section + 1)
        return None

    def update_data(self, new_data: List[JointLoad]):
        self.beginResetModel()
        self._data = new_data
        self.endResetModel()


class ForcesDataViewer(QWidget):
    """
    极速内力清洗审查站 (支持 Frame内力 和 Joint荷载 两种模式)
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_mode = "frame"  # "frame" 或 "joint"
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # 顶部工具栏
        tool_layout = QHBoxLayout()

        self.title_label = QLabel("数据池")
        self.title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50;")
        tool_layout.addWidget(self.title_label)

        tool_layout.addStretch()

        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("关键词过滤...")
        self.filter_input.setMinimumWidth(250)
        self.filter_input.textChanged.connect(self._on_filter_changed)
        tool_layout.addWidget(self.filter_input)

        layout.addLayout(tool_layout)

        # 底部大数据表格
        self.table_view = QTableView()
        self.table_view.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_view.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_view.setAlternatingRowColors(True)
        self.table_view.setSortingEnabled(True)

        # Frame 内力模型
        self.frame_source_model = FrameForceTableModel()
        self.frame_proxy_model = NumericSortProxyModel()
        self.frame_proxy_model.setSourceModel(self.frame_source_model)
        self.frame_proxy_model.setFilterKeyColumn(-1)
        self.frame_proxy_model.setFilterCaseSensitivity(Qt.CaseInsensitive)

        # Joint 荷载模型
        self.joint_source_model = JointLoadTableModel()
        self.joint_proxy_model = NumericSortProxyModel()
        self.joint_proxy_model.setSourceModel(self.joint_source_model)
        self.joint_proxy_model.setFilterKeyColumn(-1)
        self.joint_proxy_model.setFilterCaseSensitivity(Qt.CaseInsensitive)

        # 默认显示 Frame 模型
        self.table_view.setModel(self.frame_proxy_model)
        layout.addWidget(self.table_view)

        # === 内力统计面板 ===
        self.stats_group = QGroupBox("内力统计 (自动计算)")
        stats_layout = QVBoxLayout()
        stats_layout.setContentsMargins(5, 5, 5, 5)

        # 使用 QTableWidget 代替 GridLayout
        self.stats_table = QTableWidget()
        self.stats_table.setColumnCount(5)
        self.stats_table.setHorizontalHeaderLabels(["内力类型", "最小值", "最大值", "最大绝对值", "对应工况"])
        self.stats_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.stats_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.stats_table.setShowGrid(True)
        self.stats_table.setAlternatingRowColors(True)
        self.stats_table.verticalHeader().setVisible(False)

        # 设置列宽模式
        header = self.stats_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.Stretch)
        self.stats_table.setColumnWidth(0, 100)

        # 设置表头样式
        self.stats_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #ccc;
                font-size: 11px;
            }
            QHeaderView::section {
                background-color: #e0e0e0;
                font-weight: bold;
                font-size: 11px;
                padding: 5px;
                border: 1px solid #ccc;
            }
            QTableWidget::item {
                padding: 3px;
            }
        """)

        stats_layout.addWidget(self.stats_table)
        self.stats_group.setLayout(stats_layout)
        layout.addWidget(self.stats_group)

        # Frame 内力类型行
        self.frame_force_types = [
            ("P (轴力)", "p"),
            ("V2 (剪力2)", "v2"),
            ("V3 (剪力3)", "v3"),
            ("T (扭矩)", "t"),
            ("M2 (弯矩2)", "m2"),
            ("M3 (弯矩3)", "m3")
        ]

        # Joint 荷载类型行
        self.joint_force_types = [
            ("Fx (力X)", "f1"),
            ("Fy (力Y)", "f2"),
            ("Fz (力Z)", "f3"),
            ("Mx (弯矩X)", "m1"),
            ("My (弯矩Y)", "m2"),
            ("Mz (弯矩Z)", "m3")
        ]

        self.stat_labels = {}
        self._create_stat_rows(self.frame_force_types)

        self.stats_group.setLayout(stats_layout)
        layout.addWidget(self.stats_group)

        # 状态统计栏
        self.status_label = QLabel("当前共载入: 0 条数据")
        layout.addWidget(self.status_label)

    def _create_stat_rows(self, force_types):
        """创建统计行"""
        self.stats_table.setRowCount(len(force_types))
        self.stat_labels = {}

        for row, (name, attr) in enumerate(force_types):
            # 内力名称 - 左对齐
            name_item = QTableWidgetItem(name)
            name_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.stats_table.setItem(row, 0, name_item)

            # 最小值 - 右对齐
            min_item = QTableWidgetItem("-")
            min_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.stats_table.setItem(row, 1, min_item)

            # 最大值 - 右对齐
            max_item = QTableWidgetItem("-")
            max_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.stats_table.setItem(row, 2, max_item)

            # 最大绝对值 - 右对齐，红色加粗
            abs_max_item = QTableWidgetItem("-")
            abs_max_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            abs_max_item.setForeground(QColor("#d32f2f"))
            font = abs_max_item.font()
            font.setBold(True)
            abs_max_item.setFont(font)
            self.stats_table.setItem(row, 3, abs_max_item)

            # 对应工况 - 左对齐
            case_item = QTableWidgetItem("-")
            case_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.stats_table.setItem(row, 4, case_item)

            self.stat_labels[attr] = {
                'min': min_item,
                'max': max_item,
                'abs_max': abs_max_item,
                'case': case_item
            }

    def load_forces(self, frame_forces: List[FrameForce]):
        """装载 Frame 内力数据"""
        self._current_mode = "frame"
        self.table_view.setModel(self.frame_proxy_model)
        self.frame_source_model.update_data(frame_forces)
        count = len(frame_forces)
        self.status_label.setText(f"当前共载入: {count} 条 Frame 内力数据")
        self.title_label.setText("Frame 内力数据检视")
        self.table_view.resizeColumnsToContents()

        # 更新统计面板
        self._create_stat_rows(self.frame_force_types)
        self._calculate_frame_statistics(frame_forces)

    def load_joint_loads(self, joint_loads: List[JointLoad]):
        """装载 Joint 荷载数据"""
        self._current_mode = "joint"
        self.table_view.setModel(self.joint_proxy_model)
        self.joint_source_model.update_data(joint_loads)
        count = len(joint_loads)
        self.status_label.setText(f"当前共载入: {count} 条 Joint 荷载数据")
        self.title_label.setText("Joint 荷载数据检视")
        self.table_view.resizeColumnsToContents()

        # 更新统计面板
        self._create_stat_rows(self.joint_force_types)
        self._calculate_joint_statistics(joint_loads)

    def _calculate_frame_statistics(self, forces: List[FrameForce]):
        """计算 Frame 内力统计数据"""
        if not forces:
            for attr in self.stat_labels:
                self.stat_labels[attr]['min'].setText("-")
                self.stat_labels[attr]['max'].setText("-")
                self.stat_labels[attr]['abs_max'].setText("-")
                self.stat_labels[attr]['case'].setText("-")
            return

        for attr in self.stat_labels:
            values = [(getattr(f, attr), f.output_case) for f in forces]
            values = [(v, c) for v, c in values if v != 0]

            if not values:
                self.stat_labels[attr]['min'].setText("-")
                self.stat_labels[attr]['max'].setText("-")
                self.stat_labels[attr]['abs_max'].setText("-")
                self.stat_labels[attr]['case'].setText("-")
                continue

            min_val = min(values, key=lambda x: x[0])
            max_val = max(values, key=lambda x: x[0])
            abs_max_val = max(values, key=lambda x: abs(x[0]))

            self.stat_labels[attr]['min'].setText(f"{min_val[0]:.2f}")
            self.stat_labels[attr]['max'].setText(f"{max_val[0]:.2f}")
            self.stat_labels[attr]['abs_max'].setText(f"{abs(abs_max_val[0]):.2f}")
            case_text = abs_max_val[1][:30] if len(abs_max_val[1]) > 30 else abs_max_val[1]
            self.stat_labels[attr]['case'].setText(case_text)
            self.stat_labels[attr]['case'].setToolTip(abs_max_val[1])

    def _calculate_joint_statistics(self, loads: List[JointLoad]):
        """计算 Joint 荷载统计数据"""
        if not loads:
            for attr in self.stat_labels:
                self.stat_labels[attr]['min'].setText("-")
                self.stat_labels[attr]['max'].setText("-")
                self.stat_labels[attr]['abs_max'].setText("-")
                self.stat_labels[attr]['case'].setText("-")
            return

        for attr in self.stat_labels:
            values = [(getattr(l, attr), l.load_case) for l in loads]
            values = [(v, c) for v, c in values if v != 0]

            if not values:
                self.stat_labels[attr]['min'].setText("-")
                self.stat_labels[attr]['max'].setText("-")
                self.stat_labels[attr]['abs_max'].setText("-")
                self.stat_labels[attr]['case'].setText("-")
                continue

            min_val = min(values, key=lambda x: x[0])
            max_val = max(values, key=lambda x: x[0])
            abs_max_val = max(values, key=lambda x: abs(x[0]))

            self.stat_labels[attr]['min'].setText(f"{min_val[0]:.2f}")
            self.stat_labels[attr]['max'].setText(f"{max_val[0]:.2f}")
            self.stat_labels[attr]['abs_max'].setText(f"{abs(abs_max_val[0]):.2f}")
            case_text = abs_max_val[1][:30] if len(abs_max_val[1]) > 30 else abs_max_val[1]
            self.stat_labels[attr]['case'].setText(case_text)
            self.stat_labels[attr]['case'].setToolTip(abs_max_val[1])

    def _on_filter_changed(self, text: str):
        if self._current_mode == "frame":
            self.frame_proxy_model.setFilterWildcard(f"*{text}*")
        else:
            self.joint_proxy_model.setFilterWildcard(f"*{text}*")
