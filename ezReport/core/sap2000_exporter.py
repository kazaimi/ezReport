import comtypes.client
import os
import time

from ezReport.core.logging_config import get_logger

logger = get_logger(__name__)


class SAP2000AutomatedExporter:
    def __init__(self):
        self.sap_app = None
        self.sap_model = None
        self._self_started = False  # 是否是本程序启动的 SAP2000

    def attach(self) -> bool:
        """安全唤醒并挂载正在运行的 SAP2000 实例"""
        try:
            try:
                helper = comtypes.client.CreateObject('csiAPIv1.Helper')
                self.sap_app = helper.GetObject("CSI.SAP2000.API.SapObject")
            except Exception as e:
                logger.error(f"Helper GetObject fallback: {e}")
                self.sap_app = comtypes.client.GetActiveObject("CSI.SAP2000.API.SapObject")

            if not self.sap_app or not hasattr(self.sap_app, 'SapModel'):
                return False

            self.sap_model = self.sap_app.SapModel
            if not self.sap_model: return False
            return True
        except Exception as e:
            logger.error(f"SAP2000 挂载失败: {e}")
            return False

    def start_sap2000(self, visible: bool = True) -> bool:
        """启动新的 SAP2000 实例"""
        try:
            try:
                helper = comtypes.client.CreateObject('csiAPIv1.Helper')
                self.sap_app = helper.CreateObjectProgID("CSI.SAP2000.API.SapObject")
            except Exception as e:
                logger.error(f"Helper CreateObject fallback: {e}")
                self.sap_app = comtypes.client.CreateObject("CSI.SAP2000.API.SapObject")

            self.sap_app.ApplicationStart(2 if visible else 1, 0)
            time.sleep(5)  # 等待启动

            if not hasattr(self.sap_app, 'SapModel'):
                return False

            self.sap_model = self.sap_app.SapModel
            self._self_started = True
            logger.info("SAP2000 启动成功")
            return True
        except Exception as e:
            logger.error(f"SAP2000 启动失败: {e}")
            return False

    def open_model(self, filepath: str, callback=None) -> bool:
        """打开模型文件"""
        if not self.sap_model:
            return False

        try:
            filepath = os.path.abspath(filepath)
            path_repr = repr(filepath)
            logger.info(f"正在打开模型: {filepath}")
            logger.info(f"即将传入的路径是: {path_repr}")  # 调试：检查路径编码

            # 显示路径信息（通过 callback 和 弹窗）
            if callback: callback(f"路径调试: {path_repr}")

            # 保存路径信息供后续错误显示
            self._last_path_repr = path_repr

            if not os.path.exists(filepath):
                logger.error(f"文件不存在: {filepath}")
                return False

            ret = self.sap_model.File.OpenFile(filepath)
            logger.info(f"OpenFile 返回: {ret}")
            time.sleep(3)  # 等待模型加载
            return True
        except Exception as e:
            logger.error(f"打开模型失败: {e}")
            # 在错误信息中包含路径调试信息
            self._open_error = f"{e}\n\n路径调试信息:\n传入路径: {self._last_path_repr if hasattr(self, '_last_path_repr') else filepath}"
            return False

    def close_model(self, save: bool = False):
        """关闭当前模型"""
        if self.sap_model:
            try:
                self.sap_model.File.CloseFile()
            except:
                pass

    def quit(self):
        """退出 SAP2000（仅当由本程序启动时）"""
        if self._self_started and self.sap_app:
            try:
                self.sap_app.Exit()
            except:
                pass
        self.sap_model = None
        self.sap_app = None
        self._self_started = False

    def export_table(self, table_key: str, filepath: str, timeout: int = 300) -> bool:
        """下达 API 指令生成 CSV。第三个参数组名为 'ALL' 代表不限组。

        Args:
            table_key: 表格名称
            filepath: 输出文件路径
            timeout: 超时时间（秒），默认120秒

        Returns:
            bool: 是否成功
        """
        if not self.sap_model:
            logger.error(f"导出 {table_key} 失败: SAP2000 未连接")
            return False

        import threading
        result = {'success': False, 'error': None, 'done': False}

        def _do_export():
            try:
                tables = self.sap_model.DatabaseTables
                # GetTableForDisplayCSVFile(TableKey, FieldKeyList, GroupName, TableVersion, FileName)
                ret = tables.GetTableForDisplayCSVFile(table_key, [], 'ALL', 0, filepath)
                logger.info(f"导出 {table_key} 返回状态: {ret}")
                if type(ret) in (list, tuple) and len(ret) > 1:
                    result['success'] = ret[-1] == 0
                else:
                    result['success'] = True
            except Exception as e:
                result['error'] = str(e)
                logger.error(f"导出 {table_key} 遭遇异常: {e}")
            finally:
                result['done'] = True

        # 在线程中执行导出
        thread = threading.Thread(target=_do_export, daemon=True)
        thread.start()
        thread.join(timeout=timeout)

        if not result['done']:
            logger.error(f"导出 {table_key} 超时 ({timeout}秒)")
            return False

        if result['error']:
            logger.error(f"导出 {table_key} 失败: {result['error']}")
            return False

        # 验证文件是否生成
        if result['success'] and os.path.exists(filepath):
            size = os.path.getsize(filepath)
            logger.info(f"导出 {table_key} 成功: {size} bytes")
            return True

        return result['success']

    def _select_all_load_cases(self, callback=None):
        """选中所有荷载工况、组合和荷载模式"""
        try:
            db_tables = self.sap_model.DatabaseTables

            # 选择所有荷载模式 (Load Patterns) - 节点荷载属于荷载模式
            if callback: callback("正在选择所有荷载模式...")
            try:
                ret = self.sap_model.LoadPatterns.GetNameList()
                logger.info(f"LoadPatterns.GetNameList 返回: {ret}")

                if ret and len(ret) >= 2:
                    patterns = ret[1] if isinstance(ret[1], (list, tuple)) else []
                    if patterns:
                        logger.info(f"找到 {len(patterns)} 个荷载模式: {list(patterns)}")
                        # 尝试设置荷载模式选择
                        try:
                            db_tables.SetLoadPatternsSelectedForDisplay(list(patterns))
                        except:
                            pass
                        if callback: callback(f"已选择 {len(patterns)} 个荷载模式")
            except Exception as e:
                logger.error(f"选择荷载模式失败: {e}")

            # 选择所有荷载工况 (Load Cases)
            if callback: callback("正在选择所有荷载工况...")
            try:
                ret = self.sap_model.LoadCases.GetNameList()
                logger.info(f"LoadCases.GetNameList 返回: {ret}")

                if ret and len(ret) >= 2:
                    cases = ret[1] if isinstance(ret[1], (list, tuple)) else []
                    if cases:
                        logger.info(f"找到 {len(cases)} 个荷载工况: {list(cases)[:5]}...")
                        db_tables.SetLoadCasesSelectedForDisplay(list(cases))
                        if callback: callback(f"已选择 {len(cases)} 个荷载工况")
            except Exception as e:
                logger.error(f"选择荷载工况失败: {e}")

            # 选择所有荷载组合 (Load Combinations)
            if callback: callback("正在选择所有荷载组合...")
            try:
                ret = self.sap_model.RespCombo.GetNameList()
                logger.info(f"RespCombo.GetNameList 返回: {ret}")

                if ret and len(ret) >= 2:
                    combos = ret[1] if isinstance(ret[1], (list, tuple)) else []
                    if combos:
                        logger.info(f"找到 {len(combos)} 个荷载组合: {list(combos)[:5]}...")
                        db_tables.SetLoadCombinationsSelectedForDisplay(list(combos))
                        if callback: callback(f"已选择 {len(combos)} 个荷载组合")
            except Exception as e:
                logger.error(f"选择荷载组合失败: {e}")

            # 应用过滤器
            try:
                db_tables.ApplyFilter()
            except:
                pass

            # 设置为显示所有结果
            try:
                db_tables.SetOutputOptionForDisplay(1)  # 1 = All
            except:
                pass

        except Exception as e:
            logger.error(f"选择工况/组合时出错: {e}")
            if callback: callback(f"警告: 选择工况时出错: {e}")

    def auto_dump_all_caches(self, output_dir: str, callback=None) -> bool:
        """流水线批量导出系统所需的表格包"""
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        if not self.attach():
            if callback: callback("ERROR: 无法寻找到正处于运行中的 SAP2000 进程，请确保模型已经打开。")
            return False

        # 获取模型信息
        try:
            ret, prog, ver = self.sap_model.GetVersion()
            if callback: callback(f"已连接: {prog} {ver}")

            ret, filename = self.sap_model.GetModelFilename()
            if filename:
                if callback: callback(f"当前模型: {filename}")
        except:
            pass

        # 核心关键：必须在后台强制勾选所有的分析工况与组合，否则导出的内力大表是空的空壳！
        self._select_all_load_cases(callback)

        target_tables = [
            (["Groups 2 - Assignments", "Group Assignments", "Groups - Assignments"], "Group Assignments.csv"),
            (["Frame Section Assignments", "Frame Section Prop Assignments"], "Frame Section Assignments.csv"),
            (["Joint Reactions"], "Joint Reactions.csv"),
            (["Element Forces - Frames", "Frame Forces", "Element Forces - Frame"], "Element Forces - Frames.csv"),
        ]

        # 导出节点相关表格
        joint_tables = [
            (["Joint Loads - Force", "Joint Loads"], "Joint Load Assignments.csv"),
            (["Connectivity - Frame", "Connectivity", "Frame Connectivity"], "Connectivity.csv"),
            (["Joint Coordinates", "Point Coordinates", "Joint Coords"], "Joint Coordinates.csv"),
        ]

        for table_names, file_name in joint_tables:
            fullpath = os.path.abspath(os.path.join(output_dir, file_name))
            if callback: callback(f"尝试导出: {table_names[0]} ...")

            exported = False
            for table_name in table_names:
                res = self.export_table(table_name, fullpath, timeout=300)
                if res and os.path.exists(fullpath):
                    size = os.path.getsize(fullpath)
                    if size > 100:  # 确保有实际数据
                        if callback: callback(f"OK: {table_name} 导出成功 ({size} bytes)")
                        exported = True
                        break

            if not exported:
                if callback: callback(f"跳过: {table_names[0]} 不可用或超时")

        success = True
        for table_names, filename in target_tables:
            fullpath = os.path.abspath(os.path.join(output_dir, filename))
            if callback: callback(f"正在导出: {table_names[0]} ...")

            exported = False
            for table_name in table_names:
                res = self.export_table(table_name, fullpath, timeout=300)
                if res:
                    # 检查文件大小
                    if os.path.exists(fullpath):
                        size = os.path.getsize(fullpath)
                        if callback: callback(f"OK: {table_name} 导出成功 ({size} bytes)")
                        exported = True
                        break

            if not exported:
                if callback: callback(f"WARNING: 表格 {table_names[0]} 导出失败、超时或模型中不存在此数据。")
                success = False

        # 主动断开脱离
        self.sap_model = None
        self.sap_app = None
        return success

    def export_from_model_file(self, model_path: str, output_dir: str, callback=None, keep_open: bool = False) -> bool:
        """自动启动 SAP2000、打开模型并导出数据

        Args:
            model_path: SAP2000 模型文件路径 (.sdb)
            output_dir: 导出数据目录
            callback: 进度回调函数
            keep_open: 导出完成后是否保持 SAP2000 打开

        Returns:
            bool: 是否成功
        """
        if not os.path.exists(model_path):
            if callback: callback(f"ERROR: 模型文件不存在: {model_path}")
            return False

        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        # Step 1: 尝试附加到现有实例
        if callback: callback("尝试连接现有 SAP2000 实例...")
        if not self.attach():
            # Step 2: 没有现有实例，启动新的
            if callback: callback("启动 SAP2000...")
            if not self.start_sap2000(visible=True):
                if callback: callback("ERROR: 无法启动 SAP2000，请检查安装。")
                return False

        # Step 3: 打开模型
        if callback: callback(f"打开模型: {os.path.basename(model_path)}")
        if not self.open_model(model_path, callback):
            error_detail = "ERROR: 无法打开模型文件。"
            if hasattr(self, '_open_error'):
                error_detail += f"\n\n详细信息:\n{self._open_error}"
            if callback: callback(error_detail)
            self.quit()
            return False

        # Step 4: 获取模型信息
        try:
            ret = self.sap_model.GetModelFilename()
            if ret and len(ret) >= 2:
                filename = ret[1] if isinstance(ret[1], str) else str(ret[1]) if len(ret) > 1 else ""
                if callback: callback(f"已加载: {filename}")

            ret = self.sap_model.GetVersion()
            if ret and len(ret) >= 3:
                prog = ret[1] if len(ret) > 1 else "SAP2000"
                ver = ret[2] if len(ret) > 2 else ""
                if callback: callback(f"版本: {prog} {ver}")
        except:
            pass

        # Step 5: 检查模型内容
        try:
            ret = self.sap_model.FrameObj.GetNameList()
            frames = ret[1] if ret and len(ret) >= 2 and isinstance(ret[1], (list, tuple)) else []
            if callback: callback(f"框架数量: {len(frames)}")

            ret = self.sap_model.PointObj.GetNameList()
            points = ret[1] if ret and len(ret) >= 2 and isinstance(ret[1], (list, tuple)) else []
            if callback: callback(f"节点数量: {len(points)}")

            if len(frames) == 0 and len(points) == 0:
                if callback: callback("WARNING: 模型中没有框架或节点数据。")
        except:
            pass

        # Step 6: 选择工况
        self._select_all_load_cases(callback)

        # Step 7: 导出节点相关表格
        joint_tables = [
            (["Joint Loads - Force", "Joint Loads"], "Joint Load Assignments.csv"),
            (["Connectivity - Frame", "Connectivity", "Frame Connectivity"], "Connectivity.csv"),
            (["Joint Coordinates", "Point Coordinates", "Joint Coords"], "Joint Coordinates.csv"),
        ]

        for table_names, file_name in joint_tables:
            fullpath = os.path.abspath(os.path.join(output_dir, file_name))
            if callback: callback(f"导出: {table_names[0]}")

            exported = False
            for table_name in table_names:
                res = self.export_table(table_name, fullpath, timeout=300)
                if res and os.path.exists(fullpath):
                    size = os.path.getsize(fullpath)
                    if size > 100:
                        if callback: callback(f"  OK: {file_name} ({size} bytes)")
                        exported = True
                        break

            if not exported:
                if callback: callback(f"  跳过: {table_names[0]} 不可用或超时")

        # Step 8: 导出核心表格
        target_tables = [
            (["Groups 2 - Assignments", "Group Assignments", "Groups - Assignments"], "Group Assignments.csv"),
            (["Frame Section Assignments", "Frame Section Prop Assignments"], "Frame Section Assignments.csv"),
            (["Joint Reactions"], "Joint Reactions.csv"),
            (["Element Forces - Frames", "Frame Forces", "Element Forces - Frame"], "Element Forces - Frames.csv"),
        ]

        success = True
        for table_names, filename in target_tables:
            fullpath = os.path.abspath(os.path.join(output_dir, filename))
            if callback: callback(f"导出: {table_names[0]}")

            exported = False
            for table_name in table_names:
                res = self.export_table(table_name, fullpath, timeout=300)
                if res:
                    if os.path.exists(fullpath):
                        size = os.path.getsize(fullpath)
                        if callback: callback(f"  OK: {filename} ({size} bytes)")
                        exported = True
                        break

            if not exported:
                if callback: callback(f"  WARNING: {table_names[0]} 导出失败或超时")
                success = False

        # Step 9: 清理
        if not keep_open:
            if callback: callback("关闭模型...")
            self.close_model()
            self.quit()
        else:
            self.sap_model = None
            self.sap_app = None

        return success
