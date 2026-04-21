"""
统一数据类型定义

所有核心数据结构在此统一定义，避免重复和冲突。
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class FrameForce:
    """杆件内力数据"""
    frame: str = ""                 # 杆件标签
    station: float = 0.0            # 位置
    output_case: str = ""           # 荷载工况
    step_type: str = ""             # 步骤类型
    p: float = 0.0                  # 轴力
    v2: float = 0.0                 # 剪力2
    v3: float = 0.0                 # 剪力3
    t: float = 0.0                  # 扭矩
    m2: float = 0.0                 # 弯矩2
    m3: float = 0.0                 # 弯矩3
    element_id: int = 0             # 单元ID (可选)
    section_name: str = ""          # 截面名称 (可选)
    group_name: str = ""            # 组名 (可选)

    # 兼容性属性
    @property
    def element_label(self) -> str:
        return self.frame

    @property
    def axial(self) -> float:
        return self.p

    @property
    def shear2(self) -> float:
        return self.v2

    @property
    def shear3(self) -> float:
        return self.v3

    @property
    def torsion(self) -> float:
        return self.t

    @property
    def moment2(self) -> float:
        return self.m2

    @property
    def moment3(self) -> float:
        return self.m3

    @property
    def load_case(self) -> str:
        return self.output_case


@dataclass
class NodeForce:
    """节点力数据"""
    joint: str = ""                 # 节点标签
    output_case: str = ""           # 荷载工况
    step_type: str = ""             # 步骤类型
    f1: float = 0.0                 # 力1 (Fx)
    f2: float = 0.0                 # 力2 (Fy)
    f3: float = 0.0                 # 力3 (Fz)
    m1: float = 0.0                 # 弯矩1 (Mx)
    m2: float = 0.0                 # 弯矩2 (My)
    m3: float = 0.0                 # 弯矩3 (Mz)
    node_id: int = 0                # 节点ID (可选)

    # 兼容性属性
    @property
    def node_label(self) -> str:
        return self.joint

    @property
    def load_case(self) -> str:
        return self.output_case

    @property
    def fx(self) -> float:
        return self.f1

    @property
    def fy(self) -> float:
        return self.f2

    @property
    def fz(self) -> float:
        return self.f3

    @property
    def mx(self) -> float:
        return self.m1

    @property
    def my(self) -> float:
        return self.m2

    @property
    def mz(self) -> float:
        return self.m3


@dataclass
class JointLoad:
    """节点荷载数据"""
    joint: str = ""                 # 节点标签
    load_case: str = ""             # 荷载工况
    coord_sys: str = ""             # 坐标系
    f1: float = 0.0                 # 力1 (Fx)
    f2: float = 0.0                 # 力2 (Fy)
    f3: float = 0.0                 # 力3 (Fz)
    m1: float = 0.0                 # 弯矩1 (Mx)
    m2: float = 0.0                 # 弯矩2 (My)
    m3: float = 0.0                 # 弯矩3 (Mz)

    # 兼容性属性
    @property
    def node_label(self) -> str:
        return self.joint

    @property
    def fx(self) -> float:
        return self.f1

    @property
    def fy(self) -> float:
        return self.f2

    @property
    def fz(self) -> float:
        return self.f3

    @property
    def mx(self) -> float:
        return self.m1

    @property
    def my(self) -> float:
        return self.m2

    @property
    def mz(self) -> float:
        return self.m3
