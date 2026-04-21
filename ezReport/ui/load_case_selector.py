from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                               QTableWidgetItem, QPushButton, QHeaderView,
                               QLabel, QLineEdit)
from PySide6.QtCore import Qt, Signal
from typing import List

class LoadCaseSelector(QWidget):
    """Load Case 工况选择器"""
    
    selection_changed = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 标题
        title_label = QLabel("工况/组合 (Load Case) 选择")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 检索输入框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索工况 (如 Dead, Live)....")
        self.search_input.textChanged.connect(self._filter_items)
        layout.addWidget(self.search_input)

        # 表格
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["选择", "工况名称"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        layout.addWidget(self.table)
        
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
        self.selected_count_label = QLabel("已选择: 0 个工况")
        layout.addWidget(self.selected_count_label)
    
    def set_load_cases(self, cases: List[str]):
        """设置列表"""
        self.table.setRowCount(len(cases))
        for i, name in enumerate(cases):
            checkbox_item = QTableWidgetItem()
            checkbox_item.setCheckState(Qt.Unchecked)
            self.table.setItem(i, 0, checkbox_item)
            
            name_item = QTableWidgetItem(name)
            self.table.setItem(i, 1, name_item)
            
        # 默认选中那些带 D/L/E/W/DEAD/LIVE 的或者前五个
        self._auto_select_default_cases(cases)
        self._update_selected_count()
        
    def _auto_select_default_cases(self, cases):
        defaults_kw = ['d', 'dead', 'l', 'live', 'ex', 'ey', 'wind', 'eq', 'e_']
        for i, name in enumerate(cases):
            lname = name.lower()
            if any(k in lname for k in defaults_kw):
                item = self.table.item(i, 0)
                if item: item.setCheckState(Qt.Checked)
    
    def get_selected_cases(self) -> List[str]:
        selected = []
        for i in range(self.table.rowCount()):
            checkbox_item = self.table.item(i, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.Checked:
                name_item = self.table.item(i, 1)
                if name_item:
                    selected.append(name_item.text())
        return selected

    def select_all(self):
        for i in range(self.table.rowCount()):
            if not self.table.isRowHidden(i):
                item = self.table.item(i, 0)
                if item: item.setCheckState(Qt.Checked)
        self._update_selected_count()
    
    def clear_selection(self):
        for i in range(self.table.rowCount()):
            if not self.table.isRowHidden(i):
                item = self.table.item(i, 0)
                if item: item.setCheckState(Qt.Unchecked)
        self._update_selected_count()
        
    def invert_selection(self):
        for i in range(self.table.rowCount()):
            if not self.table.isRowHidden(i):
                item = self.table.item(i, 0)
                if item:
                    state = item.checkState()
                    item.setCheckState(Qt.Checked if state == Qt.Unchecked else Qt.Unchecked)
        self._update_selected_count()

    def _filter_items(self, text):
        search_text = text.lower()
        for i in range(self.table.rowCount()):
            item = self.table.item(i, 1)
            if item:
                if search_text in item.text().lower():
                    self.table.setRowHidden(i, False)
                else:
                    self.table.setRowHidden(i, True)

    def _update_selected_count(self):
        count = len(self.get_selected_cases())
        self.selected_count_label.setText(f"已选择: {count} 个工况")
        self.selection_changed.emit()
