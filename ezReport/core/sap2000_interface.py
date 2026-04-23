import comtypes.client
import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from ezReport.models.data_types import FrameForce, NodeForce


class ElementType(Enum):
    """单元类型"""
    FRAME = "Frame"
    JOINT = "Joint"


@dataclass
class GroupElement:
    """Group 中的单元"""
    group_name: str
    element_type: str
    section_name: Optional[str] = None
    element_label: str = ""
    element_id: int = 0


class SAP2000Interface:
    def __init__(self):
        self.sap_app = None
        self.sap_model = None
        self.is_connected = False

    def connect(self, visible: bool = True) -> bool:
        try:
            try:
                helper = comtypes.client.CreateObject('csiAPIv1.Helper')
                self.sap_app = helper.CreateObjectProgID("CSI.SAP2000.API.SapObject")
            except Exception as e:
                print(f"Helper CreateObject fallback: {e}")
                self.sap_app = comtypes.client.CreateObject("CSI.SAP2000.API.SapObject")
                
            self.sap_app.ApplicationStart(2 if visible else 1, 0) # eBSTR 2=visible, check SAP2000 API manual, usually just boolean for python but sometimes enums
            # 等待 SAP2000 完全启动
            time.sleep(5)  # 增加等待时间
            
            # 检查 sap_app 是否有效
            if not hasattr(self.sap_app, 'SapModel'):
                print("SAP2000 应用程序未完全初始化")
                return False
            
            self.sap_model = self.sap_app.SapModel
            
            # 检查 sap_model 是否有效
            if not self.sap_model:
                print("无法获取 SAP2000 模型对象")
                return False
            
            # 检查 File 属性是否存在
            if not hasattr(self.sap_model, 'File'):
                print("SAP2000 模型对象缺少 File 属性")
                return False
            
            self.is_connected = True
            print("SAP2000 连接成功")
            return True
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"SAP2000 connection error: {e}")
            print(f"Error details:\n{error_details}")
            return False

    def attach_to_instance(self) -> bool:
        try:
            try:
                helper = comtypes.client.CreateObject('csiAPIv1.Helper')
                self.sap_app = helper.GetObject("CSI.SAP2000.API.SapObject")
            except Exception as e:
                print(f"Helper GetObject fallback: {e}")
                self.sap_app = comtypes.client.GetActiveObject("CSI.SAP2000.API.SapObject")
            
            # 检查 sap_app 是否有效
            if not self.sap_app:
                print("SAP2000 应用程序对象无效")
                return False
            
            # 检查 sap_app 是否有 SapModel 属性
            if not hasattr(self.sap_app, 'SapModel'):
                print("SAP2000 应用程序未完全初始化")
                return False
            
            # 尝试获取 SapModel
            try:
                self.sap_model = self.sap_app.SapModel
                print("成功获取 SapModel 对象")
            except Exception as e:
                print(f"获取 SapModel 失败: {e}")
                return False
            
            # 检查 sap_model 是否有效
            if not self.sap_model:
                print("无法获取 SAP2000 模型对象")
                return False
            
            # 检查 File 属性是否存在
            if not hasattr(self.sap_model, 'File'):
                print("SAP2000 模型对象缺少 File 属性")
                return False
            
            # 尝试访问 File 属性
            try:
                file_obj = self.sap_model.File
                if not file_obj:
                    print("SAP2000 File 对象未初始化")
                    return False
                print("成功获取 File 对象")
            except Exception as e:
                print(f"获取 File 对象失败: {e}")
                return False
            
            self.is_connected = True
            print("SAP2000 实例 attach 成功")
            return True
        except Exception as e:
            print(f"SAP2000 attach error: {e}")
            return False

    def open_file(self, file_path: str) -> bool:
        if not self.is_connected:
            print("SAP2000 未连接")
            return False
        
        if not self.sap_model:
            print("SAP2000 模型对象未初始化")
            return False
        
        if not hasattr(self.sap_model, 'File'):
            print("SAP2000 模型对象缺少 File 属性")
            return False
        
        # 检查 File 对象是否为 None
        try:
            file_obj = self.sap_model.File
            if not file_obj:
                print("SAP2000 File 对象未初始化")
                return False
        except Exception as e:
            print(f"获取 File 对象失败: {e}")
            return False
        
        import pathlib
        try:
            # 使用 pathlib 解析绝对路径
            path = pathlib.Path(file_path).resolve()
            file_path = str(path)
            print(f"尝试打开文件 (绝对路径): {file_path}")
            
            # 检查文件是否存在
            if not path.exists():
                print(f"文件不存在: {file_path}")
                return False
            
            # 检查文件是否已经打开
            try:
                ret_name = self.sap_model.GetModelFilename()
                if ret_name and pathlib.Path(ret_name).resolve() == path:
                    print("文件已经在 SAP2000 中打开")
                    return True
            except:
                pass
            
            # 方法 1: 尝试通过 COM API 直接打开文件
            print("尝试通过 COM API 打开文件...")
            try:
                ret = self.sap_model.File.OpenFile(file_path)
                if ret == 0:
                    print(f"SAP2000 成功打开文件")
                    return True
            except Exception as eCOM:
                print(f"COM OpenFile 出错: {eCOM}")
            
            # 方法 2: 如果 COM 方法失败，直接给界面层兜底，不再自启动
            return False
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error opening file: {e}")
            print(f"Error details:\n{error_details}")
            return False

    def get_node_forces(self, load_cases: Optional[List[str]] = None,
                       node_labels: Optional[List[str]] = None) -> List[NodeForce]:
        if not self.is_connected:
            return []

        forces = []
        try:
            if load_cases is None:
                load_cases = self._get_all_load_cases()
            if node_labels is None:
                node_labels = self._get_all_joints()

            for load_case in load_cases:
                for node_label in node_labels:
                    force = self._get_joint_force(node_label, load_case)
                    if force:
                        forces.append(force)
        except Exception as e:
            print(f"Error getting node forces: {e}")

        return forces

    def _extract_names(self, res) -> List[str]:
        if not hasattr(res, '__iter__') or isinstance(res, str):
            return []
            
        # 1. 检查本身是不是就是一个纯字符串组成的列表/元组
        try:
            lst = list(res)
            if len(lst) > 0 and isinstance(lst[0], str):
                return lst
        except:
            pass
            
        # 2. 从返回值包装(可能是 [HRESULT, Tuple, Count] 或 [Tuple, Count])中扒出真实的数组
        for item in res:
            if hasattr(item, '__iter__') and not isinstance(item, str):
                try:
                    lst = list(item)
                    # 只要这个内层数组里装的是字符串，那就是我们要的真身
                    if len(lst) > 0 and isinstance(lst[0], str):
                        return lst
                except:
                    pass
                    
        return []

    def _get_all_load_cases(self) -> List[str]:
        load_cases = []
        try:
            res = self.sap_model.LoadCases.GetNameList()
            load_cases = self._extract_names(res)
        except Exception as e:
            print(f"Error getting load cases: {e}")
        return load_cases

    def _get_all_joints(self) -> List[str]:
        joints = []
        try:
            res = self.sap_model.PointObj.GetNameList()
            joints = self._extract_names(res)
        except Exception as e:
            print(f"Error getting joints: {e}")
        return joints

    def get_all_groups(self) -> List[str]:
        """获取所有 Group"""
        groups = []
        try:
            res = self.sap_model.GroupDef.GetNameList()
            groups = self._extract_names(res)
        except Exception as e:
            print(f"Error getting groups: {e}")
        return groups

    def get_objects_in_group(self, group_name: str) -> List[Tuple[str, int]]:
        """获取 Group 中的对象
        
        返回: [(object_name, object_type), ...]
        object_type: 1=Frame, 2=Joint
        """
        objects = []
        try:
            res = self.sap_model.GroupDef.GetAssignments(group_name)
            if isinstance(res, (list, tuple)) and len(res) >= 4 and res[0] == 0:
                object_types = res[1] if isinstance(res[1], (list, tuple)) else []
                object_names = res[2] if isinstance(res[2], (list, tuple)) else []
                for i in range(min(len(object_names), len(object_types))):
                    objects.append((object_names[i], object_types[i]))
        except Exception as e:
            print(f"Error getting objects in group {group_name}: {e}")
        return objects

    def get_section_for_frame(self, frame_label: str) -> Optional[str]:
        """获取 Frame 的截面属性"""
        try:
            res = self.sap_model.FrameObj.GetSection(frame_label)
            if isinstance(res, (list, tuple)) and len(res) >= 2 and res[0] == 0:
                return res[1]
        except Exception as e:
            print(f"Error getting section for frame {frame_label}: {e}")
        return None

    def _get_frame_force(self, frame_label: str, load_case: str) -> Optional[FrameForce]:
        """获取 Frame 的内力"""
        try:
            res = self.sap_model.FrameObj.GetForce(frame_label, load_case, 2)
            if isinstance(res, (list, tuple)) and len(res) >= 7 and res[0] == 0:
                p, v2, v3, t, m2, m3 = res[1:7]
                res_id = self.sap_model.FrameObj.GetLabelFromName(frame_label)
                element_id = res_id[1] if isinstance(res_id, (list, tuple)) and len(res_id) >= 2 else 0
                section_name = self.get_section_for_frame(frame_label)
                return FrameForce(
                    frame=frame_label,
                    element_id=element_id,
                    section_name=section_name or "",
                    group_name="",
                    p=p,
                    v2=v2,
                    v3=v3,
                    t=t,
                    m2=m2,
                    m3=m3,
                    output_case=load_case
                )
        except Exception as e:
            print(f"Error getting frame force for {frame_label}: {e}")
        return None

    def _get_joint_force(self, node_label: str, load_case: str) -> Optional[NodeForce]:
        try:
            res = self.sap_model.PointObj.GetJointForce(node_label, load_case, 2)
            if isinstance(res, (list, tuple)) and len(res) >= 7 and res[0] == 0:
                f1, f2, f3, m1, m2, m3 = res[1:7]
                res_id = self.sap_model.PointObj.GetLabelFromName(node_label)
                node_id = res_id[1] if isinstance(res_id, (list, tuple)) and len(res_id) >= 2 else 0
                return NodeForce(
                    joint=node_label,
                    node_id=node_id,
                    f1=f1, f2=f2, f3=f3,
                    m1=m1, m2=m2, m3=m3,
                    output_case=load_case
                )
        except Exception as e:
            print(f"Error getting joint force for {node_label}: {e}")
        return None

    def get_model_info(self) -> Dict:
        info = {}
        try:
            ret, prog, ver = self.sap_model.GetVersion()
            info['program'] = prog
            info['version'] = ver
            ret, name = self.sap_model.GetModelFilename()
            info['filename'] = name
        except Exception as e:
            print(f"Error getting model info: {e}")
        return info

    def get_version(self) -> Optional[str]:
        """获取 SAP2000 版本信息"""
        try:
            ret, prog, ver = self.sap_model.GetVersion()
            return f"{prog} {ver}"
        except Exception as e:
            print(f"Error getting version: {e}")
            return None

    def export_table(self, table_key: str, filepath: str, timeout: int = 120) -> bool:
        """导出表格到 CSV 文件

        Args:
            table_key: 表格名称
            filepath: 输出文件路径
            timeout: 超时时间（秒），默认120秒（仅用于日志提示，实际无法强制中断COM调用）

        Returns:
            bool: 是否成功
        """
        if not self.is_connected or not self.sap_model:
            print(f"导出 {table_key} 失败: SAP2000 未连接")
            return False

        import os
        import time

        # 删除旧文件（如果存在）
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass

        try:
            print(f"开始导出 {table_key}...")
            tables = self.sap_model.DatabaseTables

            # GetTableForDisplayCSVFile(TableKey, FieldKeyList, GroupName, TableVersion, FileName)
            ret = tables.GetTableForDisplayCSVFile(table_key, [], 'ALL', 0, filepath)
            print(f"导出 {table_key} 返回: {ret}")

            if isinstance(ret, (list, tuple)) and len(ret) > 0:
                success = ret[-1] == 0
            else:
                success = True

            # 验证文件是否生成
            if success and os.path.exists(filepath):
                size = os.path.getsize(filepath)
                print(f"导出 {table_key} 成功: {size} bytes")
                return True

            return success

        except Exception as e:
            print(f"导出 {table_key} 失败: {e}")
            return False

    def disconnect(self):
        """断开 SAP2000 连接"""
        if self.sap_app:
            try:
                # ApplicationExit(False) 表示不保存，直接退出
                # 这样可以避免 SAP2000 弹出"是否保存"对话框导致卡住
                self.sap_app.ApplicationExit(False)
            except:
                pass
        self.is_connected = False
        self.sap_model = None
        self.sap_app = None
