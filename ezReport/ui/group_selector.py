"""
SAP2000 Group 选择面板
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
                               QTableWidgetItem, QPushButton, QGroupBox, QHeaderView,
                               QLabel, QProgressBar, QCheckBox, QLineEdit, QGridLayout,
                               QTextEdit)
from PySide6.QtCore import Qt, QThread, Signal
from typing import List, Dict, Tuple

from ezReport.core.logging_config import get_logger

logger = get_logger(__name__)


class GroupSelector(QWidget):
    """Group 选择器"""
    
    selection_changed = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 标题
        title_label = QLabel("Group 选择")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Group 表格
        self.group_table = QTableWidget()
        self.group_table.setColumnCount(2)
        self.group_table.setHorizontalHeaderLabels(["选择", "Group 名称"])
        self.group_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.group_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.group_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.group_table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        
        # 检索输入框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入关键字快速搜索 Group (不区分大小写)....")
        self.search_input.textChanged.connect(self._filter_groups)
        layout.addWidget(self.search_input)

        layout.addWidget(self.group_table)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        self.select_all_btn = QPushButton("全选")
        self.select_all_btn.clicked.connect(self.select_all)
        button_layout.addWidget(self.select_all_btn)
        
        self.clear_selection_btn = QPushButton("全不选")
        self.clear_selection_btn.clicked.connect(self.clear_selection)
        button_layout.addWidget(self.clear_selection_btn)

        self.invert_selection_btn = QPushButton("反选")
        self.invert_selection_btn.clicked.connect(self.invert_selection)
        button_layout.addWidget(self.invert_selection_btn)
        
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # 信息显示
        self.selected_count_label = QLabel("已选择: 0 个 Group")
        layout.addWidget(self.selected_count_label)
    
    def set_groups(self, groups: List[str]):
        """设置 Group 列表"""
        self.group_table.setRowCount(len(groups))
        
        for i, group_name in enumerate(groups):
            # 选择复选框
            checkbox_item = QTableWidgetItem()
            checkbox_item.setCheckState(Qt.Unchecked)
            self.group_table.setItem(i, 0, checkbox_item)
            
            # Group 名称
            group_item = QTableWidgetItem(group_name)
            self.group_table.setItem(i, 1, group_item)
    
    def get_selected_groups(self) -> List[str]:
        """获取选中的 Group"""
        selected = []
        for i in range(self.group_table.rowCount()):
            checkbox_item = self.group_table.item(i, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.Checked:
                group_item = self.group_table.item(i, 1)
                if group_item:
                    selected.append(group_item.text())
        return selected
    
    def select_all(self):
        """全选（仅选择当前可见的行）"""
        for i in range(self.group_table.rowCount()):
            if not self.group_table.isRowHidden(i):
                checkbox_item = self.group_table.item(i, 0)
                if checkbox_item:
                    checkbox_item.setCheckState(Qt.Checked)
        self._update_selected_count()

    def clear_selection(self):
        """清除选择（仅清除当前可见的行）"""
        for i in range(self.group_table.rowCount()):
            if not self.group_table.isRowHidden(i):
                checkbox_item = self.group_table.item(i, 0)
                if checkbox_item:
                    checkbox_item.setCheckState(Qt.Unchecked)
        self._update_selected_count()
        
    def invert_selection(self):
        """当前可见项反选"""
        for i in range(self.group_table.rowCount()):
            if not self.group_table.isRowHidden(i):
                checkbox_item = self.group_table.item(i, 0)
                if checkbox_item:
                    state = checkbox_item.checkState()
                    checkbox_item.setCheckState(Qt.Checked if state == Qt.Unchecked else Qt.Unchecked)
        self._update_selected_count()

    def _filter_groups(self, text):
        """模糊匹配隐藏/显示表格行"""
        search_text = text.lower()
        for i in range(self.group_table.rowCount()):
            item = self.group_table.item(i, 1)
            if item:
                if search_text in item.text().lower():
                    self.group_table.setRowHidden(i, False)
                else:
                    self.group_table.setRowHidden(i, True)

    def _update_selected_count(self):
        """更新已选择数量"""
        count = len(self.get_selected_groups())
        self.selected_count_label.setText(f"已选择: {count} 个 Group")
        self.selection_changed.emit()


class ElementTypeSelector(QWidget):
    """数据类型选择器 - Frame内力和Joint荷载互斥"""

    selection_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 标题
        title_label = QLabel("数据类型选择 (互斥)")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # Frame 选择
        self.frame_checkbox = QCheckBox("Frame 内力 (杆件内力)")
        self.frame_checkbox.setChecked(True)
        self.frame_checkbox.stateChanged.connect(self._on_frame_changed)
        layout.addWidget(self.frame_checkbox)

        # Joint 选择
        self.joint_checkbox = QCheckBox("Joint 荷载 (节点荷载)")
        self.joint_checkbox.setChecked(False)
        self.joint_checkbox.stateChanged.connect(self._on_joint_changed)
        layout.addWidget(self.joint_checkbox)

        # 信息显示
        self.selected_types_label = QLabel("已选择: Frame内力")
        layout.addWidget(self.selected_types_label)

    def _on_frame_changed(self, state):
        """Frame 选择变化时，取消 Joint 选择"""
        if state == Qt.Checked.value:
            # 阻止信号循环
            self.joint_checkbox.blockSignals(True)
            self.joint_checkbox.setChecked(False)
            self.joint_checkbox.blockSignals(False)
        else:
            # 如果取消 Frame，自动选择 Joint
            if not self.joint_checkbox.isChecked():
                self.frame_checkbox.setChecked(True)
                return
        self._update_label()
        self.selection_changed.emit()

    def _on_joint_changed(self, state):
        """Joint 选择变化时，取消 Frame 选择"""
        if state == Qt.Checked.value:
            # 阻止信号循环
            self.frame_checkbox.blockSignals(True)
            self.frame_checkbox.setChecked(False)
            self.frame_checkbox.blockSignals(False)
        else:
            # 如果取消 Joint，自动选择 Frame
            if not self.frame_checkbox.isChecked():
                self.joint_checkbox.setChecked(True)
                return
        self._update_label()
        self.selection_changed.emit()

    def _update_label(self):
        """更新标签"""
        if self.frame_checkbox.isChecked():
            self.selected_types_label.setText("已选择: Frame内力")
        else:
            self.selected_types_label.setText("已选择: Joint荷载")

    def get_selected_types(self) -> List[str]:
        """获取选中的类型"""
        if self.frame_checkbox.isChecked():
            return ["Frame"]
        else:
            return ["Joint"]


class SectionSelector(QWidget):
    """截面规格选择器"""
    
    selection_changed = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 标题
        title_label = QLabel("截面规格选择 (Frame)")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 截面表格
        self.section_table = QTableWidget()
        self.section_table.setColumnCount(2)
        self.section_table.setHorizontalHeaderLabels(["选择", "截面规格"])
        self.section_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.section_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.section_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.section_table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        layout.addWidget(self.section_table)
        
        # 操作按钮
        button_layout = QHBoxLayout()

        self.select_all_btn = QPushButton("全选")
        self.select_all_btn.clicked.connect(self.select_all)
        button_layout.addWidget(self.select_all_btn)

        self.clear_selection_btn = QPushButton("全不选")
        self.clear_selection_btn.clicked.connect(self.clear_selection)
        button_layout.addWidget(self.clear_selection_btn)

        self.invert_selection_btn = QPushButton("反选")
        self.invert_selection_btn.clicked.connect(self.invert_selection)
        button_layout.addWidget(self.invert_selection_btn)

        button_layout.addStretch()

        layout.addLayout(button_layout)
        
        # 信息显示
        self.selected_count_label = QLabel("已选择: 0 个截面")
        layout.addWidget(self.selected_count_label)
    
    def set_sections(self, sections: List[str]):
        """设置截面列表"""
        self.section_table.setRowCount(len(sections))
        
        for i, section_name in enumerate(sections):
            # 选择复选框
            checkbox_item = QTableWidgetItem()
            checkbox_item.setCheckState(Qt.Unchecked)
            self.section_table.setItem(i, 0, checkbox_item)
            
            # 截面名称
            section_item = QTableWidgetItem(section_name)
            self.section_table.setItem(i, 1, section_item)
    
    def get_selected_sections(self) -> List[str]:
        """获取选中的截面"""
        selected = []
        for i in range(self.section_table.rowCount()):
            checkbox_item = self.section_table.item(i, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.Checked:
                section_item = self.section_table.item(i, 1)
                if section_item:
                    selected.append(section_item.text())
        return selected
    
    def select_all(self):
        """全选（仅选择当前可见的行）"""
        for i in range(self.section_table.rowCount()):
            if not self.section_table.isRowHidden(i):
                checkbox_item = self.section_table.item(i, 0)
                if checkbox_item:
                    checkbox_item.setCheckState(Qt.Checked)
        self._update_selected_count()

    def clear_selection(self):
        """清除选择（仅清除当前可见的行）"""
        for i in range(self.section_table.rowCount()):
            if not self.section_table.isRowHidden(i):
                checkbox_item = self.section_table.item(i, 0)
                if checkbox_item:
                    checkbox_item.setCheckState(Qt.Unchecked)
        self._update_selected_count()

    def invert_selection(self):
        """反选（仅对当前可见的行）"""
        for i in range(self.section_table.rowCount()):
            if not self.section_table.isRowHidden(i):
                checkbox_item = self.section_table.item(i, 0)
                if checkbox_item:
                    state = checkbox_item.checkState()
                    checkbox_item.setCheckState(Qt.Checked if state == Qt.Unchecked else Qt.Unchecked)
        self._update_selected_count()
    
    def _update_selected_count(self):
        """更新已选择数量"""
        count = len(self.get_selected_sections())
        self.selected_count_label.setText(f"已选择: {count} 个截面")
        self.selection_changed.emit()


class ExtractionProgressWidget(QWidget):
    """提取进度显示"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

    def set_progress(self, value: int, total: int = 100):
        """设置进度"""
        self.progress_bar.setValue(int(value / total * 100))

    def set_status(self, status: str):
        """设置状态"""
        self.status_label.setText(status)


class CoordinateFilterWidget(QWidget):
    """坐标筛选器 - 根据目标坐标查找最近节点 或 直接输入节点编号"""

    filter_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # 标题
        title_label = QLabel("节点查找")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # 启用复选框
        self.enable_checkbox = QCheckBox("启用节点筛选")
        self.enable_checkbox.setChecked(False)
        self.enable_checkbox.stateChanged.connect(self._on_enable_changed)
        layout.addWidget(self.enable_checkbox)

        # 查找模式选择
        mode_layout = QHBoxLayout()
        self.coord_mode_radio = QCheckBox("按坐标查找")
        self.coord_mode_radio.setChecked(True)
        self.joint_mode_radio = QCheckBox("按节点编号")
        mode_layout.addWidget(self.coord_mode_radio)
        mode_layout.addWidget(self.joint_mode_radio)
        layout.addLayout(mode_layout)

        # 坐标输入区域
        self.coord_group = QGroupBox("目标坐标 (支持单坐标或多点)")
        coord_layout = QGridLayout()
        coord_layout.setSpacing(5)

        # 说明标签
        hint_label = QLabel("提示: 每行一个坐标点，格式: x,y,z 或 x, 或 ,y, 或 ,,z (中英文逗号均可)")
        hint_label.setStyleSheet("color: #666; font-size: 9px;")
        coord_layout.addWidget(hint_label, 0, 0, 1, 4)

        # 多点坐标输入区域 (使用 QTextEdit 支持换行)
        self.multi_coord_edit = QTextEdit()
        self.multi_coord_edit.setPlaceholderText("多点坐标，每行一个:\n例如:\n5,,  (只限制X=5)\n,10,  (只限制Y=10)\n0,0,0  (完整坐标)\n5,10,  (限制X和Y)")
        self.multi_coord_edit.setMaximumHeight(100)
        self.multi_coord_edit.setEnabled(False)
        coord_layout.addWidget(self.multi_coord_edit, 1, 0, 1, 4)

        # 容差
        coord_layout.addWidget(QLabel("容差:"), 2, 0)
        self.radius_edit = QLineEdit()
        self.radius_edit.setPlaceholderText("0.1")
        self.radius_edit.setText("0.1")
        self.radius_edit.setMinimumWidth(60)
        self.radius_edit.setEnabled(False)
        coord_layout.addWidget(self.radius_edit, 2, 1)

        self.coord_group.setLayout(coord_layout)
        layout.addWidget(self.coord_group)

        # 节点编号输入区域
        self.joint_group = QGroupBox("节点编号")
        joint_layout = QVBoxLayout()

        self.joint_list_edit = QLineEdit()
        self.joint_list_edit.setPlaceholderText("输入节点编号，用逗号分隔 (如: 1,2,3)")
        self.joint_list_edit.setEnabled(False)
        joint_layout.addWidget(self.joint_list_edit)

        self.joint_group.setLayout(joint_layout)
        self.joint_group.hide()  # 默认隐藏
        layout.addWidget(self.joint_group)

        # 模式切换
        self.coord_mode_radio.stateChanged.connect(self._on_mode_changed)
        self.joint_mode_radio.stateChanged.connect(self._on_mode_changed)

        # 清除按钮
        self.clear_btn = QPushButton("清除")
        self.clear_btn.clicked.connect(self._clear_filter)
        self.clear_btn.setEnabled(False)
        layout.addWidget(self.clear_btn)

        # 状态标签
        self.status_label = QLabel("未启用")
        self.status_label.setStyleSheet("color: #666; font-size: 10px;")
        layout.addWidget(self.status_label)

        # 连接信号
        self.radius_edit.textChanged.connect(self._on_filter_changed)
        self.joint_list_edit.textChanged.connect(self._on_filter_changed)
        self.multi_coord_edit.textChanged.connect(self._on_filter_changed)

    def _on_mode_changed(self):
        coord_mode = self.coord_mode_radio.isChecked()
        joint_mode = self.joint_mode_radio.isChecked()

        if coord_mode:
            self.joint_mode_radio.blockSignals(True)
            self.joint_mode_radio.setChecked(False)
            self.joint_mode_radio.blockSignals(False)
            self.coord_group.show()
            self.joint_group.hide()
        elif joint_mode:
            self.coord_mode_radio.blockSignals(True)
            self.coord_mode_radio.setChecked(False)
            self.coord_mode_radio.blockSignals(False)
            self.coord_group.hide()
            self.joint_group.show()

        self._update_status()

    def _on_enable_changed(self, state):
        enabled = state == Qt.Checked.value  # 使用 .value 来比较整数值
        logger.debug(f"_on_enable_changed called: state={state}, enabled={enabled}")

        self.radius_edit.setEnabled(enabled)
        self.joint_list_edit.setEnabled(enabled)
        self.multi_coord_edit.setEnabled(enabled)
        self.clear_btn.setEnabled(enabled)
        self.coord_mode_radio.setEnabled(enabled)
        self.joint_mode_radio.setEnabled(enabled)

        if enabled:
            self.status_label.setText("已启用")
            self.status_label.setStyleSheet("color: #2e7d32; font-size: 10px;")
        else:
            self.status_label.setText("未启用")
            self.status_label.setStyleSheet("color: #666; font-size: 10px;")

        self.filter_changed.emit()

    def _on_filter_changed(self):
        self.filter_changed.emit()
        self._update_status()

    def _clear_filter(self):
        self.radius_edit.setText("0.1")
        self.joint_list_edit.clear()
        self.multi_coord_edit.clear()

    def _update_status(self):
        if self.joint_mode_radio.isChecked():
            joints = self.joint_list_edit.text()
            if joints:
                self.status_label.setText(f"节点: {joints[:20]}...")
            else:
                self.status_label.setText("已启用 (无节点编号)")
        else:
            coord_text = self.multi_coord_edit.toPlainText()
            if coord_text:
                lines = [l.strip() for l in coord_text.split('\n') if l.strip()]
                self.status_label.setText(f"已输入 {len(lines)} 个坐标点")
            else:
                self.status_label.setText("已启用 (无目标坐标)")

    def is_enabled(self) -> bool:
        return self.enable_checkbox.isChecked()

    def get_filter_params(self) -> dict:
        """获取筛选参数

        Returns:
            {'mode': 'multi_points', 'points': [{'x': float or None, 'y': float or None, 'z': float or None}, ...], 'tolerance': float}
            或 {'mode': 'joints', 'joints': ['1', '2', ...]}
            或 {} 表示未启用
        """
        if not self.is_enabled():
            return {}

        # 节点编号模式
        if self.joint_mode_radio.isChecked():
            joints_text = self.joint_list_edit.text().strip()
            if not joints_text:
                return {}

            # 解析节点编号列表（支持中英文逗号）
            joints = [j.strip() for j in joints_text.replace('，', ',').split(',') if j.strip()]
            if not joints:
                return {}

            return {
                'mode': 'joints',
                'joints': joints
            }

        # 坐标查找模式
        coord_text = self.multi_coord_edit.toPlainText().strip()
        if not coord_text:
            return {}

        # 统一替换中文逗号为英文逗号
        coord_text = coord_text.replace('，', ',')

        # 解析多点坐标
        points = []
        for line in coord_text.split('\n'):
            line = line.strip()
            if not line:
                continue

            # 支持多种分隔符
            parts = None
            for sep in [',', ' ', '\t']:
                if sep in line:
                    parts = [p.strip() for p in line.split(sep)]
                    break

            if parts is None:
                # 单个数值，默认为 X 坐标
                try:
                    points.append({'x': float(line), 'y': None, 'z': None})
                except ValueError:
                    continue
            else:
                # 解析坐标分量
                point = {'x': None, 'y': None, 'z': None}
                axes = ['x', 'y', 'z']
                for i, part in enumerate(parts[:3]):
                    if part and part not in ['', '-']:
                        try:
                            point[axes[i]] = float(part)
                        except ValueError:
                            pass
                points.append(point)

        if not points:
            return {}

        # 获取容差
        tolerance = 0.1
        try:
            if self.radius_edit.text():
                tolerance = float(self.radius_edit.text())
        except ValueError:
            pass

        return {
            'mode': 'multi_points',
            'points': points,
            'tolerance': tolerance
        }
