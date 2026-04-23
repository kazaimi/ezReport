import sys
import os
import json
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QTabWidget, QLabel, QLineEdit,
                               QPushButton, QFileDialog, QMessageBox, QGroupBox,
                               QFormLayout, QComboBox, QTextEdit,
                               QProgressBar, QTableWidget, QTableWidgetItem,
                               QHeaderView, QStyledItemDelegate, QStyleOptionViewItem,
                               QScrollArea, QCheckBox, QStackedWidget, QDialog)
from PySide6.QtCore import Qt, QThread, Signal, QDate, QTimer
from PySide6.QtGui import QFont
from typing import Optional, List

from ezReport.core.sap2000_csv_parser import SAP2000CSVParser
from ezReport.models.data_types import FrameForce, NodeForce
from ezReport.core.sap2000_exporter import SAP2000AutomatedExporter
from ezReport.core.mathcad_interface import MathcadInterface
from ezReport.core.sap2000_group_extractor import SAP2000GroupExtractor, GroupSelection
from ezReport.models.project_info import ProjectInfo
from ezReport.models.mathcad_variable_manager import variable_manager
from ezReport.ui.group_selector import (GroupSelector, ElementTypeSelector,
                                        SectionSelector, ExtractionProgressWidget,
                                        CoordinateFilterWidget)
from ezReport.ui.load_case_selector import LoadCaseSelector
from ezReport.ui.data_viewer_tab import ForcesDataViewer


class NodeForceTableDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)


class ExportProgressDialog(QDialog):
    """导出进度对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("导出进度")
        self.setMinimumWidth(500)
        self.setMinimumHeight(300)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowCloseButtonHint)  # 禁用关闭按钮

        layout = QVBoxLayout(self)

        # 标题
        self.title_label = QLabel("正在从 SAP2000 导出数据...")
        self.title_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        layout.addWidget(self.title_label)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # 不确定进度模式
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

        # 详细信息文本框
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setMaximumHeight(150)
        self.detail_text.setStyleSheet("background-color: #f5f5f5; font-family: Consolas, monospace;")
        layout.addWidget(self.detail_text)

        # 提示信息
        self.hint_label = QLabel("提示: 大型模型导出可能需要几分钟，请耐心等待...")
        self.hint_label.setStyleSheet("color: #666; font-style: italic;")
        layout.addWidget(self.hint_label)

    def update_progress(self, msg: str):
        """更新进度信息"""
        self.detail_text.append(msg)
        scrollbar = self.detail_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def set_title(self, title: str):
        """设置标题"""
        self.title_label.setText(title)

    def set_indeterminate(self, indeterminate: bool):
        """设置是否为不确定进度模式"""
        if indeterminate:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, 100)


class QuickVerificationPanel(QWidget):
    """快速结果校核面板"""
    
    def __init__(self, mathcad_interface: MathcadInterface, parent=None):
        super().__init__(parent)
        self.mathcad = mathcad_interface
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 标题
        title_label = QLabel("快速结果校核")
        title_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 分隔线
        line = QWidget()
        line.setFixedHeight(2)
        line.setStyleSheet("background-color: #cccccc;")
        layout.addWidget(line)
        
        # 滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        
        # 输出变量表格
        outputs_group = QGroupBox("输出变量结果")
        outputs_layout = QVBoxLayout()
        
        self.outputs_table = QTableWidget()
        self.outputs_table.setColumnCount(3)
        self.outputs_table.setHorizontalHeaderLabels(["变量别名", "中文名称", "计算结果"])
        self.outputs_table.horizontalHeader().setStretchLastSection(True)
        self.outputs_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.outputs_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.outputs_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.outputs_table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        outputs_layout.addWidget(self.outputs_table)
        outputs_group.setLayout(outputs_layout)
        scroll_layout.addWidget(outputs_group)
        
        # 操作按钮
        action_layout = QHBoxLayout()
        
        self.update_outputs_btn = QPushButton("刷新结果")
        self.update_outputs_btn.clicked.connect(self._refresh_outputs)
        
        self.calculate_btn = QPushButton("重新计算")
        self.calculate_btn.clicked.connect(self._calculate_and_refresh)
        
        action_layout.addWidget(self.update_outputs_btn)
        action_layout.addWidget(self.calculate_btn)
        action_layout.addStretch()
        
        scroll_layout.addLayout(action_layout)
        
        scroll_area.setWidget(scroll_content)
        layout.addWidget(scroll_area)
        
        # 初始化输出变量列表
        self._init_output_list()
    
    def _init_output_list(self):
        """初始化输出变量列表"""
        if not self.mathcad.worksheet:
            return
        
        outputs = self.mathcad.get_outputs()
        
        self.output_aliases = []
        self.outputs_table.setRowCount(len(outputs))
        
        for i, alias in enumerate(outputs):
            # 获取变量详细信息
            var = variable_manager.get_variable_by_alias(alias)
            
            # 设置别名
            self.outputs_table.setItem(i, 0, QTableWidgetItem(alias))
            self.output_aliases.append(alias)
            
            # 设置中文名称
            if var:
                name_item = QTableWidgetItem(var.chinese_name)
                name_item.setToolTip(var.description)
                self.outputs_table.setItem(i, 1, name_item)
            else:
                self.outputs_table.setItem(i, 1, QTableWidgetItem(alias))
            
            # 设置结果列（初始为空）
            self.outputs_table.setItem(i, 2, QTableWidgetItem(""))
    
    def _refresh_outputs(self):
        """刷新输出变量结果"""
        if not self.mathcad.worksheet:
            QMessageBox.warning(self, "错误", "请先连接 Mathcad 并打开模板。")
            return
        
        # 先计算
        if not self.mathcad.calculate():
            QMessageBox.warning(self, "错误", "Mathcad 计算失败。")
            return
        
        # 获取所有输出结果
        success_count = 0
        fail_count = 0
        
        for i, alias in enumerate(self.output_aliases):
            value = self.mathcad.get_real_output(alias)
            if value is not None:
                self.outputs_table.setItem(i, 2, QTableWidgetItem(f"{value:.6f}"))
                success_count += 1
            else:
                # 尝试获取字符串输出
                str_value = self.mathcad.get_string_output(alias)
                if str_value is not None:
                    self.outputs_table.setItem(i, 2, QTableWidgetItem(str_value))
                    success_count += 1
                else:
                    self.outputs_table.setItem(i, 2, QTableWidgetItem("错误"))
                    fail_count += 1
        
        # 显示统计信息
        status_msg = f"成功: {success_count}, 失败: {fail_count}"
        if hasattr(self, 'parent') and self.parent():
            if hasattr(self.parent(), 'statusBar'):
                self.parent().statusBar().showMessage(status_msg)
    
    def _calculate_and_refresh(self):
        """重新计算并刷新结果"""
        if not self.mathcad.worksheet:
            QMessageBox.warning(self, "错误", "请先连接 Mathcad 并打开模板。")
            return
        
        # 重新计算
        if not self.mathcad.calculate():
            QMessageBox.warning(self, "错误", "Mathcad 计算失败。")
            return
        
        # 刷新结果
        self._refresh_outputs()
    
    def set_mathcad(self, mathcad: MathcadInterface):
        """设置 Mathcad 接口"""
        self.mathcad = mathcad
        self._init_output_list()


class FileExportWorker(QThread):
    """后台线程：通过 subprocess 调用独立脚本导出数据（避免 COM 线程冲突）"""
    progress_msg = Signal(str)
    finished_success = Signal(list)  # 导出的文件列表
    finished_error = Signal(str)

    def __init__(self, model_path, output_dir):
        super().__init__()
        self.model_path = model_path
        self.output_dir = output_dir
        self.exported_files = []
        self.error_info = None
        self.success = False

    def run(self):
        import subprocess

        print("[Worker] run() started")

        # 获取脚本路径
        script_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "core", "sap2000_export_worker.py"
        )

        process = None
        try:
            # 启动子进程运行独立脚本
            process = subprocess.Popen(
                [sys.executable, "-u", script_path, self.model_path, self.output_dir],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )

            print("[Worker] Subprocess started")

            # 实时读取并处理输出
            while True:
                line = process.stdout.readline()
                if not line:
                    break
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                    msg_type = data.get("type")

                    if msg_type == "progress":
                        self.progress_msg.emit(data.get("msg", ""))
                    elif msg_type == "error":
                        self.error_info = data.get("msg", "")
                        print(f"[Worker] Got error: {self.error_info}")
                    elif msg_type == "success":
                        self.exported_files = data.get("files", [])
                        print(f"[Worker] Got success with files: {self.exported_files}")
                except json.JSONDecodeError:
                    self.progress_msg.emit(line)

            print("[Worker] Finished reading output")

            # 等待进程结束
            return_code = process.wait()
            print(f"[Worker] Process finished with return_code={return_code}")
            print(f"[Worker] exported_files={self.exported_files}")
            print(f"[Worker] error_info={self.error_info}")

            # 设置结果 - 如果收到了 success 消息并且有文件，就认为成功
            if self.exported_files and not self.error_info:
                self.success = True
                print("[Worker] Set success=True (has files, no error)")
            elif not self.error_info and return_code == 0:
                self.success = True
                print("[Worker] Set success=True (no error, return_code=0)")
            else:
                print(f"[Worker] success remains False")

        except Exception as e:
            self.error_info = f"启动导出脚本失败:\n\n{str(e)}"
            print(f"[Worker] Exception: {e}")
        finally:
            if process:
                try:
                    process.stdout.close()
                    process.stderr.close()
                except:
                    pass

            # 发送信号
            print(f"[Worker] Sending signal: success={self.success}, files={len(self.exported_files)} files")
            if self.success:
                self.finished_success.emit(self.exported_files)
                print("[Worker] finished_success signal emitted")
            else:
                self.finished_error.emit(self.error_info or "导出失败")
                print("[Worker] finished_error signal emitted")


class ExtractionWorker(QThread):
    progress_changed = Signal(int, int, str)
    finished_success = Signal(list, list, list)  # frame_forces, joint_reactions, joint_loads
    finished_error = Signal(str)

    def __init__(self, extractor, groups, types, sections, load_cases, coord_filter=None):
        super().__init__()
        self.extractor = extractor
        self.groups = groups
        self.types = types
        self.sections = sections
        self.load_cases = load_cases
        self.coord_filter = coord_filter or {}

    def run(self):
        try:
            total_groups = len(self.groups)
            self.progress_changed.emit(0, total_groups, "正在封装请求并由内存流缓存极速提取中...")

            # 如果启用了节点筛选
            filtered_joints = None
            print(f"coord_filter: {self.coord_filter}")  # 调试输出

            if self.coord_filter:
                mode = self.coord_filter.get('mode', 'coord')
                print(f"筛选模式: {mode}")  # 调试输出

                if mode == 'joints':
                    # 直接使用节点编号列表
                    filtered_joints = self.coord_filter.get('joints', [])
                    self.progress_changed.emit(0, total_groups, f"使用节点编号: {len(filtered_joints)} 个")
                    print(f"使用节点编号: {filtered_joints}")  # 调试输出

                elif mode == 'multi_points':
                    # 多点坐标筛选模式
                    points = self.coord_filter.get('points', [])
                    tolerance = self.coord_filter.get('tolerance', 0.1)
                    self.progress_changed.emit(0, total_groups, f"正在筛选 {len(points)} 个坐标点的节点...")
                    print(f"多点筛选: {points}, 容差: {tolerance}")  # 调试输出

                    all_joints = set()
                    for point in points:
                        # 构建筛选条件
                        conditions = []
                        if point.get('x') is not None:
                            conditions.append(('x', point['x'], tolerance))
                        if point.get('y') is not None:
                            conditions.append(('y', point['y'], tolerance))
                        if point.get('z') is not None:
                            conditions.append(('z', point['z'], tolerance))

                        if conditions:
                            joints = self.extractor.sap.get_joints_by_multi_axis(conditions)
                            all_joints.update(joints)

                    filtered_joints = list(all_joints)
                    self.progress_changed.emit(0, total_groups, f"找到 {len(filtered_joints)} 个节点")
                    print(f"找到节点: {len(filtered_joints)} 个")  # 调试输出

                elif mode == 'single_coord':
                    # 单坐标筛选模式
                    axis = self.coord_filter.get('axis')
                    value = self.coord_filter.get('value')
                    tolerance = self.coord_filter.get('tolerance', 0.1)
                    self.progress_changed.emit(0, total_groups, f"正在筛选 {axis.upper()}={value}±{tolerance} 的节点...")
                    print(f"单坐标筛选: axis={axis}, value={value}, tolerance={tolerance}")  # 调试输出

                    filtered_joints = self.extractor.sap.get_joints_by_single_coord(axis, value, tolerance)
                    self.progress_changed.emit(0, total_groups, f"找到 {len(filtered_joints)} 个节点")
                    print(f"找到节点: {filtered_joints[:10]}...")  # 调试输出

                elif mode == 'multi_axis':
                    # 多轴筛选模式
                    conditions = self.coord_filter.get('conditions', [])
                    self.progress_changed.emit(0, total_groups, f"正在按多坐标筛选节点...")
                    print(f"多轴筛选: {conditions}")  # 调试输出

                    filtered_joints = self.extractor.sap.get_joints_by_multi_axis(conditions)
                    self.progress_changed.emit(0, total_groups, f"找到 {len(filtered_joints)} 个节点")
                    print(f"找到节点: {filtered_joints[:10]}...")  # 调试输出

                elif mode == 'coord' and 'targets' in self.coord_filter:
                    # 根据坐标查找最近节点
                    targets = self.coord_filter['targets']
                    radius = self.coord_filter.get('radius', 0.1)

                    self.progress_changed.emit(0, total_groups, f"正在查找距离目标坐标最近的节点...")
                    print(f"查找坐标: {targets}, 半径: {radius}")  # 调试输出

                    filtered_joints = self.extractor.sap.find_nearest_joints_multi(
                        targets, radius, max_count_per_target=10
                    )
                    self.progress_changed.emit(0, total_groups, f"找到 {len(filtered_joints)} 个最近节点")
                    print(f"找到节点: {filtered_joints}")  # 调试输出

            # 构建 GroupSelection 列表
            from ezReport.core.sap2000_group_extractor import GroupSelection
            selections = []
            for gp in self.groups:
                selections.append(GroupSelection(group_name=gp, element_types=self.types, sections=self.sections))

            # 提取 Frame 内力和 Joint Reactions
            all_frame_forces, all_joint_reactions = self.extractor.extract_multiple_groups(
                selections, self.load_cases, filtered_joints
            )

            # 提取 Joint Loads (节点荷载)
            all_joint_loads = []
            if 'Joint' in self.types:
                self.progress_changed.emit(0, total_groups, "正在提取节点荷载...")
                all_joint_loads = self.extractor.extract_joint_loads(
                    selections, self.load_cases, filtered_joints
                )

            total_count = len(all_frame_forces) + len(all_joint_reactions) + len(all_joint_loads)
            self.progress_changed.emit(total_groups, total_groups, f"完成: {total_count} 条数据")
            self.finished_success.emit(all_frame_forces, all_joint_reactions, all_joint_loads)
        except Exception as e:
            import traceback
            self.finished_error.emit(f"{str(e)}\n{traceback.format_exc()}")
        finally:
            self.quit()


class AutoExportWorker(QThread):
    progress_msg = Signal(str)
    finished_success = Signal()
    finished_error = Signal(str)

    def __init__(self, output_dir):
        super().__init__()
        self.output_dir = output_dir

    def run(self):
        # 核心：自动导出时，必须清空可能遗留的持久化缓存，强制下一节去读最新的 CSV
        import os
        sqlite_file = os.path.join(self.output_dir, "ezReport_fast_cache.sqlite3")
        if os.path.exists(sqlite_file):
            try: os.remove(sqlite_file)
            except Exception as e: print("清理旧缓存失败:", e)

        exporter = SAP2000AutomatedExporter()
        try:
            success = exporter.auto_dump_all_caches(self.output_dir, callback=self.progress_msg.emit)
            if success:
                self.finished_success.emit()
            else:
                self.finished_error.emit("导出过程中遇到错误，请检查模型状态。")
        except Exception as e:
            self.finished_error.emit(str(e))
        finally:
            self.quit()


class DBLoaderWorker(QThread):
    """异步处理耗时的 CSV 到 SQLite 的加载与编译防卡死"""
    progress_msg = Signal(str)
    finished_success = Signal()
    finished_error = Signal(str)

    def __init__(self, parser):
        super().__init__()
        self.parser = parser

    def run(self):
        try:
            success = self.parser.connect(progress_callback=self.progress_msg.emit)
            if success:
                self.finished_success.emit()
            else:
                self.finished_error.emit("内部报错：构建高速读取结构失败！")
        except Exception as e:
            self.finished_error.emit(str(e))
        finally:
            self.quit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ezReport - SAP2000 to Mathcad Report Generator")
        self.setGeometry(100, 100, 1200, 800)

        self.project_info = ProjectInfo()
        self.sap_db: Optional[SAP2000CSVParser] = None
        self.mathcad = MathcadInterface()
        self.node_forces: List[NodeForce] = []
        self.frame_forces: List = []
        self.joint_forces: List = []
        self.joint_loads: List = []
        self.group_extractor: Optional[SAP2000GroupExtractor] = None

        self._init_ui()

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        self._create_project_tab()
        self._create_sap2000_tab()
        self._create_data_viewer_tab()
        self._create_mathcad_tab()
        self._create_report_tab()
        self._create_verification_tab()

        self.statusBar().showMessage("Ready")

    def _create_project_tab(self):
        project_tab = QWidget()
        layout = QVBoxLayout(project_tab)

        info_group = QGroupBox("项目信息 (Project Information)")
        info_layout = QFormLayout()

        self.project_name_edit = QLineEdit()
        self.project_code_edit = QLineEdit()
        self.location_edit = QLineEdit()
        self.designer_edit = QLineEdit()
        self.checker_edit = QLineEdit()
        self.approver_edit = QLineEdit()
        self.date_edit = QLineEdit()
        self.date_edit.setText(QDate.currentDate().toString("yyyy-MM-dd"))
        self.description_edit = QTextEdit()

        info_layout.addRow("项目名称:", self.project_name_edit)
        info_layout.addRow("项目编号:", self.project_code_edit)
        info_layout.addRow("工程地点:", self.location_edit)
        info_layout.addRow("设计人员:", self.designer_edit)
        info_layout.addRow("校核人员:", self.checker_edit)
        info_layout.addRow("审批人员:", self.approver_edit)
        info_layout.addRow("日 &nbsp;&nbsp;&nbsp;&nbsp;期:", self.date_edit)
        info_layout.addRow("备 &nbsp;&nbsp;&nbsp;&nbsp;注:", self.description_edit)

        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        file_group = QGroupBox("文件路径 (File Paths)")
        file_layout = QFormLayout()

        # SAP2000 模型文件路径
        self.sap_model_path_edit = QLineEdit()
        self.sap_model_browse_btn = QPushButton("浏览...")
        self.sap_model_browse_btn.clicked.connect(self._browse_sap_model_file)

        sap_model_layout = QHBoxLayout()
        sap_model_layout.addWidget(self.sap_model_path_edit)
        sap_model_layout.addWidget(self.sap_model_browse_btn)

        # SAP2000 导出数据文件夹路径
        self.sap_export_path_edit = QLineEdit()
        self.sap_export_browse_btn = QPushButton("浏览...")
        self.sap_export_browse_btn.clicked.connect(self._browse_sap_export_path)

        sap_export_layout = QHBoxLayout()
        sap_export_layout.addWidget(self.sap_export_path_edit)
        sap_export_layout.addWidget(self.sap_export_browse_btn)

        self.mathcad_template_edit = QLineEdit()
        self.mathcad_template_browse_btn = QPushButton("浏览...")
        self.mathcad_template_browse_btn.clicked.connect(self._browse_mathcad_template)

        mathcad_layout = QHBoxLayout()
        mathcad_layout.addWidget(self.mathcad_template_edit)
        mathcad_layout.addWidget(self.mathcad_template_browse_btn)

        self.output_path_edit = QLineEdit()
        self.output_browse_btn = QPushButton("浏览...")
        self.output_browse_btn.clicked.connect(self._browse_output_path)

        output_layout = QHBoxLayout()
        output_layout.addWidget(self.output_path_edit)
        output_layout.addWidget(self.output_browse_btn)

        file_layout.addRow("SAP2000 模型文件 (.sdb):", sap_model_layout)
        file_layout.addRow("导出数据文件夹 (CSV/TXT):", sap_export_layout)
        file_layout.addRow("Mathcad 模板:", mathcad_layout)
        file_layout.addRow("输出报告路径:", output_layout)

        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        layout.addStretch()
        self.tab_widget.addTab(project_tab, "项目信息")

    def _create_sap2000_tab(self):
        sap_tab = QWidget()
        layout = QVBoxLayout(sap_tab)

        # --- 从模型文件直接导出 ---
        file_export_group = QGroupBox("从模型文件直接导出 (全自动)")
        file_export_layout = QVBoxLayout()

        file_info = QLabel("在项目信息页选择 SAP2000 模型文件 (.sdb) 后，点击按钮自动导出数据。")
        file_info.setStyleSheet("color: #666;")
        file_export_layout.addWidget(file_info)

        file_btn_layout = QHBoxLayout()

        self.file_export_btn = QPushButton("🚀 从模型文件直接导出数据")
        self.file_export_btn.setStyleSheet("background-color: #2e7d32; color: white; font-size: 14px; padding: 10px;")
        self.file_export_btn.clicked.connect(self._export_from_model_file)

        file_btn_layout.addWidget(self.file_export_btn)
        file_btn_layout.addStretch()
        file_export_layout.addLayout(file_btn_layout)

        file_export_group.setLayout(file_export_layout)
        layout.addWidget(file_export_group)

        # --- 从已运行的 SAP2000 导出 ---
        attach_export_group = QGroupBox("从已运行的 SAP2000 导出")
        attach_export_layout = QVBoxLayout()

        attach_info = QLabel("如果 SAP2000 已手动打开模型，可以附加并导出。")
        attach_info.setStyleSheet("color: #666;")
        attach_export_layout.addWidget(attach_info)

        attach_btn_layout = QHBoxLayout()

        self.attach_export_btn = QPushButton("📤 附加到当前 SAP2000 并导出")
        self.attach_export_btn.clicked.connect(self._quick_export_sap_data)

        attach_btn_layout.addWidget(self.attach_export_btn)
        attach_btn_layout.addStretch()
        attach_export_layout.addLayout(attach_btn_layout)

        attach_export_group.setLayout(attach_export_layout)
        layout.addWidget(attach_export_group)

        # --- 数据导出区 ---
        conn_group = QGroupBox("数据加载")
        conn_layout = QHBoxLayout()

        self.sap_load_db_btn = QPushButton("📂 扫描解析 CSV 文件夹")
        self.sap_load_db_btn.setStyleSheet("background-color: #1976d2; color: white;")
        self.sap_load_db_btn.clicked.connect(self._load_sap2000_db)

        self.sap_status_label = QLabel("未载入")

        conn_layout.addWidget(self.sap_load_db_btn)
        conn_layout.addWidget(self.sap_status_label)
        conn_layout.addStretch()

        conn_group.setLayout(conn_layout)
        layout.addWidget(conn_group)

        # --- 选择器并排布局 ---
        selectors_layout = QHBoxLayout()

        # Group 选择器
        self.group_selector = GroupSelector()
        self.group_selector.selection_changed.connect(self._on_group_selection_changed)
        selectors_layout.addWidget(self.group_selector)

        # 截面与类型选择器垂直堆叠
        type_section_layout = QVBoxLayout()
        self.element_selector = ElementTypeSelector()
        self.element_selector.selection_changed.connect(self._on_element_selection_changed)
        type_section_layout.addWidget(self.element_selector)
        
        self.section_selector = SectionSelector()
        self.section_selector.selection_changed.connect(self._on_section_selection_changed)
        type_section_layout.addWidget(self.section_selector)
        selectors_layout.addLayout(type_section_layout)

        # 工况选择器
        self.load_case_selector = LoadCaseSelector()
        selectors_layout.addWidget(self.load_case_selector)

        # 坐标筛选器
        self.coord_filter = CoordinateFilterWidget()
        self.coord_filter.filter_changed.connect(self._on_coord_filter_changed)
        selectors_layout.addWidget(self.coord_filter)

        layout.addLayout(selectors_layout)

        # 进度显示
        self.progress_widget = ExtractionProgressWidget()
        layout.addWidget(self.progress_widget)

        # 提取按钮
        action_layout = QHBoxLayout()
        self.get_group_forces_btn = QPushButton("提取 Group 内力")
        self.get_group_forces_btn.clicked.connect(self._extract_group_forces)
        self.get_group_forces_btn.setEnabled(False)

        action_layout.addWidget(self.get_group_forces_btn)
        action_layout.addStretch()

        layout.addLayout(action_layout)

        self.tab_widget.addTab(sap_tab, "SAP2000 数据")

    def _create_mathcad_tab(self):
        mathcad_tab = QWidget()
        layout = QVBoxLayout(mathcad_tab)

        conn_group = QGroupBox("Mathcad 连接")
        conn_layout = QHBoxLayout()

        self.mathcad_connect_btn = QPushButton("连接 Mathcad")
        self.mathcad_connect_btn.clicked.connect(self._connect_mathcad)
        self.mathcad_disconnect_btn = QPushButton("断开连接")
        self.mathcad_disconnect_btn.clicked.connect(self._disconnect_mathcad)
        self.mathcad_disconnect_btn.setEnabled(False)

        self.mathcad_status_label = QLabel("未连接")

        conn_layout.addWidget(self.mathcad_connect_btn)
        conn_layout.addWidget(self.mathcad_disconnect_btn)
        conn_layout.addWidget(self.mathcad_status_label)
        conn_layout.addStretch()

        conn_group.setLayout(conn_layout)
        layout.addWidget(conn_group)

        inputs_group = QGroupBox("Mathcad 输入变量")
        inputs_layout = QVBoxLayout()

        self.mathcad_inputs_table = QTableWidget()
        self.mathcad_inputs_table.setColumnCount(2)
        self.mathcad_inputs_table.setHorizontalHeaderLabels(["变量别名", "值"])
        self.mathcad_inputs_table.horizontalHeader().setStretchLastSection(True)

        inputs_layout.addWidget(self.mathcad_inputs_table)
        inputs_group.setLayout(inputs_layout)
        layout.addWidget(inputs_group)

        outputs_group = QGroupBox("Mathcad 输出变量")
        outputs_layout = QVBoxLayout()

        self.mathcad_outputs_table = QTableWidget()
        self.mathcad_outputs_table.setColumnCount(2)
        self.mathcad_outputs_table.setHorizontalHeaderLabels(["变量别名", "值"])
        self.mathcad_outputs_table.horizontalHeader().setStretchLastSection(True)

        outputs_layout.addWidget(self.mathcad_outputs_table)
        outputs_group.setLayout(outputs_layout)
        layout.addWidget(outputs_group)

        action_layout = QHBoxLayout()
        self.update_mathcad_btn = QPushButton("更新 Mathcad")
        self.update_mathcad_btn.clicked.connect(self._update_mathcad)
        self.update_mathcad_btn.setEnabled(False)

        self.calculate_mathcad_btn = QPushButton("计算")
        self.calculate_mathcad_btn.clicked.connect(self._calculate_mathcad)
        self.calculate_mathcad_btn.setEnabled(False)

        action_layout.addWidget(self.update_mathcad_btn)
        action_layout.addWidget(self.calculate_mathcad_btn)
        action_layout.addStretch()

        layout.addLayout(action_layout)

        self.tab_widget.addTab(mathcad_tab, "Mathcad 设置")

    def _create_report_tab(self):
        report_tab = QWidget()
        layout = QVBoxLayout(report_tab)

        preview_group = QGroupBox("报告预览")
        preview_layout = QVBoxLayout()

        self.report_preview = QTextEdit()
        self.report_preview.setReadOnly(True)

        preview_layout.addWidget(self.report_preview)
        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group)

        action_layout = QHBoxLayout()
        self.generate_report_btn = QPushButton("生成报告")
        self.generate_report_btn.clicked.connect(self._generate_report)
        self.export_pdf_btn = QPushButton("导出 PDF")
        self.export_pdf_btn.clicked.connect(self._export_pdf)

        action_layout.addWidget(self.generate_report_btn)
        action_layout.addWidget(self.export_pdf_btn)
        action_layout.addStretch()

        layout.addLayout(action_layout)

        self.progress_bar = QProgressBar()

        layout.addWidget(self.progress_bar)

        self.tab_widget.addTab(report_tab, "生成报告")

    def _create_data_viewer_tab(self):
        """创建内力审查数据池"""
        self.data_viewer_tab = QWidget()
        layout = QVBoxLayout(self.data_viewer_tab)
        
        self.data_viewer = ForcesDataViewer(self)
        layout.addWidget(self.data_viewer)
        
        self.tab_widget.addTab(self.data_viewer_tab, "洗牌与审查站")

    def _create_verification_tab(self):
        """创建快速结果校核标签页"""
        verification_tab = QWidget()
        layout = QVBoxLayout(verification_tab)
        
        # 创建快速校核面板
        self.verification_panel = QuickVerificationPanel(self.mathcad, self)
        layout.addWidget(self.verification_panel)
        
        self.tab_widget.addTab(verification_tab, "快速校核")

    def _browse_sap_model_file(self):
        """浏览选择 SAP2000 模型文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择 SAP2000 模型文件", "", "SAP2000 Files (*.sdb *.sbk *.s2k);;All Files (*)"
        )
        if file_path:
            self.sap_model_path_edit.setText(file_path)
            self.project_info.sap2000_model_path = file_path

    def _browse_sap_export_path(self):
        """浏览选择 SAP2000 导出数据文件夹"""
        dir_path = QFileDialog.getExistingDirectory(self, "选择存放 SAP2000 导出 CSV 的文件夹")
        if dir_path:
            self.sap_export_path_edit.setText(dir_path)
            self.project_info.sap2000_export_path = dir_path

    def _browse_sap_model(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择存放 SAP2000 导出 CSV 的文件夹")
        if dir_path:
            self.sap_export_path_edit.setText(dir_path)
            self.project_info.sap2000_export_path = dir_path

    def _browse_mathcad_template(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择 Mathcad 模板文件", "", "Mathcad Files (*.mcdx *.mcd);;All Files (*)"
        )
        if file_path:
            self.mathcad_template_edit.setText(file_path)
            self.project_info.mathcad_template_path = file_path

    def _browse_output_path(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if dir_path:
            self.output_path_edit.setText(dir_path)
            self.project_info.output_report_path = dir_path

    def _quick_export_sap_data(self):
        """快速导出：直接附加到已运行的 SAP2000 并导出数据"""
        # 先尝试获取当前打开的模型路径
        model_path = self.sap_model_path_edit.text()

        if model_path and os.path.exists(model_path):
            # 使用模型文件夹中的 extraction results
            model_dir = os.path.dirname(model_path)
            model_name = os.path.splitext(os.path.basename(model_path))[0]
            output_dir = os.path.join(model_dir, f"{model_name} - extraction results")
        else:
            # 如果没有设置模型路径，使用默认位置
            import pathlib
            output_dir = os.path.join(pathlib.Path.home(), "Desktop", "ezReport_caches")

        # 清空或创建文件夹
        if os.path.exists(output_dir):
            for f in os.listdir(output_dir):
                try:
                    os.remove(os.path.join(output_dir, f))
                except:
                    pass
        else:
            os.makedirs(output_dir, exist_ok=True)

        # 更新 UI 显示的路径
        self.sap_export_path_edit.setText(output_dir)
        self.project_info.sap2000_export_path = output_dir

        # 禁用按钮
        self.attach_export_btn.setEnabled(False)
        self.attach_export_btn.setText("正在导出...")

        # 创建进度对话框
        self.export_progress_dialog = ExportProgressDialog(self)
        self.export_progress_dialog.set_title("正在从 SAP2000 导出数据...")
        self.export_progress_dialog.show()

        # 使用后台线程
        self.quick_export_worker = AutoExportWorker(output_dir)
        self.quick_export_worker.progress_msg.connect(self._on_export_progress)
        self.quick_export_worker.finished_success.connect(self._on_quick_export_success)
        self.quick_export_worker.finished_error.connect(self._on_quick_export_error)
        self.quick_export_worker.start()

    def _export_from_model_file(self):
        """从模型文件直接导出：自动启动 SAP2000、打开模型、导出数据"""
        import pathlib

        # 检查模型路径
        model_path = self.sap_model_path_edit.text()
        if not model_path:
            QMessageBox.warning(self, "错误", "请先在项目信息页选择 SAP2000 模型文件 (.sdb)。")
            return

        if not os.path.exists(model_path):
            QMessageBox.warning(self, "错误", f"模型文件不存在:\n{model_path}")
            return

        # 在模型文件夹中创建 extraction results 文件夹
        model_dir = os.path.dirname(model_path)
        model_name = os.path.splitext(os.path.basename(model_path))[0]
        output_dir = os.path.join(model_dir, f"{model_name} - extraction results")

        # 如果文件夹已存在，清空旧文件
        if os.path.exists(output_dir):
            import shutil
            for f in os.listdir(output_dir):
                try:
                    os.remove(os.path.join(output_dir, f))
                except:
                    pass
        else:
            os.makedirs(output_dir, exist_ok=True)

        # 更新 UI 显示的路径
        self.sap_export_path_edit.setText(output_dir)
        self.project_info.sap2000_export_path = output_dir

        # 禁用按钮
        self.file_export_btn.setEnabled(False)
        self.file_export_btn.setText("正在导出...")

        # 创建进度对话框
        self.export_progress_dialog = ExportProgressDialog(self)
        self.export_progress_dialog.show()

        # 使用后台线程
        self.file_export_worker = FileExportWorker(model_path, output_dir)
        self.file_export_worker.progress_msg.connect(self._on_export_progress)
        self.file_export_worker.finished_success.connect(self._on_file_export_success)
        self.file_export_worker.finished_error.connect(self._on_file_export_error)
        # 线程结束时也检查结果
        self.file_export_worker.finished.connect(self._on_worker_finished)
        self.file_export_worker.start()

    def _on_worker_finished(self):
        """线程结束时的回调"""
        print("=== Worker thread finished ===")
        # 使用 QTimer 确保在主线程中执行
        QTimer.singleShot(100, self._check_worker_result)

    def _check_worker_result(self):
        """检查 Worker 结果并处理"""
        print("=== Checking worker result ===")
        if hasattr(self, 'file_export_worker') and self.file_export_worker:
            worker = self.file_export_worker
            print(f"Worker success: {worker.success}, files: {worker.exported_files}")

            # 如果按钮还没恢复，说明信号没有触发
            if not self.file_export_btn.isEnabled():
                print("=== Button not restored, manually handling result ===")
                if worker.success:
                    self._on_file_export_success(worker.exported_files)
                else:
                    self._on_file_export_error(worker.error_info or "导出失败")

    def _on_export_progress(self, msg: str):
        """更新导出进度"""
        if hasattr(self, 'export_progress_dialog') and self.export_progress_dialog:
            self.export_progress_dialog.update_progress(msg)
        self.statusBar().showMessage(msg)

    def _on_file_export_success(self, exported_files):
        """从模型文件导出成功"""
        print("=== _on_file_export_success CALLED ===")
        try:
            # 关闭进度对话框
            if hasattr(self, 'export_progress_dialog') and self.export_progress_dialog:
                print("Closing progress dialog...")
                self.export_progress_dialog.close()
                self.export_progress_dialog = None
                print("Progress dialog closed")

            # 恢复按钮
            print("Restoring button...")
            self.file_export_btn.setEnabled(True)
            self.file_export_btn.setText("🚀 从模型文件直接导出数据")
            print("Button restored")

            output_dir = self.sap_export_path_edit.text()
            files_info = "\n".join([f"• {f}" for f in exported_files]) if exported_files else "数据文件已生成"

            print("Showing success message box...")
            QMessageBox.information(self, "导出成功",
                f"数据已成功导出到:\n{output_dir}\n\n"
                f"导出文件:\n{files_info}\n\n"
                f"点击\"扫描解析 CSV 文件夹\"加载数据。")
            print("Message box closed")
            self.statusBar().showMessage("数据导出完成！")

        except Exception as e:
            print(f"=== EXCEPTION in _on_file_export_success: {e} ===")
            import traceback
            traceback.print_exc()
            # 即使出错也要恢复按钮
            self.file_export_btn.setEnabled(True)
            self.file_export_btn.setText("🚀 从模型文件直接导出数据")

    def _on_file_export_error(self, err_msg):
        """从模型文件导出失败"""
        print("=== _on_file_export_error CALLED ===")
        try:
            # 关闭进度对话框
            if hasattr(self, 'export_progress_dialog') and self.export_progress_dialog:
                self.export_progress_dialog.close()
                self.export_progress_dialog = None

            # 恢复按钮
            self.file_export_btn.setEnabled(True)
            self.file_export_btn.setText("🚀 从模型文件直接导出数据")

            QMessageBox.warning(self, "导出失败", f"导出数据失败:\n\n{err_msg}")
            self.statusBar().showMessage("导出失败")

        except Exception as e:
            print(f"=== EXCEPTION in _on_file_export_error: {e} ===")
            self.file_export_btn.setEnabled(True)
            self.file_export_btn.setText("🚀 从模型文件直接导出数据")

        # 关闭进度对话框
        if hasattr(self, 'export_progress_dialog') and self.export_progress_dialog:
            self.export_progress_dialog.close()
            self.export_progress_dialog = None

        # 恢复按钮
        self.file_export_btn.setEnabled(True)
        self.file_export_btn.setText("🚀 从模型文件直接导出数据")

        QMessageBox.warning(self, "导出失败", f"导出数据失败:\n\n{err_msg}")
        self.statusBar().showMessage("导出失败")

    def _on_quick_export_success(self):
        """快速导出成功"""
        # 关闭进度对话框
        if hasattr(self, 'export_progress_dialog') and self.export_progress_dialog:
            self.export_progress_dialog.close()
            self.export_progress_dialog = None

        self.attach_export_btn.setEnabled(True)
        self.attach_export_btn.setText("📤 附加到当前 SAP2000 并导出")
        output_dir = self.sap_export_path_edit.text()
        QMessageBox.information(self, "导出成功",
            f"数据已成功导出到:\n{output_dir}\n\n"
            f"包含文件:\n"
            f"• Group Assignments.csv\n"
            f"• Frame Section Assignments.csv\n"
            f"• Element Forces - Frames.csv\n"
            f"• Joint Reactions.csv\n"
            f"• Joint Load Assignments.csv (节点荷载)\n"
            f"• Connectivity.csv (Frame端点关系)\n"
            f"• Joint Coordinates.csv (节点坐标)\n\n"
            f"点击\"扫描解析 CSV 文件夹\"加载数据。")
        self.statusBar().showMessage("数据导出完成！")

    def _on_quick_export_error(self, err_msg):
        """快速导出失败"""
        # 关闭进度对话框
        if hasattr(self, 'export_progress_dialog') and self.export_progress_dialog:
            self.export_progress_dialog.close()
            self.export_progress_dialog = None

        self.attach_export_btn.setEnabled(True)
        self.attach_export_btn.setText("📤 附加到当前 SAP2000 并导出")
        QMessageBox.warning(self, "导出失败",
            f"无法导出数据。\n\n"
            f"请确保:\n"
            f"1. SAP2000 已启动并打开了模型\n"
            f"2. 模型已运行分析\n\n"
            f"错误信息:\n{err_msg}")
        self.statusBar().showMessage("导出失败")
        
    def _load_sap2000_db(self):
        """Scan and load CSV/TXT directory (async to prevent UI freeze)"""
        model_path = self.sap_export_path_edit.text()
        if not model_path or not os.path.isdir(model_path):
            QMessageBox.warning(self, "Path Error", "Please specify a folder with SAP2000 exported files!")
            return

        # 清理旧缓存，确保重新读取最新的 CSV
        cache_file = os.path.join(model_path, "ezReport_fast_cache.sqlite3")
        if os.path.exists(cache_file):
            try:
                os.remove(cache_file)
                print(f"已删除旧缓存: {cache_file}")
            except Exception as e:
                print(f"删除缓存失败: {e}")

        print(f"Async loading CSV folder: {model_path}")
        self.statusBar().showMessage("Starting core transcription...")
        self.sap_load_db_btn.setEnabled(False)
        self.get_group_forces_btn.setEnabled(False)
        self.sap_status_label.setText("Waking up transcription process...")

        self.sap_db = SAP2000CSVParser(model_path)

        self.loader_worker = DBLoaderWorker(self.sap_db)
        self.loader_worker.progress_msg.connect(lambda msg: self.sap_status_label.setText(msg))
        self.loader_worker.progress_msg.connect(lambda msg: self.statusBar().showMessage(msg))
        self.loader_worker.finished_success.connect(self._on_db_load_success)
        self.loader_worker.finished_error.connect(self._on_db_load_error)
        self.loader_worker.start()


    def _on_db_load_success(self):
        """当后台 QThread 彻底将 CSV 全部吃完并吐出索引树后的UI交接"""
        self.sap_load_db_btn.setEnabled(True)
        
        try:
            self.group_extractor = SAP2000GroupExtractor(self.sap_db)
            groups = self.group_extractor.get_all_groups()
            print(f"抓取到 {len(groups)} 个 Group")
            self.group_selector.set_groups(groups)
            
            if groups:
                test_group = groups[0]
                sections = self.group_extractor.get_sections_in_group(test_group)
                self.section_selector.set_sections(sections)
                
            cases = self.sap_db.get_all_load_cases()
            self.load_case_selector.set_load_cases(cases)
            
            self.sap_status_label.setText("持久数据库：已载入且就绪")
            self.get_group_forces_btn.setEnabled(True)
            self.statusBar().showMessage(f"转录及索引建成！已映射 {len(groups)} 个分组。秒提速开启。")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"界面数据填充时发生错误: {str(e)}")
            self.sap_status_label.setText("数据装填异常")

    def _on_db_load_error(self, err_msg):
        self.sap_load_db_btn.setEnabled(True)
        self.get_group_forces_btn.setEnabled(False)
        self.sap_status_label.setText("转录失败")
        QMessageBox.warning(self, "预读失败", f"内部流转换引擎卡死：\n{err_msg}\n请确认目录中确实存放了 SAP2000 导出的核心文件。")
            
        self._update_extract_button_state()

    def _extract_node_forces(self):
        """提取固定荷载工况的节点力"""
        if not self.sap_db:
            QMessageBox.warning(self, "错误", "请先载入 SAP2000 数据库。")
            return
        
        self.statusBar().showMessage("正在提取节点力...")
        
        try:
            load_cases = self.load_case_selector.get_selected_cases()
            if not load_cases:
                QMessageBox.warning(self, "错误", "请在此页选择至少一个提取工况。")
                return
            
            # 从全局获取所有联合反力 (如果必要可以传入特定点)
            # 或者如果是要拿所有节点的力，我们可以先用 "ALL" 分组获取 Joint 然后取反应
            all_objs = self.sap_db.get_objects_in_group("ALL")
            if not all_objs.get('Joint'):
                QMessageBox.warning(self, "错误", "模型中没有读取到任何节点。")
                return
            
            self.node_forces = self.sap_db.get_joint_forces(all_objs['Joint'], load_cases)
            self.statusBar().showMessage(f"已提取 {len(self.node_forces)} 条节点力数据")
            self._update_report_preview()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"提取节点力时出错: {str(e)}")
            self.statusBar().showMessage("提取节点力失败")

    def _on_group_selection_changed(self):
        """Group 选择变化"""
        selected_groups = self.group_selector.get_selected_groups()
        
        if selected_groups and self.sap_db:
            self.group_extractor = SAP2000GroupExtractor(self.sap_db)
            
            if selected_groups:
                test_group = selected_groups[0]
                sections = self.group_extractor.get_sections_in_group(test_group)
                self.section_selector.set_sections(sections)
        
        self._update_extract_button_state()

    def _on_element_selection_changed(self):
        """单元类型选择变化"""
        selected_types = self.element_selector.get_selected_types()
        
        if 'Frame' not in selected_types:
            self.section_selector.setEnabled(False)
        else:
            self.section_selector.setEnabled(True)
        
        self._update_extract_button_state()

    def _on_section_selection_changed(self):
        """截面选择变化"""
        self._update_extract_button_state()

    def _on_coord_filter_changed(self):
        """坐标筛选变化"""
        self._update_extract_button_state()

    def _update_extract_button_state(self):
        """更新提取按钮状态"""
        selected_groups = self.group_selector.get_selected_groups()
        selected_types = self.element_selector.get_selected_types()
        
        if selected_groups and selected_types:
            self.get_group_forces_btn.setEnabled(True)
        else:
            self.get_group_forces_btn.setEnabled(False)

    def _extract_group_forces(self):
        """提取 Group 内力（使用异步 QThread 避免阻塞界面）"""
        if not self.sap_db:
            QMessageBox.warning(self, "错误", "请先载入 SAP2000 数据库。")
            return
        
        selected_groups = self.group_selector.get_selected_groups()
        load_cases = self.load_case_selector.get_selected_cases()
        
        if not selected_groups:
            QMessageBox.warning(self, "错误", "请选择至少一个 Group。")
            return
            
        if not load_cases:
            QMessageBox.warning(self, "错误", "请选择至少一个提取工况 (Load Case)。")
            return
        
        selected_types = self.element_selector.get_selected_types()
        if not selected_types:
            QMessageBox.warning(self, "错误", "请至少选择一种单元类型。")
            return
        
        selected_sections = []
        if 'Frame' in selected_types:
            selected_sections = self.section_selector.get_selected_sections()

        # 获取坐标筛选参数
        coord_filter_params = self.coord_filter.get_filter_params()
        print(f"坐标筛选参数: {coord_filter_params}")  # 调试输出

        self.statusBar().showMessage("正在提取 Group 内力...")
        self.progress_widget.set_status("正在提取...")
        self.progress_widget.set_progress(0)

        try:
            if self.sap_db:
                self.group_extractor = SAP2000GroupExtractor(self.sap_db)

            # 使用后台线程进行提取
            self.worker = ExtractionWorker(
                self.group_extractor,
                selected_groups,
                selected_types,
                selected_sections,
                load_cases,
                coord_filter_params
            )
            self.worker.progress_changed.connect(
                lambda i, total, msg: (
                    self.progress_widget.set_progress(i, total), 
                    self.progress_widget.set_status(msg)
                )
            )
            self.worker.finished_success.connect(self._on_extract_success)
            self.worker.finished_error.connect(self._on_extract_error)
            
            self.get_group_forces_btn.setEnabled(False)
            self.worker.start()
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"提取 Group 内力前置准备出错: {str(e)}")
            self.statusBar().showMessage("提取 Group 内力失败")
            self.progress_widget.set_status("提取失败")

    def _on_extract_success(self, frame_forces, joint_reactions, joint_loads):
        self.frame_forces = frame_forces
        self.node_forces = joint_reactions
        self.joint_loads = joint_loads

        # 调试信息
        print(f"提取完成: Frame内力={len(frame_forces)}条, Joint反力={len(joint_reactions)}条, Joint荷载={len(joint_loads)}条")

        # 根据选择的类型决定显示哪种数据
        selected_types = self.element_selector.get_selected_types()

        if 'Joint' in selected_types:
            # Joint荷载模式
            self.data_viewer.load_joint_loads(self.joint_loads)
            msg_detail = f"共提取了 {len(joint_loads)} 条节点荷载数据"
        else:
            # Frame内力模式（默认）
            self.data_viewer.load_forces(self.frame_forces)
            msg_detail = f"共提取了 {len(frame_forces)} 条杆件内力数据"

        # 跳转到 洗牌与审查站 tab
        for i in range(self.tab_widget.count()):
            if self.tab_widget.tabText(i) == "洗牌与审查站":
                self.tab_widget.setCurrentIndex(i)
                break

        QMessageBox.information(self, "完成",
                              f"提取完成！\n{msg_detail}\n已自动跳转至数据清洗站。")
        self.progress_widget.set_progress(100)

        self._update_report_preview()
        self.get_group_forces_btn.setEnabled(True)

    def _on_extract_error(self, error_msg):
        QMessageBox.warning(self, "错误", f"提取后台任务出错: {error_msg}")
        self.statusBar().showMessage("提取 Group 内力失败")
        self.progress_widget.set_status("提取失败")
        self.get_group_forces_btn.setEnabled(True)

    def _connect_mathcad(self):
        if self.mathcad.connect(visible=False):
            self.mathcad_status_label.setText("已连接")
            self.mathcad_connect_btn.setEnabled(False)
            self.mathcad_disconnect_btn.setEnabled(True)
            self.update_mathcad_btn.setEnabled(True)
            self.calculate_mathcad_btn.setEnabled(True)
            self.statusBar().showMessage("Mathcad 已连接")

            template_path = self.mathcad_template_edit.text()
            if template_path:
                self.mathcad.open_worksheet(template_path)
                self._load_mathcad_io()
                
                # 更新快速校核面板
                self.verification_panel.set_mathcad(self.mathcad)
        else:
            QMessageBox.warning(self, "连接失败", "无法连接到 Mathcad，请确保 Mathcad Prime 已安装。")

    def _disconnect_mathcad(self):
        self.mathcad.close()
        self.mathcad.quit()
        self.mathcad_status_label.setText("未连接")
        self.mathcad_connect_btn.setEnabled(True)
        self.mathcad_disconnect_btn.setEnabled(False)
        self.update_mathcad_btn.setEnabled(False)
        self.calculate_mathcad_btn.setEnabled(False)
        self.statusBar().showMessage("Mathcad 已断开")

    def _load_mathcad_io(self):
        inputs = self.mathcad.get_inputs()
        outputs = self.mathcad.get_outputs()

        self.mathcad_inputs_table.setRowCount(len(inputs))
        self.input_aliases = []
        for i, inp in enumerate(inputs):
            self.mathcad_inputs_table.setItem(i, 0, QTableWidgetItem(inp))
            self.mathcad_inputs_table.setItem(i, 1, QTableWidgetItem(""))
            self.input_aliases.append(inp)

        self.mathcad_outputs_table.setRowCount(len(outputs))
        for i, out in enumerate(outputs):
            self.mathcad_outputs_table.setItem(i, 0, QTableWidgetItem(out))
            self.mathcad_outputs_table.setItem(i, 1, QTableWidgetItem(""))

    def _update_mathcad(self):
        if not self.mathcad.worksheet:
            QMessageBox.warning(self, "错误", "请先打开 Mathcad 模板。")
            return

        for i in range(self.mathcad_inputs_table.rowCount()):
            alias = self.mathcad_inputs_table.item(i, 0).text()
            value_str = self.mathcad_inputs_table.item(i, 1).text()
            if value_str:
                try:
                    value = float(value_str)
                    self.mathcad.set_real_input(alias, value)
                except ValueError:
                    self.mathcad.set_string_input(alias, value_str)

        self.mathcad.save()
        QMessageBox.information(self, "成功", "Mathcad 输入已更新。")

    def _calculate_mathcad(self):
        if self.mathcad.calculate():
            for i in range(self.mathcad_outputs_table.rowCount()):
                alias = self.mathcad_outputs_table.item(i, 0).text()
                value = self.mathcad.get_real_output(alias)
                if value is not None:
                    self.mathcad_outputs_table.setItem(i, 1, QTableWidgetItem(str(value)))
            QMessageBox.information(self, "成功", "Mathcad 计算完成。")
        else:
            QMessageBox.warning(self, "错误", "Mathcad 计算失败。")

    def _update_report_preview(self):
        preview_text = "=" * 60 + "\n"
        preview_text += "内力报告\n"
        preview_text += "=" * 60 + "\n\n"

        if self.frame_forces:
            preview_text += "Frame 内力:\n"
            preview_text += "-" * 60 + "\n"
            for force in self.frame_forces[:20]:
                preview_text += f"杆件: {force.element_label} (ID: {force.element_id})\n"
                preview_text += f"  截面: {force.section_name}\n"
                preview_text += f"  荷载工况: {force.load_case}\n"
                preview_text += f"  轴力: {force.axial:.4f} kN\n"
                preview_text += f"  剪力2: {force.shear2:.4f} kN\n"
                preview_text += f"  剪力3: {force.shear3:.4f} kN\n"
                preview_text += f"  扭矩: {force.torsion:.4f} kN·m\n"
                preview_text += f"  弯矩2: {force.moment2:.4f} kN·m\n"
                preview_text += f"  弯矩3: {force.moment3:.4f} kN·m\n"
                preview_text += "-" * 40 + "\n"
            if len(self.frame_forces) > 20:
                preview_text += f"  ... (共 {len(self.frame_forces)} 条)\n"
            preview_text += "\n"

        if self.joint_forces:
            preview_text += "Joint 反力:\n"
            preview_text += "-" * 60 + "\n"
            for force in self.joint_forces[:20]:
                preview_text += f"节点: {force.node_label} (ID: {force.node_id})\n"
                preview_text += f"  荷载工况: {force.load_case}\n"
                preview_text += f"  Fx = {force.fx:.4f} kN\n"
                preview_text += f"  Fy = {force.fy:.4f} kN\n"
                preview_text += f"  Fz = {force.fz:.4f} kN\n"
                preview_text += f"  Mx = {force.mx:.4f} kN·m\n"
                preview_text += f"  My = {force.my:.4f} kN·m\n"
                preview_text += f"  Mz = {force.mz:.4f} kN·m\n"
                preview_text += "-" * 40 + "\n"
            if len(self.joint_forces) > 20:
                preview_text += f"  ... (共 {len(self.joint_forces)} 条)\n"
            preview_text += "\n"

        if self.joint_loads:
            preview_text += "Joint 荷载:\n"
            preview_text += "-" * 60 + "\n"
            for load in self.joint_loads[:20]:
                preview_text += f"节点: {load.joint}\n"
                preview_text += f"  荷载工况: {load.load_case}\n"
                preview_text += f"  坐标系: {load.coord_sys}\n"
                preview_text += f"  Fx = {load.fx:.4f} kN\n"
                preview_text += f"  Fy = {load.fy:.4f} kN\n"
                preview_text += f"  Fz = {load.fz:.4f} kN\n"
                preview_text += f"  Mx = {load.mx:.4f} kN·m\n"
                preview_text += f"  My = {load.my:.4f} kN·m\n"
                preview_text += f"  Mz = {load.mz:.4f} kN·m\n"
                preview_text += "-" * 40 + "\n"
            if len(self.joint_loads) > 20:
                preview_text += f"  ... (共 {len(self.joint_loads)} 条)\n"
            preview_text += "\n"

        if not self.frame_forces and not self.joint_forces and not self.node_forces and not self.joint_loads:
            preview_text += "暂无内力数据，请先提取。\n"

        self.report_preview.setText(preview_text)

    def _generate_report(self):
        self._collect_project_info()
        self._update_report_preview()
        self.progress_bar.setValue(100)
        self.statusBar().showMessage("报告已生成")
        QMessageBox.information(self, "成功", "报告已生成。")

    def _export_pdf(self):
        self._collect_project_info()
        if not self.mathcad.worksheet:
            QMessageBox.warning(self, "错误", "请先连接 Mathcad 并更新数据。")
            return

        output_dir = self.output_path_edit.text()
        if not output_dir:
            QMessageBox.warning(self, "错误", "请选择输出路径。")
            return

        project_name = self.project_name_edit.text() or "report"
        pdf_path = f"{output_dir}/{project_name}.pdf"

        if self.mathcad.save_as_pdf(pdf_path):
            QMessageBox.information(self, "成功", f"PDF 已导出到:\n{pdf_path}")
        else:
            QMessageBox.warning(self, "错误", "导出 PDF 失败。")

    def _collect_project_info(self):
        self.project_info.project_name = self.project_name_edit.text()
        self.project_info.project_code = self.project_code_edit.text()
        self.project_info.location = self.location_edit.text()
        self.project_info.designer = self.designer_edit.text()
        self.project_info.checker = self.checker_edit.text()
        self.project_info.approver = self.approver_edit.text()
        self.project_info.date = self.date_edit.text()
        self.project_info.description = self.description_edit.toPlainText()
        self.project_info.sap2000_model_path = self.sap_model_path_edit.text()
        self.project_info.sap2000_export_path = self.sap_export_path_edit.text()
        self.project_info.mathcad_template_path = self.mathcad_template_edit.text()
        self.project_info.output_report_path = self.output_path_edit.text()

    def closeEvent(self, event):
        # 退出时断开连接
        if self.sap_db:
            self.sap_db.disconnect()
        self.mathcad.close()
        self.mathcad.quit()
        event.accept()
