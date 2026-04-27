"""
SAP2000 Group 内力提取模块

用于从 SAP2000 模型中按 Group、截面规格、单元类型提取内力数据。
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

from ezReport.core.sap2000_csv_parser import SAP2000CSVParser
from ezReport.core.logging_config import get_logger
from ezReport.models.data_types import FrameForce, NodeForce, JointLoad

logger = get_logger(__name__)


@dataclass
class GroupSelection:
    """Group 选择"""
    group_name: str
    element_types: List[str]
    sections: List[str]


class SAP2000GroupExtractor:
    """SAP2000 Group 内力离线提取器"""

    def __init__(self, sap_db: SAP2000CSVParser):
        self.sap = sap_db

    def get_all_groups(self) -> List[str]:
        """获取所有 Group"""
        return self.sap.get_all_groups()

    def get_objects_in_group(self, group_name: str) -> Dict[str, List[str]]:
        """获取 Group 中的对象，按类型分类

        返回: {'Frame': [frame1, frame2, ...], 'Joint': [joint1, joint2, ...]}
        """
        return self.sap.get_objects_in_group(group_name)

    def get_sections_in_group(self, group_name: str) -> List[str]:
        """获取 Group 中的所有截面规格（仅 Frame）"""
        return self.sap.get_sections_in_group(group_name)

    def get_joints_for_group(self, group_name: str) -> List[str]:
        """获取 Group 中 Frame 的端点节点

        通过 Connectivity 表，根据 Group 中的 Frame 获取其端点节点。
        这是获取 Group 相关节点的主要方法。

        Args:
            group_name: Group 名称

        Returns:
            节点名称列表
        """
        objects = self.sap.get_objects_in_group(group_name)
        frames = objects.get('Frame', [])

        if not frames:
            return []

        # 通过 Connectivity 表获取 Frame 的端点节点
        joints = self.sap.get_joints_for_frames(frames)
        return joints

    def extract_joint_loads(self,
                           group_selections: List[GroupSelection],
                           load_cases: List[str] = None,
                           filtered_joints: List[str] = None) -> List[JointLoad]:
        """提取节点荷载（Joint Load Assignments）

        通过 Group → Frame → Connectivity → Joint 的路径获取相关节点，
        然后从 Joint Load Assignments 表获取节点荷载数据。

        Args:
            group_selections: Group 选择列表
            load_cases: 荷载工况列表 (可选)
            filtered_joints: 预筛选的节点列表（坐标筛选后的结果）

        Returns:
            JointLoad 列表
        """
        # 首先按 Group 选择收集节点
        group_joints = set()

        for selection in group_selections:
            if 'Joint' in selection.element_types:
                # 方法1: 从 Group 中的 Frame 端点获取节点
                frame_joints = self.get_joints_for_group(selection.group_name)
                if frame_joints:
                    group_joints.update(frame_joints)
                    logger.info(f"Group '{selection.group_name}': 从 Frame 端点获取 {len(frame_joints)} 个节点")

        # 如果有坐标筛选，与 Group 结果取交集
        if filtered_joints is not None:
            coord_joints = set(filtered_joints)
            original_count = len(group_joints)
            group_joints = group_joints.intersection(coord_joints)
            logger.info(f"Joint荷载 交集: Group {original_count} ∩ 坐标 {len(coord_joints)} = {len(group_joints)}")

        all_joints = group_joints

        if not all_joints:
            logger.warning("没有找到任何节点")
            return []

        logger.info(f"总计查询 {len(all_joints)} 个节点的荷载")

        # 获取节点荷载数据
        joint_loads_data = self.sap.get_joint_loads(list(all_joints), load_cases)

        # 转换为 JointLoad 对象
        joint_loads = []
        for data in joint_loads_data:
            joint_loads.append(JointLoad(
                joint=data['joint'],
                load_case=data['load_case'],
                coord_sys=data['coord_sys'],
                f1=data['f1'], f2=data['f2'], f3=data['f3'],
                m1=data['m1'], m2=data['m2'], m3=data['m3']
            ))

        logger.info(f"查询到节点荷载: {len(joint_loads)} 条")
        return joint_loads

    def extract_multiple_groups(self,
                               group_selections: List[GroupSelection],
                               load_cases: List[str],
                               filtered_joints: List[str] = None) -> Tuple[List[FrameForce], List[NodeForce]]:
        """提取多个 Group 的内力 - 优化版：合并所有 Frame 一次性查询

        Args:
            group_selections: Group 选择列表
            load_cases: 荷载工况列表
            filtered_joints: 预筛选的节点列表（坐标筛选后的结果），None 表示不筛选
        """

        # 收集所有需要查询的 Frame 和 Joint
        all_frames = set()
        all_joints = set()

        # 首先按 Group 选择收集 Frame 和 Joint
        for selection in group_selections:
            objects = self.sap.get_objects_in_group(selection.group_name)
            logger.info(f"Group '{selection.group_name}': Frame={len(objects['Frame'])}, Joint={len(objects['Joint'])}")

            if 'Frame' in selection.element_types:
                all_frames.update(objects['Frame'])

            if 'Joint' in selection.element_types:
                # 如果 Group 中有 Joint 对象，直接使用
                if objects['Joint']:
                    all_joints.update(objects['Joint'])

        # 如果启用了 Joint 提取但没有从 Group 获取到 Joint，则从 Frame 端点获取
        if group_selections and 'Joint' in group_selections[0].element_types:
            if not all_joints and all_frames:
                logger.info(f"Group 中没有 Joint 对象，尝试从 {len(all_frames)} 个 Frame 的端点获取节点...")
                frame_joints = self.sap.get_joints_for_frames(list(all_frames))
                if frame_joints:
                    all_joints.update(frame_joints)
                    logger.info(f"从 Frame 端点获取到 {len(all_joints)} 个节点")

        # 如果有坐标筛选，与 Group 结果取交集
        if filtered_joints is not None:
            logger.info(f"坐标查找: 找到 {len(filtered_joints)} 个节点")

            # 坐标筛选的节点集合
            coord_joints = set(filtered_joints)

            # 与 Group 的 Joint 取交集
            original_joint_count = len(all_joints)
            all_joints = all_joints.intersection(coord_joints)
            logger.info(f"Joint 交集: Group {original_joint_count} ∩ 坐标 {len(coord_joints)} = {len(all_joints)}")

            # 根据坐标筛选后的节点找到相连的 Frame，与 Group 的 Frame 取交集
            if all_frames:
                connected_frames = set(self.sap.get_frames_for_joints(list(coord_joints)))
                original_frame_count = len(all_frames)
                all_frames = all_frames.intersection(connected_frames)
                logger.info(f"Frame 交集: Group {original_frame_count} ∩ 坐标相关 {len(connected_frames)} = {len(all_frames)}")

        logger.info(f"总计: Frame={len(all_frames)}, Joint={len(all_joints)}, LoadCases={len(load_cases)}")

        # 一次性查询所有内力
        all_frame_forces = []
        all_joint_forces = []

        if all_frames:
            all_frame_forces = self.sap.get_frame_forces(list(all_frames), load_cases)
            logger.info(f"查询到 Frame 内力: {len(all_frame_forces)} 条")

        if all_joints:
            all_joint_forces = self.sap.get_joint_forces(list(all_joints), load_cases)
            logger.info(f"查询到 Joint 内力: {len(all_joint_forces)} 条")

        return all_frame_forces, all_joint_forces
