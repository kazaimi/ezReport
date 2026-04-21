from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime

from ezReport.models.data_types import NodeForce


@dataclass
class ProjectInfo:
    """项目信息"""
    project_name: str = ""
    project_code: str = ""
    location: str = ""
    designer: str = ""
    checker: str = ""
    approver: str = ""
    revision_date: str = ""
    version: str = ""
    description: str = ""
    sap2000_model_path: str = ""  # SAP2000 模型文件路径 (.sdb)
    sap2000_export_path: str = ""  # SAP2000 导出数据文件夹路径 (CSV/TXT)
    mathcad_template_path: str = ""
    output_report_path: str = ""


@dataclass
class NodeSelection:
    """节点选择"""
    node_label: str = ""
    node_id: int = 0
    is_selected: bool = False


@dataclass
class LoadCaseSelection:
    """荷载工况选择"""
    load_case: str = ""
    is_selected: bool = False


@dataclass
class ReportSettings:
    """报告设置"""
    include_project_info: bool = True
    include_node_forces: bool = True
    include_calculation_results: bool = True
    export_format: str = "PDF"
