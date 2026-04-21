"""
SAP2000 目标节点选择面板
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                               QTableWidgetItem, QPushButton, QGroupBox, QHeaderView,
                               QLabel, QLineEdit, QComboBox)
from PySide6.QtCore import Qt
from typing import List, Optional


class TargetNodeSelector(QWidget):
    """目标节点选择器"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 标题
        title_label = QLabel("目标节点选择")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 荷载工况选择
        load_case_group = QGroupBox("荷载工况选择")
        load_case_layout = QVBoxLayout()
        
        self.load_case_combo = QComboBox()
        self.load_case_combo.addItem("全部荷载工况")
        load_case_layout.addWidget(self.load_case_combo)
        
        load_case_group.setLayout(load_case_layout)
        layout.addWidget(load_case_group)
        
        # 节点选择
        node_group = QGroupBox("节点选择")
        node_layout = QVBoxLayout()
        
        # 搜索框
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索节点...")
        search_layout.addWidget(self.search_input)
        
        self.select_all_btn = QPushButton("全选")
        search_layout.addWidget(self.select_all_btn)
        
        self.clear_selection_btn = QPushButton("清除选择")
        search_layout.addWidget(self.clear_selection_btn)
        
        node_layout.addLayout(search_layout)
        
        # 节点表格
        self.node_table = QTableWidget()
        self.node_table.setColumnCount(3)
        self.node_table.setHorizontalHeaderLabels(["选择", "节点编号", "节点标签"])
        self.node_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.node_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.node_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.node_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.node_table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        node_layout.addWidget(self.node_table)
        node_group.setLayout(node_layout)
        layout.addWidget(node_group)
        
        # 信息显示
        info_layout = QHBoxLayout()
        self.selected_count_label = QLabel("已选择: 0 个节点")
        info_layout.addWidget(self.selected_count_label)
        info_layout.addStretch()
        
        layout.addLayout(info_layout)
    
    def set_load_cases(self, load_cases: List[str]):
        """设置荷载工况列表"""
        current_text = self.load_case_combo.currentText()
        self.load_case_combo.clear()
        self.load_case_combo.addItem("全部荷载工况")
        self.load_case_combo.addItems(load_cases)
        self.load_case_combo.setCurrentText(current_text)
    
    def get_selected_load_cases(self) -> List[str]:
        """获取选中的荷载工况"""
        selected = self.load_case_combo.currentText()
        if selected == "全部荷载工况":
            return []
        return [selected]
    
    def set_nodes(self, nodes: List[str]):
        """设置节点列表"""
        self.node_table.setRowCount(len(nodes))
        
        for i, node_label in enumerate(nodes):
            # 选择复选框
            checkbox_item = QTableWidgetItem()
            checkbox_item.setCheckState(Qt.Unchecked)
            self.node_table.setItem(i, 0, checkbox_item)
            
            # 节点编号（从标签中提取）
            node_id_item = QTableWidgetItem(str(i + 1))
            self.node_table.setItem(i, 1, node_id_item)
            
            # 节点标签
            node_label_item = QTableWidgetItem(node_label)
            self.node_table.setItem(i, 2, node_label_item)
    
    def get_selected_nodes(self) -> List[str]:
        """获取选中的节点"""
        selected_nodes = []
        for i in range(self.node_table.rowCount()):
            checkbox_item = self.node_table.item(i, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.Checked:
                node_label_item = self.node_table.item(i, 2)
                if node_label_item:
                    selected_nodes.append(node_label_item.text())
        return selected_nodes
    
    def select_all(self):
        """全选"""
        for i in range(self.node_table.rowCount()):
            checkbox_item = self.node_table.item(i, 0)
            if checkbox_item:
                checkbox_item.setCheckState(Qt.Checked)
        self._update_selected_count()
    
    def clear_selection(self):
        """清除选择"""
        for i in range(self.node_table.rowCount()):
            checkbox_item = self.node_table.item(i, 0)
            if checkbox_item:
                checkbox_item.setCheckState(Qt.Unchecked)
        self._update_selected_count()
    
    def _update_selected_count(self):
        """更新已选择数量"""
        count = len(self.get_selected_nodes())
        self.selected_count_label.setText(f"已选择: {count} 个节点")
