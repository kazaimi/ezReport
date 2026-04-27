"""
SAP2000 目标值提取模块

用于从 SAP2000 模型中提取用户指定的目标节点力数据。
"""

from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum

from ezReport.core.logging_config import get_logger

logger = get_logger(__name__)


class TargetType(Enum):
    """目标类型"""
    NODE_FORCE = "node_force"
    REACTION = "reaction"
    MEMBER_FORCE = "member_force"


@dataclass
class TargetSelection:
    """目标选择"""
    target_type: TargetType
    target_name: str
    load_case: str
    is_selected: bool = False


@dataclass
class TargetNodeForce:
    """目标节点力"""
    node_label: str
    node_id: int
    fx: float
    fy: float
    fz: float
    mx: float
    my: float
    mz: float
    load_case: str
    combination: str = ""
    description: str = ""


class SAP2000TargetExtractor:
    """SAP2000 目标值提取器"""
    
    def __init__(self, sap_interface):
        self.sap = sap_interface
    
    def get_all_load_cases(self) -> List[str]:
        """获取所有荷载工况"""
        return self.sap._get_all_load_cases()
    
    def get_all_joints(self) -> List[str]:
        """获取所有节点"""
        return self.sap._get_all_joints()
    
    def get_node_forces(self, 
                       load_cases: Optional[List[str]] = None,
                       node_labels: Optional[List[str]] = None) -> List[TargetNodeForce]:
        """获取节点力数据"""
        if not self.sap.is_connected:
            return []
        
        forces = []
        try:
            if load_cases is None:
                load_cases = self.sap._get_all_load_cases()
            if node_labels is None:
                node_labels = self.sap._get_all_joints()
            
            for load_case in load_cases:
                for node_label in node_labels:
                    force = self._get_joint_force(node_label, load_case)
                    if force:
                        forces.append(force)
        except Exception as e:
            logger.error(f"Error getting node forces: {e}")
        
        return forces
    
    def _get_joint_force(self, node_label: str, load_case: str) -> Optional[TargetNodeForce]:
        """获取单个节点的力"""
        try:
            ret, f1, f2, f3, m1, m2, m3 = self.sap.sap_model.PointObj.GetJointForce(
                node_label, load_case, 2)
            if ret == 0:
                _, node_id = self.sap.sap_model.PointObj.GetLabelFromName(node_label)
                return TargetNodeForce(
                    node_label=node_label,
                    node_id=node_id,
                    fx=f1, fy=f2, fz=f3,
                    mx=m1, my=m2, mz=m3,
                    load_case=load_case
                )
        except Exception as e:
            logger.error(f"Error getting joint force for {node_label} in {load_case}: {e}")
        
        return None
    
    def get_selected_node_forces(self, 
                                selected_nodes: List[str],
                                selected_load_cases: List[str]) -> List[TargetNodeForce]:
        """获取选中的节点力"""
        return self.get_node_forces(selected_load_cases, selected_nodes)
    
    def filter_node_forces(self, 
                          forces: List[TargetNodeForce],
                          node_labels: Optional[List[str]] = None,
                          load_cases: Optional[List[str]] = None) -> List[TargetNodeForce]:
        """过滤节点力数据"""
        if node_labels is None and load_cases is None:
            return forces
        
        filtered = []
        for force in forces:
            if node_labels and force.node_label not in node_labels:
                continue
            if load_cases and force.load_case not in load_cases:
                continue
            filtered.append(force)
        
        return filtered
    
    def get_node_force_summary(self, 
                              forces: List[TargetNodeForce]) -> Dict:
        """获取节点力汇总"""
        summary = {
            'total_count': len(forces),
            'nodes': set(),
            'load_cases': set(),
            'fx_range': {'min': float('inf'), 'max': float('-inf')},
            'fy_range': {'min': float('inf'), 'max': float('-inf')},
            'fz_range': {'min': float('inf'), 'max': float('-inf')},
            'mx_range': {'min': float('inf'), 'max': float('-inf')},
            'my_range': {'min': float('inf'), 'max': float('-inf')},
            'mz_range': {'min': float('inf'), 'max': float('-inf')}
        }
        
        for force in forces:
            summary['nodes'].add(force.node_label)
            summary['load_cases'].add(force.load_case)
            
            summary['fx_range']['min'] = min(summary['fx_range']['min'], force.fx)
            summary['fx_range']['max'] = max(summary['fx_range']['max'], force.fx)
            summary['fy_range']['min'] = min(summary['fy_range']['min'], force.fy)
            summary['fy_range']['max'] = max(summary['fy_range']['max'], force.fy)
            summary['fz_range']['min'] = min(summary['fz_range']['min'], force.fz)
            summary['fz_range']['max'] = max(summary['fz_range']['max'], force.fz)
            summary['mx_range']['min'] = min(summary['mx_range']['min'], force.mx)
            summary['mx_range']['max'] = max(summary['mx_range']['max'], force.mx)
            summary['my_range']['min'] = min(summary['my_range']['min'], force.my)
            summary['my_range']['max'] = max(summary['my_range']['max'], force.my)
            summary['mz_range']['min'] = min(summary['mz_range']['min'], force.mz)
            summary['mz_range']['max'] = max(summary['mz_range']['max'], force.mz)
        
        # 处理空数据
        if not forces:
            summary['fx_range'] = {'min': 0, 'max': 0}
            summary['fy_range'] = {'min': 0, 'max': 0}
            summary['fz_range'] = {'min': 0, 'max': 0}
            summary['mx_range'] = {'min': 0, 'max': 0}
            summary['my_range'] = {'min': 0, 'max': 0}
            summary['mz_range'] = {'min': 0, 'max': 0}
        
        return summary
    
    def get_max_node_forces(self, 
                           forces: List[TargetNodeForce]) -> Dict[str, TargetNodeForce]:
        """获取每个节点的最大力"""
        max_forces = {}
        
        for force in forces:
            key = f"{force.node_label}_{force.load_case}"
            
            if key not in max_forces:
                max_forces[key] = force
            else:
                # 比较合力大小
                current_magnitude = (force.fx**2 + force.fy**2 + force.fz**2 + 
                                   force.mx**2 + force.my**2 + force.mz**2)**0.5
                existing_magnitude = (max_forces[key].fx**2 + max_forces[key].fy**2 + 
                                     max_forces[key].fz**2 + max_forces[key].mx**2 + 
                                     max_forces[key].my**2 + max_forces[key].mz**2)**0.5
                
                if current_magnitude > existing_magnitude:
                    max_forces[key] = force
        
        return max_forces
    
    def get_node_force_by_load_case(self, 
                                   forces: List[TargetNodeForce],
                                   load_case: str) -> List[TargetNodeForce]:
        """按荷载工况获取节点力"""
        return [f for f in forces if f.load_case == load_case]
    
    def get_node_force_by_node(self, 
                              forces: List[TargetNodeForce],
                              node_label: str) -> List[TargetNodeForce]:
        """按节点获取节点力"""
        return [f for f in forces if f.node_label == node_label]
