import sys
import os
import json
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QTabWidget, QLabel, QLineEdit,
                               QPushButton, QFileDialog, QMessageBox, QGroupBox,
                               QFormLayout, QComboBox, QTextEdit,
                               QProgressBar, QTableWidget, QTableWidgetItem,
                               QHeaderView, QStyledItemDelegate, QStyleOptionViewItem,
                               QDialog)
from PySide6.QtCore import Qt, QThread, Signal, QDate, QTimer
from PySide6.QtGui import QFont, QIcon, QAction
from typing import Optional, List

from ezReport.core.sap2000_csv_parser import SAP2000CSVParser
from ezReport.models.data_types import FrameForce, NodeForce
from ezReport.core.sap2000_exporter import SAP2000AutomatedExporter
from ezReport.core.mathcad_interface import MathcadInterface
from ezReport.core.sap2000_group_extractor import SAP2000GroupExtractor, GroupSelection
from ezReport.core.logging_config import get_logger
from ezReport.models.project_info import ProjectInfo

logger = get_logger(__name__)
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
        logger.debug("[Worker] run() started")
        frozen = getattr(sys, 'frozen', False)

        if frozen:
            # PyInstaller 打包模式：spawn exe 自身作为子进程执行导出
            # 避免 COM 与 Qt 主线程冲突
            self._run_subprocess_frozen()
        else:
            # 开发模式：通过 subprocess 启动独立脚本，避免 COM 线程冲突
            self._run_subprocess()

    def _run_subprocess(self):
        """开发模式下通过 subprocess 启动独立脚本"""
        import subprocess
        import threading
        import queue

        script_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "core", "sap2000_export_worker.py"
        )

        process = None
        kill_timer = None
        PROCESS_TIMEOUT = 600  # 子进程总体超时 10 分钟

        try:
            process = subprocess.Popen(
                [sys.executable, "-u", script_path, self.model_path, self.output_dir],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )

            logger.debug("[Worker] Subprocess started")

            # 超时强制杀死子进程，防止 COM 调用卡死导致永久挂起
            def _kill_process():
                if process.poll() is None:
                    logger.error("[Worker] Subprocess timed out, killing...")
                    try:
                        process.kill()
                    except:
                        pass

            kill_timer = threading.Timer(PROCESS_TIMEOUT, _kill_process)
            kill_timer.start()

            # 用独立线程读取 stdout，防止 readline 阻塞主逻辑
            line_queue = queue.Queue()

            def _read_stdout():
                try:
                    for line in iter(process.stdout.readline, ''):
                        line_queue.put(line)
                finally:
                    line_queue.put(None)  # 哨兵，表示读取结束

            reader_thread = threading.Thread(target=_read_stdout, daemon=True)
            reader_thread.start()

            while True:
                try:
                    line = line_queue.get(timeout=1)
                except queue.Empty:
                    # 定期检查进程是否还活着
                    if process.poll() is not None:
                        break
                    continue

                if line is None:
                    break
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                    self._handle_worker_message(data)
                except json.JSONDecodeError:
                    self.progress_msg.emit(line)

            logger.debug("[Worker] Finished reading output")
            return_code = process.wait(timeout=10)
            self._finalize_result(return_code)

        except subprocess.TimeoutExpired:
            logger.error("[Worker] Process wait timed out")
            self.error_info = "导出进程响应超时，已强制终止"
        except Exception as e:
            self.error_info = f"启动导出脚本失败:\n\n{str(e)}"
            logger.debug("[Worker] Exception: %s", e)
        finally:
            if kill_timer:
                kill_timer.cancel()
            if process:
                try:
                    if process.poll() is None:
                        process.kill()
                        process.wait(timeout=5)
                except:
                    pass
                try:
                    process.stdout.close()
                    process.stderr.close()
                except:
                    pass
            self._emit_signals()

    def _run_subprocess_frozen(self):
        """打包模式下：spawn exe 自身作为子进程执行导出

        通过 sys.executable（exe 自身） + --export-worker 参数启动独立子进程，
        实现和开发模式相同的进程隔离效果，彻底避免 COM 与 Qt 线程冲突。
        """
        import subprocess
        import threading

        process = None
        kill_timer = None
        PROCESS_TIMEOUT = 600  # 子进程总体超时 10 分钟

        try:
            cmd = [sys.executable, "--export-worker", self.model_path, self.output_dir]
            logger.debug("[Worker] Spawning frozen subprocess: %s", cmd)

            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )

            logger.debug("[Worker] Frozen subprocess started, pid=%s", process.pid)

            def _kill_process():
                if process.poll() is None:
                    logger.error("[Worker] Frozen subprocess timed out, killing...")
                    try:
                        process.kill()
                    except:
                        pass

            kill_timer = threading.Timer(PROCESS_TIMEOUT, _kill_process)
            kill_timer.start()

            import queue
            line_queue = queue.Queue()

            def _read_stdout():
                try:
                    for line in iter(process.stdout.readline, ''):
                        line_queue.put(line)
                finally:
                    line_queue.put(None)

            reader_thread = threading.Thread(target=_read_stdout, daemon=True)
            reader_thread.start()

            while True:
                try:
                    line = line_queue.get(timeout=1)
                except queue.Empty:
                    if process.poll() is not None:
                        break
                    continue

                if line is None:
                    break
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                    self._handle_worker_message(data)
                except json.JSONDecodeError:
                    self.progress_msg.emit(line)

            return_code = process.wait(timeout=10)
            self._finalize_result(return_code)

        except subprocess.TimeoutExpired:
            logger.error("[Worker] Frozen subprocess wait timed out")
            self.error_info = "导出进程响应超时，已强制终止"
        except Exception as e:
            self.error_info = f"启动导出进程失败:\n\n{str(e)}"
            logger.debug("[Worker] Frozen subprocess exception: %s", e)
        finally:
            if kill_timer:
                kill_timer.cancel()
            if process:
                try:
                    if process.poll() is None:
                        process.kill()
                        process.wait(timeout=5)
                except:
                    pass
                try:
                    process.stdout.close()
                    process.stderr.close()
                except:
                    pass
            self._emit_signals()

    def _handle_worker_message(self, data):
        """处理工作线程的消息"""
        msg_type = data.get("type")
        if msg_type == "progress":
            self.progress_msg.emit(data.get("msg", ""))
        elif msg_type == "error":
            self.error_info = data.get("msg", "")
            logger.debug("[Worker] Got error: %s", self.error_info)
        elif msg_type == "success":
            self.exported_files = data.get("files", [])
            logger.debug("[Worker] Got success with files: %s", self.exported_files)

    def _finalize_result(self, return_code):
        """根据返回码和已收到的消息设置最终结果"""
        logger.debug("[Worker] Process finished with return_code=%s", return_code)
        logger.debug("[Worker] exported_files=%s", self.exported_files)
        logger.debug("[Worker] error_info=%s", self.error_info)

        if self.exported_files and not self.error_info:
            self.success = True
            logger.debug("[Worker] Set success=True (has files, no error)")
        elif not self.error_info and return_code == 0:
            self.success = True
            logger.debug("[Worker] Set success=True (no error, return_code=0)")
        else:
            logger.debug("[Worker] success remains False")

    def _emit_signals(self):
        """发送最终信号"""
        logger.debug("[Worker] Sending signal: success=%s, files=%s files", self.success, len(self.exported_files))
        if self.success:
            self.finished_success.emit(self.exported_files)
            logger.debug("[Worker] finished_success signal emitted")
        else:
            self.finished_error.emit(self.error_info or "导出失败")
            logger.debug("[Worker] finished_error signal emitted")


class ExtractionWorker(QThread):
    progress_changed = Signal(int, int, str)
    coord_search_result = Signal(str)  # 坐标搜索结果详情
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
            logger.debug("coord_filter: %s", self.coord_filter)

            if self.coord_filter:
                mode = self.coord_filter.get('mode', 'coord')
                logger.debug("筛选模式: %s", mode)

                if mode == 'joints':
                    # 直接使用节点编号列表
                    filtered_joints = self.coord_filter.get('joints', [])
                    self.progress_changed.emit(0, total_groups, f"使用节点编号: {len(filtered_joints)} 个")
                    logger.debug("使用节点编号: %s", filtered_joints)

                elif mode == 'multi_points':
                    # 多点坐标筛选模式
                    points = self.coord_filter.get('points', [])
                    tolerance = self.coord_filter.get('tolerance', 0.1)
                    self.progress_changed.emit(0, total_groups, f"正在筛选 {len(points)} 个坐标点的节点...")
                    logger.debug("多点筛选: %s, 容差: %s", points, tolerance)

                    # 先获取 Group 中的节点
                    group_joints = set()
                    for gp in self.groups:
                        objects = self.extractor.sap.get_objects_in_group(gp)
                        # 从 Frame 端点获取节点
                        frames = objects.get('Frame', [])
                        if frames:
                            frame_joints = self.extractor.sap.get_joints_for_frames(frames)
                            group_joints.update(frame_joints)
                        # 如果 Group 中有 Joint 对象
                        if objects.get('Joint'):
                            group_joints.update(objects['Joint'])

                    all_joints = set()
                    coord_search_details = []
                    for idx, point in enumerate(points):
                        # 构建筛选条件
                        conditions = []
                        coord_parts = []
                        if point.get('x') is not None:
                            conditions.append(('x', point['x'], tolerance))
                            coord_parts.append(f"X={point['x']}")
                        if point.get('y') is not None:
                            conditions.append(('y', point['y'], tolerance))
                            coord_parts.append(f"Y={point['y']}")
                        if point.get('z') is not None:
                            conditions.append(('z', point['z'], tolerance))
                            coord_parts.append(f"Z={point['z']}")

                        if conditions:
                            joints = self.extractor.sap.get_joints_by_multi_axis(conditions)
                            all_joints.update(joints)
                            coord_label = ", ".join(coord_parts)
                            # 计算该坐标点与 Group 的交集
                            intersection_count = len(set(joints).intersection(group_joints))
                            coord_search_details.append(
                                f"  坐标点{idx+1} ({coord_label}): 找到 {len(joints)} 个节点, 与Group交集: {intersection_count} 个"
                            )

                    filtered_joints = list(all_joints)

                    # 计算最终交集
                    coord_joints = set(filtered_joints)
                    intersection_joints = coord_joints.intersection(group_joints)

                    # 发送坐标搜索详情
                    if coord_search_details:
                        detail_msg = (
                            f"坐标筛选结果 (容差={tolerance}):\n"
                            + "\n".join(coord_search_details)
                            + f"\n  坐标筛选合计 (去重后): {len(filtered_joints)} 个节点"
                            + f"\n  Group 中节点数: {len(group_joints)} 个"
                            + f"\n  最终交集: {len(intersection_joints)} 个节点"
                        )
                        self.coord_search_result.emit(detail_msg)

                    # 使用交集作为最终筛选结果
                    filtered_joints = list(intersection_joints)
                    self.progress_changed.emit(0, total_groups, f"找到 {len(filtered_joints)} 个节点 (与Group交集)")
                    logger.info("找到节点: %s 个 (坐标筛选 %s ∩ Group %s)", len(filtered_joints), len(coord_joints), len(group_joints))

                elif mode == 'single_coord':
                    # 单坐标筛选模式
                    axis = self.coord_filter.get('axis')
                    value = self.coord_filter.get('value')
                    tolerance = self.coord_filter.get('tolerance', 0.1)
                    self.progress_changed.emit(0, total_groups, f"正在筛选 {axis.upper()}={value}±{tolerance} 的节点...")
                    logger.debug("单坐标筛选: axis=%s, value=%s, tolerance=%s", axis, value, tolerance)

                    filtered_joints = self.extractor.sap.get_joints_by_single_coord(axis, value, tolerance)
                    self.progress_changed.emit(0, total_groups, f"找到 {len(filtered_joints)} 个节点")
                    logger.debug("找到节点: %s...", filtered_joints[:10])

                elif mode == 'multi_axis':
                    # 多轴筛选模式
                    conditions = self.coord_filter.get('conditions', [])
                    self.progress_changed.emit(0, total_groups, f"正在按多坐标筛选节点...")
                    logger.debug("多轴筛选: %s", conditions)

                    filtered_joints = self.extractor.sap.get_joints_by_multi_axis(conditions)
                    self.progress_changed.emit(0, total_groups, f"找到 {len(filtered_joints)} 个节点")
                    logger.debug("找到节点: %s...", filtered_joints[:10])

                elif mode == 'coord' and 'targets' in self.coord_filter:
                    # 根据坐标查找最近节点
                    targets = self.coord_filter['targets']
                    radius = self.coord_filter.get('radius', 0.1)

                    self.progress_changed.emit(0, total_groups, f"正在查找距离目标坐标最近的节点...")
                    logger.debug("查找坐标: %s, 半径: %s", targets, radius)

                    filtered_joints = self.extractor.sap.find_nearest_joints_multi(
                        targets, radius, max_count_per_target=10
                    )
                    self.progress_changed.emit(0, total_groups, f"找到 {len(filtered_joints)} 个最近节点")
                    logger.debug("找到节点: %s", filtered_joints)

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
            except Exception as e: logger.warning("清理旧缓存失败: %s", e)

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
        self.setWindowTitle("ezReport v1.1 - SAP2000 to Mathcad Report Generator | by Alex Xu")
        self.setGeometry(100, 100, 1200, 800)

        # 设置窗口图标
        icon_path = self._get_asset_path('ezReport.ico')
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # 菜单栏
        self._setup_menu_bar()

        self.project_info = ProjectInfo()
        self.sap_db: Optional[SAP2000CSVParser] = None
        self.mathcad = MathcadInterface()
        self.node_forces: List[NodeForce] = []
        self.frame_forces: List = []
        self.joint_forces: List = []
        self.joint_loads: List = []
        self.group_extractor: Optional[SAP2000GroupExtractor] = None
        self.locked_values: set = set()  # 存储已锁定的变量别名

        self._init_ui()

    @staticmethod
    def _get_asset_path(filename: str) -> str:
        """Get asset file path, works in both dev and PyInstaller frozen mode."""
        if getattr(sys, 'frozen', False):
            base = sys._MEIPASS
        else:
            base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        return os.path.join(base, 'ezReport', 'assets', filename)

    def _setup_menu_bar(self):
        """设置菜单栏"""
        menubar = self.menuBar()

        # 帮助菜单
        help_menu = menubar.addMenu("帮助(&H)")

        about_action = QAction("关于 ezReport(&A)", self)
        about_action.triggered.connect(self._show_about_dialog)
        help_menu.addAction(about_action)

    def _show_about_dialog(self):
        """显示关于对话框"""
        QMessageBox.about(
            self,
            "关于 ezReport",
            "<h3>ezReport v1.1.0</h3>"
            "<p><b>SAP2000 内力提取与 Mathcad 报告生成工具</b></p>"
            "<p>本软件用于从 SAP2000 结构分析模型中提取内力数据，"
            "并自动生成 Mathcad Prime 计算报告。</p>"
            "<hr>"
            "<p>作者：<b>Alex Xu</b></p>"
            "<p>Copyright &copy; 2025 Alex Xu. All rights reserved.</p>"
        )

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        self.tab_widget = QTabWidget()
        self.tab_widget.currentChanged.connect(self._on_tab_changed)
        main_layout.addWidget(self.tab_widget)

        self._create_project_tab()
        self._create_sap2000_tab()
        self._create_data_viewer_tab()
        self._create_mathcad_tab()
        self._create_report_tab()

        self.statusBar().showMessage("就绪 | ezReport v1.1 by Alex Xu")

    def _on_tab_changed(self, index):
        """Tab 切换时更新对应页面"""
        tab_text = self.tab_widget.tabText(index)
        if tab_text == "生成报告":
            self._update_report_tab()

    def _update_report_tab(self):
        """更新报告页的信息"""
        # 更新模板路径
        template_path = self.mathcad_template_edit.text()
        if template_path and os.path.exists(template_path):
            self.report_template_path_label.setText(template_path)
            self.report_template_path_label.setStyleSheet("color: #333;")
        else:
            self.report_template_path_label.setText("未选择")
            self.report_template_path_label.setStyleSheet("color: #666;")

        # 更新变量数量
        if hasattr(self, 'input_aliases'):
            self.report_input_count_label.setText(str(len(self.input_aliases)))
        else:
            self.report_input_count_label.setText("0")

        if hasattr(self, 'output_aliases'):
            self.report_output_count_label.setText(str(len(self.output_aliases)))
        else:
            self.report_output_count_label.setText("0")

        # 更新输出路径
        export_path = self.sap_export_path_edit.text()
        if export_path:
            report_dir = os.path.join(export_path, "report")
            self.report_output_path_label.setText(report_dir)
        else:
            self.report_output_path_label.setText("请先设置导出数据文件夹")

        # 更新报告文件名预览
        project_name = self.project_name_edit.text() or "Unnamed"
        date_str = self.date_edit.text() or QDate.currentDate().toString("yyyy-MM-dd")
        version_str = self.version_edit.text() or "v1"
        report_filename = f"{project_name}_{date_str}_{version_str}_Joint calculation report.mcdx"
        self.report_filename_label.setText(report_filename)

    def _create_project_tab(self):
        project_tab = QWidget()
        layout = QVBoxLayout(project_tab)

        info_group = QGroupBox("项目信息 (Project Information)")
        info_layout = QFormLayout()

        self.project_name_edit = QLineEdit()
        self.version_edit = QLineEdit()
        self.designer_edit = QLineEdit()
        self.checker_edit = QLineEdit()
        self.date_edit = QLineEdit()
        self.date_edit.setText(QDate.currentDate().toString("yyyy-MM-dd"))
        self.specification_edit = QTextEdit()
        self.specification_edit.setMaximumHeight(60)
        self.description_edit = QTextEdit()

        info_layout.addRow("项目名称:", self.project_name_edit)
        info_layout.addRow("版本号:", self.version_edit)
        info_layout.addRow("设计人员:", self.designer_edit)
        info_layout.addRow("校核人员:", self.checker_edit)
        info_layout.addRow("日期:", self.date_edit)
        info_layout.addRow("规范:", self.specification_edit)
        info_layout.addRow("备注:", self.description_edit)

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

        # 数据摘要面板
        data_summary_group = QGroupBox("提取数据摘要")
        data_summary_layout = QHBoxLayout()

        self.frame_count_label = QLabel("Frame内力: 0 条")
        self.joint_count_label = QLabel("Joint反力: 0 条")
        self.load_count_label = QLabel("Joint荷载: 0 条")

        data_summary_layout.addWidget(self.frame_count_label)
        data_summary_layout.addWidget(self.joint_count_label)
        data_summary_layout.addWidget(self.load_count_label)
        data_summary_layout.addStretch()

        data_summary_group.setLayout(data_summary_layout)
        layout.addWidget(data_summary_group)

        # 输入变量映射面板
        inputs_group = QGroupBox("Mathcad 输入变量映射")
        inputs_layout = QVBoxLayout()

        # 映射表格：别名、中文名称、数据来源、值
        self.mathcad_inputs_table = QTableWidget()
        self.mathcad_inputs_table.setColumnCount(4)
        self.mathcad_inputs_table.setHorizontalHeaderLabels(["变量别名", "中文名称", "数据来源", "值"])
        self.mathcad_inputs_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self.mathcad_inputs_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Fixed)
        self.mathcad_inputs_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.mathcad_inputs_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Fixed)
        self.mathcad_inputs_table.setColumnWidth(0, 120)
        self.mathcad_inputs_table.setColumnWidth(1, 120)
        self.mathcad_inputs_table.setColumnWidth(3, 100)

        inputs_layout.addWidget(self.mathcad_inputs_table)

        # 映射操作按钮
        map_btn_layout = QHBoxLayout()
        self.auto_map_btn = QPushButton("自动映射")
        self.auto_map_btn.clicked.connect(self._auto_map_variables)
        self.auto_map_btn.setToolTip("根据变量名称自动匹配内力数据")

        self.clear_map_btn = QPushButton("清除映射")
        self.clear_map_btn.clicked.connect(self._clear_variable_mapping)

        self.apply_values_btn = QPushButton("应用数值")
        self.apply_values_btn.clicked.connect(self._apply_mapped_values)
        self.apply_values_btn.setToolTip("将映射的数值填入表格")

        self.unlock_btn = QPushButton("解锁全部")
        self.unlock_btn.clicked.connect(self._unlock_all_values)
        self.unlock_btn.setToolTip("解锁所有已锁定的数值，允许重新录入")
        self.unlock_btn.setEnabled(False)

        map_btn_layout.addWidget(self.auto_map_btn)
        map_btn_layout.addWidget(self.clear_map_btn)
        map_btn_layout.addWidget(self.apply_values_btn)
        map_btn_layout.addWidget(self.unlock_btn)
        map_btn_layout.addStretch()

        inputs_layout.addLayout(map_btn_layout)
        inputs_group.setLayout(inputs_layout)
        layout.addWidget(inputs_group)

        outputs_group = QGroupBox("Mathcad 输出变量")
        outputs_layout = QVBoxLayout()

        self.mathcad_outputs_table = QTableWidget()
        self.mathcad_outputs_table.setColumnCount(3)
        self.mathcad_outputs_table.setHorizontalHeaderLabels(["变量别名", "中文名称", "计算结果"])
        self.mathcad_outputs_table.horizontalHeader().setStretchLastSection(True)
        self.mathcad_outputs_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.mathcad_outputs_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.mathcad_outputs_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.mathcad_outputs_table.setEditTriggers(QTableWidget.NoEditTriggers)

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

        self.refresh_outputs_btn = QPushButton("刷新结果")
        self.refresh_outputs_btn.clicked.connect(self._refresh_mathcad_outputs)
        self.refresh_outputs_btn.setEnabled(False)

        action_layout.addWidget(self.update_mathcad_btn)
        action_layout.addWidget(self.calculate_mathcad_btn)
        action_layout.addWidget(self.refresh_outputs_btn)
        action_layout.addStretch()

        layout.addLayout(action_layout)

        self.tab_widget.addTab(mathcad_tab, "Mathcad 设置")

    def _create_report_tab(self):
        report_tab = QWidget()
        layout = QVBoxLayout(report_tab)

        # Mathcad 模板信息
        template_group = QGroupBox("Mathcad 模板")
        template_layout = QFormLayout()

        self.report_template_path_label = QLabel("未选择")
        self.report_template_path_label.setStyleSheet("color: #666;")
        template_layout.addRow("模板文件:", self.report_template_path_label)

        self.report_input_count_label = QLabel("0")
        self.report_output_count_label = QLabel("0")
        template_layout.addRow("输入变量数:", self.report_input_count_label)
        template_layout.addRow("输出变量数:", self.report_output_count_label)

        template_group.setLayout(template_layout)
        layout.addWidget(template_group)

        # 输出设置
        output_group = QGroupBox("输出设置")
        output_layout = QFormLayout()

        self.report_output_path_label = QLabel("自动生成")
        self.report_output_path_label.setStyleSheet("color: #666;")
        output_layout.addRow("输出路径:", self.report_output_path_label)

        self.report_filename_label = QLabel("")
        self.report_filename_label.setStyleSheet("color: #1976d2; font-weight: bold;")
        output_layout.addRow("报告文件名:", self.report_filename_label)

        output_group.setLayout(output_layout)
        layout.addWidget(output_group)

        # 操作按钮
        action_layout = QHBoxLayout()
        self.generate_report_btn = QPushButton("生成报告")
        self.generate_report_btn.clicked.connect(self._generate_report)
        self.generate_report_btn.setStyleSheet("background-color: #1976d2; color: white; padding: 8px;")

        self.export_pdf_btn = QPushButton("导出 PDF")
        self.export_pdf_btn.clicked.connect(self._export_pdf)

        action_layout.addWidget(self.generate_report_btn)
        action_layout.addWidget(self.export_pdf_btn)
        action_layout.addStretch()

        layout.addLayout(action_layout)

        self.progress_bar = QProgressBar()
        layout.addWidget(self.progress_bar)

        # 状态标签
        self.report_status_label = QLabel("")
        layout.addWidget(self.report_status_label)

        self.tab_widget.addTab(report_tab, "生成报告")

    def _create_data_viewer_tab(self):
        """创建内力审查数据池"""
        self.data_viewer_tab = QWidget()
        layout = QVBoxLayout(self.data_viewer_tab)

        self.data_viewer = ForcesDataViewer(self)
        layout.addWidget(self.data_viewer)

        self.tab_widget.addTab(self.data_viewer_tab, "数据过滤")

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

        # 检测模型文件是否在临时目录中（企业微信/邮件附件等缓存目录）
        import tempfile
        temp_dir = os.path.realpath(tempfile.gettempdir())
        model_abs = os.path.realpath(model_path)
        if model_abs.startswith(temp_dir):
            QMessageBox.warning(
                self, "路径警告",
                f"模型文件位于系统临时目录，可能导致导出失败:\n\n"
                f"{model_path}\n\n"
                f"请将 .sdb 文件复制到本地目录（如桌面或文档）后重新选择。"
            )
            return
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
        logger.debug("=== Worker thread finished ===")
        # 使用 QTimer 确保在主线程中执行
        QTimer.singleShot(100, self._check_worker_result)

    def _check_worker_result(self):
        """检查 Worker 结果并处理"""
        logger.debug("=== Checking worker result ===")
        if hasattr(self, 'file_export_worker') and self.file_export_worker:
            worker = self.file_export_worker
            logger.debug("Worker success: %s, files: %s", worker.success, worker.exported_files)

            # 如果按钮还没恢复，说明信号没有触发
            if not self.file_export_btn.isEnabled():
                logger.debug("=== Button not restored, manually handling result ===")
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
        logger.debug("=== _on_file_export_success CALLED ===")
        try:
            # 关闭进度对话框
            if hasattr(self, 'export_progress_dialog') and self.export_progress_dialog:
                logger.debug("Closing progress dialog...")
                self.export_progress_dialog.close()
                self.export_progress_dialog = None
                logger.debug("Progress dialog closed")

            # 恢复按钮
            logger.debug("Restoring button...")
            self.file_export_btn.setEnabled(True)
            self.file_export_btn.setText("🚀 从模型文件直接导出数据")
            logger.debug("Button restored")

            output_dir = self.sap_export_path_edit.text()
            files_info = "\n".join([f"• {f}" for f in exported_files]) if exported_files else "数据文件已生成"

            logger.debug("Showing success message box...")
            QMessageBox.information(self, "导出成功",
                f"数据已成功导出到:\n{output_dir}\n\n"
                f"导出文件:\n{files_info}\n\n"
                f"点击\"扫描解析 CSV 文件夹\"加载数据。")
            logger.debug("Message box closed")
            self.statusBar().showMessage("数据导出完成！")

        except Exception as e:
            logger.error("=== EXCEPTION in _on_file_export_success: %s ===", e)
            import traceback
            traceback.print_exc()
            # 即使出错也要恢复按钮
            self.file_export_btn.setEnabled(True)
            self.file_export_btn.setText("🚀 从模型文件直接导出数据")

    def _on_file_export_error(self, err_msg):
        """从模型文件导出失败"""
        logger.debug("=== _on_file_export_error CALLED ===")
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
            logger.error("=== EXCEPTION in _on_file_export_error: %s ===", e)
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
                logger.info("已删除旧缓存: %s", cache_file)
            except Exception as e:
                logger.warning("删除缓存失败: %s", e)

        logger.info("Async loading CSV folder: %s", model_path)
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
            logger.info("抓取到 %s 个 Group", len(groups))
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
        logger.debug("坐标筛选参数: %s", coord_filter_params)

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
            self.worker.coord_search_result.connect(self._on_coord_search_result)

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
        logger.info("提取完成: Frame内力=%s条, Joint反力=%s条, Joint荷载=%s条", len(frame_forces), len(joint_reactions), len(joint_loads))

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

        # 跳转到 数据过滤 tab
        for i in range(self.tab_widget.count()):
            if self.tab_widget.tabText(i) == "数据过滤":
                self.tab_widget.setCurrentIndex(i)
                break

        QMessageBox.information(self, "完成",
                              f"提取完成！\n{msg_detail}\n已自动跳转至数据清洗站。")
        self.progress_widget.set_progress(100)

        self.get_group_forces_btn.setEnabled(True)

    def _on_extract_error(self, error_msg):
        QMessageBox.warning(self, "错误", f"提取后台任务出错: {error_msg}")
        self.statusBar().showMessage("提取 Group 内力失败")
        self.progress_widget.set_status("提取失败")
        self.get_group_forces_btn.setEnabled(True)

    def _on_coord_search_result(self, result_msg):
        """显示坐标搜索结果详情"""
        QMessageBox.information(self, "坐标筛选结果", result_msg)

    def _connect_mathcad(self):
        if self.mathcad.connect(visible=False):
            self.mathcad_status_label.setText("已连接")
            self.mathcad_connect_btn.setEnabled(False)
            self.mathcad_disconnect_btn.setEnabled(True)
            self.update_mathcad_btn.setEnabled(True)
            self.calculate_mathcad_btn.setEnabled(True)
            self.refresh_outputs_btn.setEnabled(True)
            self.statusBar().showMessage("Mathcad 已连接")

            template_path = self.mathcad_template_edit.text()
            if template_path:
                self.mathcad.open_worksheet(template_path)
                self._load_mathcad_io()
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
        self.refresh_outputs_btn.setEnabled(False)
        self.statusBar().showMessage("Mathcad 已断开")

    def _load_mathcad_io(self):
        inputs = self.mathcad.get_inputs()
        outputs = self.mathcad.get_outputs()

        # 保存已应用的值和数据来源，重建表格后恢复
        saved_values = {}
        saved_sources = {}
        if hasattr(self, 'input_aliases') and hasattr(self, 'input_source_combos'):
            for i, alias in enumerate(self.input_aliases):
                value_item = self.mathcad_inputs_table.item(i, 3)
                if value_item and value_item.text():
                    saved_values[alias] = value_item.text()
                if i < len(self.input_source_combos):
                    saved_sources[alias] = self.input_source_combos[i].currentText()

        # 构建数据来源选项列表
        data_source_options = ["手动输入"]
        # 项目信息
        data_source_options.append("项目信息 - 项目名称")
        data_source_options.append("项目信息 - 版本号")
        data_source_options.append("项目信息 - 设计人员")
        data_source_options.append("项目信息 - 校核人员")
        data_source_options.append("项目信息 - 日期")
        data_source_options.append("项目信息 - 规范")
        data_source_options.append("项目信息 - 备注")
        # Frame 内力（始终显示）
        data_source_options.append("Frame内力 - 最大M3")
        data_source_options.append("Frame内力 - 最大M2")
        data_source_options.append("Frame内力 - 最大V2")
        data_source_options.append("Frame内力 - 最大V3")
        data_source_options.append("Frame内力 - 最大P")
        data_source_options.append("Frame内力 - 最大T")
        # Joint 荷载（始终显示）
        data_source_options.append("Joint荷载 - 最大Fx")
        data_source_options.append("Joint荷载 - 最大Fy")
        data_source_options.append("Joint荷载 - 最大Fz")
        data_source_options.append("Joint荷载 - 最大Mx")
        data_source_options.append("Joint荷载 - 最大My")
        data_source_options.append("Joint荷载 - 最大Mz")
        # Joint 反力（始终显示）
        data_source_options.append("Joint反力 - 最大Fx")
        data_source_options.append("Joint反力 - 最大Fy")
        data_source_options.append("Joint反力 - 最大Fz")
        data_source_options.append("Joint反力 - 最大Mx")
        data_source_options.append("Joint反力 - 最大My")
        data_source_options.append("Joint反力 - 最大Mz")

        self.mathcad_inputs_table.setRowCount(len(inputs))
        self.input_aliases = []
        self.input_source_combos = []  # 存储下拉框引用

        for i, inp in enumerate(inputs):
            var = variable_manager.get_variable_by_alias(inp)

            # 列0: 变量别名
            self.mathcad_inputs_table.setItem(i, 0, QTableWidgetItem(inp))
            self.input_aliases.append(inp)

            # 列1: 中文名称
            if var:
                name_item = QTableWidgetItem(var.chinese_name)
                name_item.setToolTip(var.description)
                self.mathcad_inputs_table.setItem(i, 1, name_item)
            else:
                self.mathcad_inputs_table.setItem(i, 1, QTableWidgetItem(inp))

            # 列2: 数据来源下拉框
            source_combo = QComboBox()
            source_combo.addItems(data_source_options)
            source_combo.setCurrentIndex(0)  # 默认"手动输入"
            self.mathcad_inputs_table.setCellWidget(i, 2, source_combo)
            self.input_source_combos.append(source_combo)

            # 列3: 值（恢复已保存的值，否则为空）
            if inp in saved_values:
                self.mathcad_inputs_table.setItem(i, 3, QTableWidgetItem(saved_values[inp]))
            else:
                self.mathcad_inputs_table.setItem(i, 3, QTableWidgetItem(""))

            # 恢复已保存的数据来源下拉框选择
            if inp in saved_sources:
                idx = source_combo.findText(saved_sources[inp])
                if idx >= 0:
                    source_combo.setCurrentIndex(idx)

        self.mathcad_outputs_table.setRowCount(len(outputs))
        self.output_aliases = []
        for i, out in enumerate(outputs):
            var = variable_manager.get_variable_by_alias(out)
            self.mathcad_outputs_table.setItem(i, 0, QTableWidgetItem(out))
            if var:
                name_item = QTableWidgetItem(var.chinese_name)
                name_item.setToolTip(var.description)
                self.mathcad_outputs_table.setItem(i, 1, name_item)
            else:
                self.mathcad_outputs_table.setItem(i, 1, QTableWidgetItem(out))
            self.mathcad_outputs_table.setItem(i, 2, QTableWidgetItem(""))
            self.output_aliases.append(out)

        # 更新数据摘要
        self._update_data_summary()
        # 更新解锁按钮状态
        self.unlock_btn.setEnabled(len(self.locked_values) > 0)

    def _update_mathcad(self):
        if not self.mathcad.worksheet:
            QMessageBox.warning(self, "错误", "请先打开 Mathcad 模板。")
            return

        for i in range(self.mathcad_inputs_table.rowCount()):
            alias = self.mathcad_inputs_table.item(i, 0).text()
            value_str = self.mathcad_inputs_table.item(i, 3).text()
            if value_str:
                try:
                    value = float(value_str)
                    # 从变量定义中获取单位
                    var = variable_manager.get_variable_by_alias(alias)
                    units = var.units if var and var.units else ""
                    # preserve_worksheet_units=False 让传入的单位覆盖工作表单位
                    self.mathcad.set_real_input(alias, value, units, preserve_worksheet_units=False)
                except ValueError:
                    self.mathcad.set_string_input(alias, value_str)

        self.mathcad.save()
        QMessageBox.information(self, "成功", "Mathcad 输入已更新。")

    def _update_data_summary(self):
        """更新数据摘要面板"""
        self.frame_count_label.setText(f"Frame内力: {len(self.frame_forces)} 条")
        self.joint_count_label.setText(f"Joint反力: {len(self.node_forces)} 条")
        self.load_count_label.setText(f"Joint荷载: {len(self.joint_loads)} 条")

    def _get_force_stat(self, data_list, attr, stat_type="abs_max"):
        """从内力数据列表中获取统计值

        Args:
            data_list: FrameForce/NodeForce/JointLoad 列表
            attr: 属性名 (p, v2, v3, t, m2, m3, f1, f2, f3 等)
            stat_type: "abs_max", "max", "min"
        Returns:
            (value, output_case) 或 (None, None)
        """
        if not data_list:
            return None, None

        values = []
        for item in data_list:
            v = getattr(item, attr, None)
            if v is not None and v != 0:
                case = getattr(item, 'output_case', None) or getattr(item, 'load_case', '')
                values.append((v, case))

        if not values:
            return None, None

        if stat_type == "abs_max":
            result = max(values, key=lambda x: abs(x[0]))
            return abs(result[0]), result[1]
        elif stat_type == "max":
            result = max(values, key=lambda x: x[0])
        elif stat_type == "min":
            result = min(values, key=lambda x: x[0])
        else:
            result = max(values, key=lambda x: abs(x[0]))
            return abs(result[0]), result[1]

        return result[0], result[1]

    def _resolve_source_value(self, source_text):
        """根据数据来源文本解析出数值

        Returns:
            float or None
        """
        # Frame 内力映射
        frame_attr_map = {
            "Frame内力 - 最大M3": "m3",
            "Frame内力 - 最大M2": "m2",
            "Frame内力 - 最大V2": "v2",
            "Frame内力 - 最大V3": "v3",
            "Frame内力 - 最大P": "p",
            "Frame内力 - 最大T": "t",
        }
        # Joint 荷载映射
        joint_load_attr_map = {
            "Joint荷载 - 最大Fx": "f1",
            "Joint荷载 - 最大Fy": "f2",
            "Joint荷载 - 最大Fz": "f3",
            "Joint荷载 - 最大Mx": "m1",
            "Joint荷载 - 最大My": "m2",
            "Joint荷载 - 最大Mz": "m3",
        }
        # Joint 反力映射
        joint_react_attr_map = {
            "Joint反力 - 最大Fx": "f1",
            "Joint反力 - 最大Fy": "f2",
            "Joint反力 - 最大Fz": "f3",
            "Joint反力 - 最大Mx": "m1",
            "Joint反力 - 最大My": "m2",
            "Joint反力 - 最大Mz": "m3",
        }

        # 项目信息映射
        project_info_attr_map = {
            "项目信息 - 项目名称": self.project_name_edit.text,
            "项目信息 - 版本号": self.version_edit.text,
            "项目信息 - 设计人员": self.designer_edit.text,
            "项目信息 - 校核人员": self.checker_edit.text,
            "项目信息 - 日期": self.date_edit.text,
            "项目信息 - 规范": self.specification_edit.toPlainText,
            "项目信息 - 备注": self.description_edit.toPlainText,
        }

        if source_text in project_info_attr_map:
            val = project_info_attr_map[source_text]()
            return val if val else None

        if source_text in frame_attr_map:
            val, _ = self._get_force_stat(self.frame_forces, frame_attr_map[source_text])
            return val
        elif source_text in joint_load_attr_map:
            val, _ = self._get_force_stat(self.joint_loads, joint_load_attr_map[source_text])
            return val
        elif source_text in joint_react_attr_map:
            val, _ = self._get_force_stat(self.node_forces, joint_react_attr_map[source_text])
            return val

        return None

    def _auto_map_variables(self):
        """根据变量名称自动匹配内力数据"""
        if not self.frame_forces and not self.node_forces and not self.joint_loads:
            QMessageBox.warning(self, "提示", "请先提取内力数据。")
            return

        # 变量别名到数据来源的自动映射规则
        auto_map_rules = {
            "Mmajor": "Frame内力 - 最大M3",
            "Mminor": "Frame内力 - 最大M2",
            "Vmajor": "Frame内力 - 最大V2",
            "Vminor": "Frame内力 - 最大V3",
            "Tmax": "Frame内力 - 最大T",
        }

        # 项目信息变量别名到数据来源下拉框选项的映射
        project_info_source_map = {
            "Project_Name": "项目信息 - 项目名称",
            "Ver": "项目信息 - 版本号",
            "Reviser": "项目信息 - 校核人员",
            "Rev_Date": "项目信息 - 日期",
            "Code": "项目信息 - 规范",
            "Approver": "项目信息 - 设计人员",
        }

        mapped_count = 0

        for i in range(self.mathcad_inputs_table.rowCount()):
            alias = self.mathcad_inputs_table.item(i, 0).text()
            combo = self.input_source_combos[i] if i < len(self.input_source_combos) else None

            # 先检查项目信息映射
            if alias in project_info_source_map and combo:
                target_source = project_info_source_map[alias]
                idx = combo.findText(target_source)
                if idx >= 0:
                    combo.setCurrentIndex(idx)
                    val = self._resolve_source_value(target_source)
                    if val is not None:
                        self.mathcad_inputs_table.setItem(i, 3, QTableWidgetItem(str(val)))
                        mapped_count += 1
                continue

            # 再检查内力数据映射
            if alias in auto_map_rules and combo:
                target_source = auto_map_rules[alias]
                idx = combo.findText(target_source)
                if idx >= 0:
                    combo.setCurrentIndex(idx)
                    val = self._resolve_source_value(target_source)
                    if val is not None:
                        self.mathcad_inputs_table.setItem(i, 3, QTableWidgetItem(f"{val:.2f}"))
                        mapped_count += 1

        self.statusBar().showMessage(f"自动映射完成: {mapped_count} 个变量已匹配")

    def _clear_variable_mapping(self):
        """清除所有变量映射"""
        for i in range(self.mathcad_inputs_table.rowCount()):
            combo = self.input_source_combos[i] if i < len(self.input_source_combos) else None
            if combo:
                combo.setCurrentIndex(0)  # 重置为"手动输入"
            self.mathcad_inputs_table.setItem(i, 3, QTableWidgetItem(""))
        # 清除锁定状态
        self.locked_values.clear()
        self.unlock_btn.setEnabled(False)

    def _apply_mapped_values(self):
        """根据当前数据来源选择，计算并填入数值（已锁定的变量跳过）"""
        applied_count = 0
        skipped_count = 0

        for i in range(self.mathcad_inputs_table.rowCount()):
            alias = self.mathcad_inputs_table.item(i, 0).text()
            combo = self.input_source_combos[i] if i < len(self.input_source_combos) else None
            if not combo:
                continue

            # 检查是否已锁定
            if alias in self.locked_values:
                skipped_count += 1
                continue

            source = combo.currentText()
            if source == "手动输入":
                continue

            val = self._resolve_source_value(source)
            if val is not None:
                if isinstance(val, float):
                    self.mathcad_inputs_table.setItem(i, 3, QTableWidgetItem(f"{val:.2f}"))
                else:
                    self.mathcad_inputs_table.setItem(i, 3, QTableWidgetItem(str(val)))
                # 锁定该变量
                self.locked_values.add(alias)
                applied_count += 1

        # 更新解锁按钮状态
        self.unlock_btn.setEnabled(len(self.locked_values) > 0)

        msg = f"已应用 {applied_count} 个数值"
        if skipped_count > 0:
            msg += f"，跳过 {skipped_count} 个已锁定"
        self.statusBar().showMessage(msg)

    def _unlock_all_values(self):
        """解锁所有已锁定的数值"""
        self.locked_values.clear()
        self.unlock_btn.setEnabled(False)
        self.statusBar().showMessage("已解锁全部数值，可以重新录入")

    def _calculate_mathcad(self):
        if self.mathcad.calculate():
            self._refresh_mathcad_outputs()
            QMessageBox.information(self, "成功", "Mathcad 计算完成。")
        else:
            QMessageBox.warning(self, "错误", "Mathcad 计算失败。")

    def _refresh_mathcad_outputs(self):
        """刷新 Mathcad 输出变量结果"""
        if not self.mathcad.worksheet:
            QMessageBox.warning(self, "错误", "请先连接 Mathcad 并打开模板。")
            return

        if not hasattr(self, 'output_aliases') or not self.output_aliases:
            return

        success_count = 0
        fail_count = 0

        for i, alias in enumerate(self.output_aliases):
            value = self.mathcad.get_real_output(alias)
            if value is not None:
                self.mathcad_outputs_table.setItem(i, 2, QTableWidgetItem(f"{value:.6f}"))
                success_count += 1
            else:
                str_value = self.mathcad.get_string_output(alias)
                if str_value is not None:
                    self.mathcad_outputs_table.setItem(i, 2, QTableWidgetItem(str_value))
                    success_count += 1
                else:
                    self.mathcad_outputs_table.setItem(i, 2, QTableWidgetItem("错误"))
                    fail_count += 1

        self.statusBar().showMessage(f"结果刷新完成 - 成功: {success_count}, 失败: {fail_count}")

    def _generate_report(self):
        """生成报告：复制计算完成的 Mathcad 模板到输出路径"""
        self._collect_project_info()

        # 检查 Mathcad 模板路径
        template_path = self.mathcad_template_edit.text()
        if not template_path or not os.path.exists(template_path):
            QMessageBox.warning(self, "错误", "请先选择 Mathcad 模板文件。")
            return

        # 确定输出目录：导出数据文件夹/report
        export_path = self.sap_export_path_edit.text()
        if not export_path:
            QMessageBox.warning(self, "错误", "请先设置 SAP2000 导出数据文件夹路径。")
            return

        report_dir = os.path.join(export_path, "report")
        os.makedirs(report_dir, exist_ok=True)

        # 生成报告文件名：项目名称_日期_版本_Joint calculation report.mcdx
        project_name = self.project_name_edit.text() or "Unnamed"
        date_str = self.date_edit.text() or QDate.currentDate().toString("yyyy-MM-dd")
        version_str = self.version_edit.text() or "v1"
        report_filename = f"{project_name}_{date_str}_{version_str}_Joint calculation report.mcdx"
        report_path = os.path.join(report_dir, report_filename)

        # 复制 Mathcad 模板文件
        import shutil
        try:
            shutil.copy2(template_path, report_path)
            self.progress_bar.setValue(100)
            self.report_status_label.setText(f"报告已生成: {report_path}")
            self.report_status_label.setStyleSheet("color: #2e7d32;")
            self.statusBar().showMessage("报告已生成")
            QMessageBox.information(self, "成功",
                f"报告已生成:\n{report_path}")
        except Exception as e:
            self.report_status_label.setText(f"生成失败: {e}")
            self.report_status_label.setStyleSheet("color: #d32f2f;")
            QMessageBox.warning(self, "错误", f"生成报告失败:\n{e}")

    def _export_pdf(self):
        """导出 PDF：从 Mathcad 直接导出"""
        self._collect_project_info()
        if not self.mathcad.worksheet:
            QMessageBox.warning(self, "错误", "请先连接 Mathcad 并更新数据。")
            return

        # 确定输出目录
        export_path = self.sap_export_path_edit.text()
        if not export_path:
            QMessageBox.warning(self, "错误", "请先设置 SAP2000 导出数据文件夹路径。")
            return

        report_dir = os.path.join(export_path, "report")
        os.makedirs(report_dir, exist_ok=True)

        project_name = self.project_name_edit.text() or "Unnamed"
        date_str = self.date_edit.text() or QDate.currentDate().toString("yyyy-MM-dd")
        version_str = self.version_edit.text() or "v1"
        pdf_filename = f"{project_name}_{date_str}_{version_str}_Joint calculation report.pdf"
        pdf_path = os.path.join(report_dir, pdf_filename)

        if self.mathcad.save_as_pdf(pdf_path):
            self.report_status_label.setText(f"PDF 已导出: {pdf_path}")
            self.report_status_label.setStyleSheet("color: #2e7d32;")
            QMessageBox.information(self, "成功", f"PDF 已导出到:\n{pdf_path}")
        else:
            QMessageBox.warning(self, "错误", "导出 PDF 失败。")

    def _collect_project_info(self):
        self.project_info.project_name = self.project_name_edit.text()
        self.project_info.version = self.version_edit.text()
        self.project_info.designer = self.designer_edit.text()
        self.project_info.checker = self.checker_edit.text()
        self.project_info.date = self.date_edit.text()
        self.project_info.specification = self.specification_edit.toPlainText()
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
