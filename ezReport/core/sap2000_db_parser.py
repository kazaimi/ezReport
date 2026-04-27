import os
import win32com.client
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

from ezReport.core.logging_config import get_logger

logger = get_logger(__name__)

@dataclass
class FrameForce:
    frame: str
    station: float
    output_case: str
    step_type: str
    p: float
    v2: float
    v3: float
    t: float
    m2: float
    m3: float

@dataclass
class NodeForce:
    joint: str
    output_case: str
    step_type: str
    f1: float
    f2: float
    f3: float
    m1: float
    m2: float
    m3: float

class SAP2000DBParser:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = None
        self._table_cache = set()

    def connect(self) -> bool:
        """连接到 Access 数据库"""
        try:
            self.conn = win32com.client.Dispatch('ADODB.Connection')
            # 尝试最新引擎
            conn_str = f"Provider=Microsoft.ACE.OLEDB.12.0;Data Source={self.db_path};"
            self.conn.Open(conn_str)
            self._load_table_names()
            return True
        except Exception as e:
            logger.warning(f"ACE.OLEDB failed: {e}")
            try:
                # 尝试旧引擎
                conn_str = f"Provider=Microsoft.Jet.OLEDB.4.0;Data Source={self.db_path};"
                self.conn.Open(conn_str)
                self._load_table_names()
                return True
            except Exception as e2:
                logger.warning(f"Jet.OLEDB failed: {e2}")
                return False

    def disconnect(self):
        if self.conn:
            try:
                self.conn.Close()
            except:
                pass
            self.conn = None

    def _load_table_names(self):
        self._table_cache.clear()
        if not self.conn:
            return
        try:
            # 20 corresponds to adSchemaTables
            rs = self.conn.OpenSchema(20)
            while not rs.EOF:
                table_name = rs.Fields("TABLE_NAME").Value
                self._table_cache.add(table_name)
                rs.MoveNext()
            rs.Close()
            logger.info(f"Loaded schema tables: {self._table_cache}")
        except Exception as e:
            logger.warning("Failed to load schema: %s", e)

    @staticmethod
    def _escape_sql_string(value: str) -> str:
        """转义 SQL 字符串中的单引号，防止 SQL 注入"""
        return value.replace("'", "''")

    def _execute_query(self, sql: str) -> List[dict]:
        """执行查询并返回字典列表"""
        if not self.conn:
            return []

        try:
            rs = win32com.client.Dispatch('ADODB.Recordset')
            # 3 = adOpenStatic, 1 = adLockReadOnly
            rs.Open(sql, self.conn, 3, 1)

            results = []
            if not rs.EOF:
                # 获取列名
                fields = [f.Name for f in rs.Fields]
                # 提取数据
                while not rs.EOF:
                    row = {field: rs.Fields(field).Value for field in fields}
                    results.append(row)
                    rs.MoveNext()
            rs.Close()
            return results
        except Exception as e:
            logger.error("SQL Execution Failed: %s\nError: %s", sql, e)
            return []

    def get_all_groups(self) -> List[str]:
        """获取导出的数据库中所有的 Group 名称"""
        # 注意：由于 SAP2000 的表明可能会根据语言或版本略有字面差异
        # 最典型的表名为 `Group Assignments`
        table_name = "Group Assignments"
        if table_name not in self._table_cache:
            # 如果没有，可能大小写不同或者加了引号
            possible = [t for t in self._table_cache if "Group" in t and "Assign" in t]
            if not possible:
                logger.warning("未在数据库中找到含有 Group 信息的表格。")
                return ["ALL"]
            table_name = possible[0]

        sql = f"SELECT DISTINCT GroupName FROM [{table_name}]"
        rows = self._execute_query(sql)
        groups = [str(r.get('GroupName', '')) for r in rows if r.get('GroupName')]
        
        if "ALL" not in groups and "All" not in groups:
            groups.insert(0, "ALL")
        return groups

    def get_objects_in_group(self, group_name: str) -> Dict[str, List[str]]:
        """获取指定 Group 内的对象 (Frame, Joint 等)"""
        objects = {'Frame': [], 'Joint': []}
        if group_name.upper() == "ALL":
            # 返回全局所有的 Frame 和 Joint
            sql_f = "SELECT DISTINCT Frame FROM [Frame Section Assignments]"
            rows_f = self._execute_query(sql_f)
            objects['Frame'] = [str(r.get('Frame', '')) for r in rows_f if r.get('Frame')]
            
            sql_j = "SELECT DISTINCT Joint FROM [Joint Coordinates]"
            rows_j = self._execute_query(sql_j)
            objects['Joint'] = [str(r.get('Joint', '')) for r in rows_j if r.get('Joint')]
            return objects

        # 指定 Group
        table_name = "Group Assignments"
        possible = [t for t in self._table_cache if "Group" in t and "Assign" in t]
        if possible:
            table_name = possible[0]
            
        sql = f"SELECT Object, ObjectType FROM [{table_name}] WHERE GroupName='{self._escape_sql_string(group_name)}'"
        rows = self._execute_query(sql)
        for r in rows:
            obj_name = str(r.get('Object', ''))
            obj_type = str(r.get('ObjectType', '')).lower()
            if 'frame' in obj_type or obj_type == '1':
                objects['Frame'].append(obj_name)
            elif 'joint' in obj_type or obj_type == '2':
                objects['Joint'].append(obj_name)
                
        return objects

    def get_sections_in_group(self, group_name: str) -> List[str]:
        """获取 Group 中的所有截面规格（仅 Frame）"""
        sections = set()
        objects = self.get_objects_in_group(group_name)
        if not objects['Frame']:
            return []
            
        escaped_frames = [self._escape_sql_string(f) for f in objects['Frame']]
        frames_list = "('" + "','".join(escaped_frames) + "')"
        table_name = "Frame Section Assignments"
        possible = [t for t in self._table_cache if "Frame" in t and "Section" in t]
        if possible:
            table_name = possible[0]

        sql = f"SELECT DISTINCT AnalSect FROM [{table_name}] WHERE Frame IN {frames_list}"
        rows = self._execute_query(sql)
        for r in rows:
            sec = str(r.get('AnalSect', ''))
            if sec:
                sections.add(sec)
        return sorted(list(sections))

    def get_frame_forces(self, frames: List[str], load_cases: List[str], start_station: bool = True) -> List[FrameForce]:
        if not frames:
            return []
        
        escaped_frames = [self._escape_sql_string(f) for f in frames]
        frames_list = "('" + "','".join(escaped_frames) + "')"
        escaped_cases = [self._escape_sql_string(c) for c in load_cases] if load_cases else []
        lc_list = "('" + "','".join(escaped_cases) + "')" if escaped_cases else None

        table_name = "Element Forces - Frames"
        possible = [t for t in self._table_cache if "Force" in t and "Frame" in t]
        if possible:
            table_name = possible[0]

        sql = f"SELECT Frame, Station, OutputCase, StepType, P, V2, V3, T, M2, M3 FROM [{table_name}] WHERE Frame IN {frames_list}"
        if lc_list:
            sql += f" AND OutputCase IN {lc_list}"
            
        rows = self._execute_query(sql)
        
        forces = []
        for r in rows:
            forces.append(FrameForce(
                frame=str(r.get('Frame', '')),
                station=float(r.get('Station', 0)),
                output_case=str(r.get('OutputCase', '')),
                step_type=str(r.get('StepType', '')),
                p=float(r.get('P', 0)),
                v2=float(r.get('V2', 0)),
                v3=float(r.get('V3', 0)),
                t=float(r.get('T', 0)),
                m2=float(r.get('M2', 0)),
                m3=float(r.get('M3', 0))
            ))
            
        # 根据 station 过滤（模拟原来的起始或全段提取），数据库里其实每个截面直接有Station
        # 这里只是做离线等效。SAP 也有可能只导出了特定的 Station。我们在外层逻辑会做进一层处理。
        return forces

    def get_joint_forces(self, joints: List[str], load_cases: List[str]) -> List[NodeForce]:
        if not joints:
            return []
            
        escaped_joints = [self._escape_sql_string(j) for j in joints]
        joints_list = "('" + "','".join(escaped_joints) + "')"
        escaped_cases = [self._escape_sql_string(c) for c in load_cases] if load_cases else []
        lc_list = "('" + "','".join(escaped_cases) + "')" if escaped_cases else None

        table_name = "Joint Reactions"
        possible = [t for t in self._table_cache if "Joint" in t and "Reaction" in t]
        if possible:
            table_name = possible[0]

        sql = f"SELECT Joint, OutputCase, StepType, F1, F2, F3, M1, M2, M3 FROM [{table_name}] WHERE Joint IN {joints_list}"
        if lc_list:
            sql += f" AND OutputCase IN {lc_list}"
            
        rows = self._execute_query(sql)
        forces = []
        for r in rows:
            forces.append(NodeForce(
                joint=str(r.get('Joint', '')),
                output_case=str(r.get('OutputCase', '')),
                step_type=str(r.get('StepType', '')),
                f1=float(r.get('F1', 0)),
                f2=float(r.get('F2', 0)),
                f3=float(r.get('F3', 0)),
                m1=float(r.get('M1', 0)),
                m2=float(r.get('M2', 0)),
                m3=float(r.get('M3', 0))
            ))
        return forces

    def get_all_load_cases(self) -> List[str]:
        # 从内力表中反推所有存在的工况
        table_name = "Element Forces - Frames"
        possible = [t for t in self._table_cache if "Force" in t and "Frame" in t]
        if possible:
            table_name = possible[0]
            
        sql = f"SELECT DISTINCT OutputCase FROM [{table_name}]"
        rows = self._execute_query(sql)
        return [str(r.get('OutputCase', '')) for r in rows if r.get('OutputCase')]
