import os
import csv
import sqlite3
import glob
from typing import List, Dict, Tuple, Optional, Callable

from ezReport.core.logging_config import get_logger
from ezReport.models.data_types import FrameForce, NodeForce

logger = get_logger(__name__)

class SAP2000CSVParser:
    def __init__(self, directory_path: str):
        self.directory_path = directory_path
        self.conn = None
        self.cursor = None
        self.db_path = os.path.join(directory_path, "ezReport_fast_cache.sqlite3")

    def connect(self, progress_callback: Optional[callable] = None) -> bool:
        """从文件夹寻找所需 CSV 后，注入本地版 SQLite3 结构库中实现次级秒开"""
        try:
            # 先尝试删除可能存在的锁定文件
            if os.path.exists(self.db_path + "-journal"):
                try:
                    os.remove(self.db_path + "-journal")
                except:
                    pass

            if os.path.exists(self.db_path):
                if progress_callback:
                    progress_callback("检测到持久化档案，正在秒级唤醒...")
                try:
                    self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
                    self.cursor = self.conn.cursor()
                    # 验证数据库是否有效且有数据
                    self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    tables = self.cursor.fetchall()
                    if len(tables) >= 4:
                        # 检查表是否有数据
                        self.cursor.execute("SELECT COUNT(*) FROM GroupAssignments")
                        count = self.cursor.fetchone()[0]
                        if count > 0:
                            return True
                        else:
                            # 表是空的，需要重建
                            if progress_callback:
                                progress_callback("缓存为空，正在重建...")
                            self.conn.close()
                            self.conn = None
                    else:
                        # 如果表不完整，删除重建
                        self.conn.close()
                        self.conn = None
                        if progress_callback:
                            progress_callback("缓存不完整，正在重建...")
                except Exception as e:
                    if self.conn:
                        self.conn.close()
                        self.conn = None
                    if progress_callback:
                        progress_callback(f"缓存损坏，正在重建: {str(e)[:50]}")

            # 删除旧的缓存文件
            if os.path.exists(self.db_path):
                try:
                    os.remove(self.db_path)
                except Exception as e:
                    if progress_callback:
                        progress_callback(f"无法删除旧缓存: {str(e)[:50]}")
                    return False

            if progress_callback:
                progress_callback("未发现本地档案，初次转录将会生成档案以加速下次读取...")
                
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.cursor = self.conn.cursor()
            
            # 创建核心的提速结构表
            self._init_sqlite_tables()
            
            # 使用模糊搜寻找寻 SAP2000 导出的各种散落表格对应的文件
            csv_files = glob.glob(os.path.join(self.directory_path, "*.csv")) + \
                        glob.glob(os.path.join(self.directory_path, "*.txt"))
                        
            if not csv_files:
                raise Exception("指定的目录内没有找到任何 .csv 或者是 .txt 格式的表格。")
            
            group_csv = self._find_best_match(csv_files, ["Group", "Assign"])
            section_csv = self._find_best_match(csv_files, ["Frame", "Section", "Assign"])
            frame_force_csv = self._find_best_match(csv_files, ["Element", "Force", "Frame"])
            joint_reaction_csv = self._find_best_match(csv_files, ["Joint", "Reaction"])
            joint_coord_csv = self._find_best_match(csv_files, ["Joint", "Coord"]) or \
                              self._find_best_match(csv_files, ["Point", "Coord"]) or \
                              self._find_best_match(csv_files, ["Coordinate"])
            # Connectivity 表可能有多种名称
            connectivity_csv = self._find_best_match(csv_files, ["Connectivity"]) or \
                               self._find_best_match(csv_files, ["Element", "Connect"]) or \
                               self._find_best_match(csv_files, ["Frame", "Connect"])
            joint_load_csv = self._find_best_match(csv_files, ["Joint", "Load", "Assign"])

            # 为了能够高速过滤与查询，将这些源表通过原生的流式阅读灌入提速库里
            if group_csv:
                self._ingest_csv_to_table(group_csv, "GroupAssignments",
                                          {'GroupName': 'GroupName', 'ObjectLabel': 'Object', 'ObjectType': 'ObjectType'}, progress_callback)
            if section_csv:
                self._ingest_csv_to_table(section_csv, "FrameSections",
                                          {'Frame': 'Frame', 'AnalSect': 'AnalSect', 'DesignSect': 'DesignSect'}, progress_callback)
            if frame_force_csv:
                self._ingest_csv_to_table(frame_force_csv, "FrameForces",
                                          {'Frame': 'Frame', 'Station': 'Station', 'OutputCase': 'OutputCase',
                                           'StepType': 'StepType', 'P': 'P', 'V2': 'V2', 'V3': 'V3',
                                           'T': 'T', 'M2': 'M2', 'M3': 'M3'}, progress_callback)
            if joint_reaction_csv:
                self._ingest_csv_to_table(joint_reaction_csv, "JointReactions",
                                          {'Joint': 'Joint', 'OutputCase': 'OutputCase', 'StepType': 'StepType',
                                           'F1': 'F1', 'F2': 'F2', 'F3': 'F3', 'M1': 'M1', 'M2': 'M2', 'M3': 'M3'}, progress_callback)
            if joint_coord_csv:
                self._ingest_csv_to_table(joint_coord_csv, "JointCoordinates",
                                          {'Joint': 'Joint', 'X': 'X', 'Y': 'Y', 'Z': 'Z',
                                           'Ux': 'X', 'Uy': 'Y', 'Uz': 'Z',
                                           'Point': 'Joint',
                                           'XorR': 'X',  # SAP2000 柱坐标系时 XorR 代表径向
                                           'GlobalX': 'X', 'GlobalY': 'Y', 'GlobalZ': 'Z'}, progress_callback)
            if connectivity_csv:
                self._ingest_csv_to_table(connectivity_csv, "Connectivity",
                                          {'Frame': 'Frame', 'Joint1': 'Joint1', 'Joint2': 'Joint2',
                                           'Element': 'Frame', 'JointI': 'Joint1', 'JointJ': 'Joint2',
                                           'Bay': 'Frame', 'Joint_1': 'Joint1', 'Joint_2': 'Joint2'}, progress_callback)
            if joint_load_csv:
                self._ingest_csv_to_table(joint_load_csv, "JointLoadAssignments",
                                          {'Joint': 'Joint', 'LoadPat': 'LoadCase', 'CoordSys': 'CoordSys',
                                           'F1': 'F1', 'F2': 'F2', 'F3': 'F3', 'M1': 'M1', 'M2': 'M2', 'M3': 'M3',
                                           'Point': 'Joint', 'Load': 'LoadCase'}, progress_callback)

            if progress_callback: progress_callback("转录完成，正在构建底层的 B+ 索引树...")
            self._build_indexes()
            if progress_callback: progress_callback("一切就绪！")
            return True
            
        except Exception as e:
            logger.error(f"流引擎初始化失败: {e}")
            if os.path.exists(self.db_path):
                try: 
                    if self.conn: self.conn.close()
                    os.remove(self.db_path)
                except: pass
            return False

    def disconnect(self):
        if self.conn:
            self.conn.close()
            self.conn = None

    def _init_sqlite_tables(self):
        """完全使用纯文本宽泛模式，无痛接收任何异常格式以保证最高容错性"""
        self.cursor.executescript('''
            CREATE TABLE IF NOT EXISTS GroupAssignments (
                GroupName TEXT, Object TEXT, ObjectType TEXT
            );
            CREATE TABLE IF NOT EXISTS FrameSections (
                Frame TEXT, AnalSect TEXT
            );
            CREATE TABLE IF NOT EXISTS FrameForces (
                Frame TEXT, Station REAL, OutputCase TEXT, StepType TEXT,
                P REAL, V2 REAL, V3 REAL, T REAL, M2 REAL, M3 REAL
            );
            CREATE TABLE IF NOT EXISTS JointReactions (
                Joint TEXT, OutputCase TEXT, StepType TEXT,
                F1 REAL, F2 REAL, F3 REAL, M1 REAL, M2 REAL, M3 REAL
            );
            CREATE TABLE IF NOT EXISTS JointCoordinates (
                Joint TEXT PRIMARY KEY, X REAL, Y REAL, Z REAL
            );
            CREATE TABLE IF NOT EXISTS Connectivity (
                Frame TEXT, Joint1 TEXT, Joint2 TEXT
            );
            CREATE TABLE IF NOT EXISTS JointLoadAssignments (
                Joint TEXT, LoadCase TEXT, CoordSys TEXT,
                F1 REAL, F2 REAL, F3 REAL, M1 REAL, M2 REAL, M3 REAL
            );
        ''')

    def _build_indexes(self):
        """流式灌入后建立高速查询树"""
        self.cursor.executescript('''
            CREATE INDEX IF NOT EXISTS idx_group_name ON GroupAssignments(GroupName);
            CREATE INDEX IF NOT EXISTS idx_group_obj ON GroupAssignments(Object);
            CREATE INDEX IF NOT EXISTS idx_fs_frame ON FrameSections(Frame);
            CREATE INDEX IF NOT EXISTS idx_ff_frame ON FrameForces(Frame);
            CREATE INDEX IF NOT EXISTS idx_ff_case ON FrameForces(OutputCase);
            CREATE INDEX IF NOT EXISTS idx_jr_joint ON JointReactions(Joint);
            CREATE INDEX IF NOT EXISTS idx_jr_case ON JointReactions(OutputCase);
            CREATE INDEX IF NOT EXISTS idx_jla_joint ON JointLoadAssignments(Joint);
            CREATE INDEX IF NOT EXISTS idx_jla_case ON JointLoadAssignments(LoadCase);
            CREATE INDEX IF NOT EXISTS idx_conn_frame ON Connectivity(Frame);
        ''')
        self.conn.commit()

    def _find_best_match(self, files: List[str], keywords: List[str]) -> Optional[str]:
        for filepath in files:
            name = os.path.basename(filepath).lower()
            if all(kw.lower() in name for kw in keywords):
                return filepath
        return None

    def _ingest_csv_to_table(self, filepath: str, table_name: str, rename_cols: Dict[str, str], progress_callback: Callable = None):
        if not os.path.exists(filepath):
            return
            
        base_name = os.path.basename(filepath)
        if progress_callback:
            progress_callback(f"正在读取与清洗 {base_name} ...")
        logger.info(f"正在流式导入提速层: {base_name} -> {table_name}")
        batch_size = 50000
        batch_data = []
        
        # 自动探测文件编码，SAP2000通常可能是 utf-8 或 ansi
        encodings = ['utf-8', 'gbk', 'ansi', 'iso-8859-1']
        
        for enc in encodings:
            try:
                with open(filepath, 'r', encoding=enc) as f:
                    # SAP2000 Text Export usually has some header rows skipping
                    # We will use csv.reader
                    reader = csv.reader(f)
                    header = None
                    col_map = {}
                    
                    total_lines = 0
                    for row in reader:
                        total_lines += 1
                        if total_lines % 100000 == 0 and progress_callback:
                            progress_callback(f"解析 {base_name}: 已转录 {total_lines} 行...")
                            
                        if not row: continue
                        if not header:
                            # 判断是否是正文的头部
                            # 如果列里面含有我们想要的那些列名，说明是头部
                            # 注意：有些 txt 导入可能是以 Tab 或空白分割的。如果以制表符为准：
                            if len(row) == 1 and '\t' in row[0]:
                                row = row[0].split('\t')
                            
                            row_clean = [col.strip() for col in row]
                            # 判断这是不是列名行
                            if row_clean and any(k in row_clean for k in rename_cols.keys()):
                                header = row_clean
                                for i, col_name in enumerate(header):
                                    # 尝试将它跟我们的别名表去对齐
                                    if col_name in rename_cols:
                                        col_map[rename_cols[col_name]] = i
                            continue
                            
                        # 如果没有抓到表头，继续下潜
                        if not header:
                            continue
                            
                        # 如果是一列并且带tab
                        if len(row) == 1 and '\t' in row[0]:
                            row = row[0].split('\t')
                            
                        # 现在有头部并对齐了数据行，提取需要灌进去字段写入 batch
                        insert_row = []
                        if table_name == "GroupAssignments":
                            insert_row = [
                                row[col_map.get('GroupName', -1)] if 'GroupName' in col_map and col_map['GroupName'] < len(row) else '',
                                row[col_map.get('Object', -1)] if 'Object' in col_map and col_map['Object'] < len(row) else '',
                                row[col_map.get('ObjectType', -1)] if 'ObjectType' in col_map and col_map['ObjectType'] < len(row) else ''
                            ]
                        elif table_name == "FrameSections":
                            insert_row = [
                                row[col_map.get('Frame', -1)] if 'Frame' in col_map and col_map['Frame'] < len(row) else '',
                                row[col_map.get('AnalSect', -1)] if 'AnalSect' in col_map and col_map['AnalSect'] < len(row) else ''
                            ]
                        elif table_name == "FrameForces":
                            # P, V2, V3, T, M2, M3, Station, OutputCase, StepType, Frame
                            try:
                                def get_val(key, default=0.0):
                                    if key in col_map:
                                        idx = col_map[key]
                                        if idx < len(row):
                                            val = row[idx].strip()
                                            if val:
                                                return float(val)
                                    return default

                                def get_str(key, default=''):
                                    if key in col_map:
                                        idx = col_map[key]
                                        if idx < len(row):
                                            return row[idx].strip()
                                    return default

                                insert_row = [
                                    get_str('Frame'),
                                    get_val('Station'),
                                    get_str('OutputCase'),
                                    get_str('StepType'),
                                    get_val('P'),
                                    get_val('V2'),
                                    get_val('V3'),
                                    get_val('T'),
                                    get_val('M2'),
                                    get_val('M3')
                                ]
                            except Exception as e:
                                continue # 如果解析报错，跳过
                        elif table_name == "JointReactions":
                            try:
                                def get_val(key, default=0.0):
                                    if key in col_map:
                                        idx = col_map[key]
                                        if idx < len(row):
                                            val = row[idx].strip()
                                            if val:
                                                return float(val)
                                    return default

                                def get_str(key, default=''):
                                    if key in col_map:
                                        idx = col_map[key]
                                        if idx < len(row):
                                            return row[idx].strip()
                                    return default

                                insert_row = [
                                    get_str('Joint'),
                                    get_str('OutputCase'),
                                    get_str('StepType'),
                                    get_val('F1'),
                                    get_val('F2'),
                                    get_val('F3'),
                                    get_val('M1'),
                                    get_val('M2'),
                                    get_val('M3')
                                ]
                            except:
                                continue
                        elif table_name == "JointCoordinates":
                            try:
                                def get_val(key, default=0.0):
                                    if key in col_map:
                                        idx = col_map[key]
                                        if idx < len(row):
                                            val = row[idx].strip()
                                            if val:
                                                return float(val)
                                    return default

                                def get_str(key, default=''):
                                    if key in col_map:
                                        idx = col_map[key]
                                        if idx < len(row):
                                            return row[idx].strip()
                                    return default

                                insert_row = [
                                    get_str('Joint'),
                                    get_val('X'),
                                    get_val('Y'),
                                    get_val('Z')
                                ]
                            except:
                                continue
                        elif table_name == "Connectivity":
                            try:
                                def get_str(key, default=''):
                                    if key in col_map:
                                        idx = col_map[key]
                                        if idx < len(row):
                                            return row[idx].strip()
                                    return default

                                insert_row = [
                                    get_str('Frame'),
                                    get_str('Joint1'),
                                    get_str('Joint2')
                                ]
                            except:
                                continue
                        elif table_name == "JointLoadAssignments":
                            try:
                                def get_val(key, default=0.0):
                                    if key in col_map:
                                        idx = col_map[key]
                                        if idx < len(row):
                                            val = row[idx].strip()
                                            if val:
                                                return float(val)
                                    return default

                                def get_str(key, default=''):
                                    if key in col_map:
                                        idx = col_map[key]
                                        if idx < len(row):
                                            return row[idx].strip()
                                    return default

                                insert_row = [
                                    get_str('Joint'),
                                    get_str('LoadCase'),
                                    get_str('CoordSys'),
                                    get_val('F1'),
                                    get_val('F2'),
                                    get_val('F3'),
                                    get_val('M1'),
                                    get_val('M2'),
                                    get_val('M3')
                                ]
                            except:
                                continue

                        batch_data.append(insert_row)
                        
                        if len(batch_data) >= batch_size:
                            self._insert_batch(table_name, batch_data)
                            batch_data = []
                    
                    # 写入剩余数据
                    if batch_data:
                        self._insert_batch(table_name, batch_data)
                        
                # 成功读取则跳出编码循环
                break
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.error(f"Error parsing file {filepath}: {e}")
                
    def _insert_batch(self, table_name: str, data: List[list]):
        placeholders = {
            "GroupAssignments": "(?, ?, ?)",
            "FrameSections": "(?, ?)",
            "FrameForces": "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            "JointReactions": "(?, ?, ?, ?, ?, ?, ?, ?, ?)",
            "JointCoordinates": "(?, ?, ?, ?)",
            "Connectivity": "(?, ?, ?)",
            "JointLoadAssignments": "(?, ?, ?, ?, ?, ?, ?, ?, ?)"
        }
        query = f"INSERT INTO {table_name} VALUES {placeholders[table_name]}"
        self.cursor.executemany(query, data)
        self.conn.commit()

    def get_all_groups(self) -> List[str]:
        if not self.cursor: return ["ALL"]
        self.cursor.execute("SELECT DISTINCT GroupName FROM GroupAssignments")
        groups = [row[0] for row in self.cursor.fetchall() if row[0]]
        if "ALL" not in groups and "All" not in groups:
            groups.insert(0, "ALL")
        return groups

    def get_objects_in_group(self, group_name: str) -> Dict[str, List[str]]:
        objects = {'Frame': [], 'Joint': []}
        if not self.cursor: return objects
        
        if group_name.upper() == "ALL":
            self.cursor.execute("SELECT DISTINCT Frame FROM FrameSections")
            objects['Frame'] = [r[0] for r in self.cursor.fetchall()]
            self.cursor.execute("SELECT DISTINCT Joint FROM JointReactions")
            objects['Joint'] = [r[0] for r in self.cursor.fetchall()]
            return objects

        self.cursor.execute("SELECT Object, ObjectType FROM GroupAssignments WHERE GroupName=?", (group_name,))
        for obj_name, obj_type in self.cursor.fetchall():
            if not obj_name or not obj_type: continue
            otype = str(obj_type).lower()
            if 'frame' in otype or otype == '1':
                objects['Frame'].append(obj_name)
            elif 'joint' in otype or otype == '2':
                objects['Joint'].append(obj_name)
                
        return objects

    def get_sections_in_group(self, group_name: str) -> List[str]:
        if not self.cursor: return []
        objects = self.get_objects_in_group(group_name)
        if not objects['Frame']:
            return []

        placeholders = ','.join(['?' for _ in objects['Frame']])
        query = f"SELECT DISTINCT AnalSect FROM FrameSections WHERE Frame IN ({placeholders})"
        self.cursor.execute(query, objects['Frame'])
        sections = [r[0] for r in self.cursor.fetchall() if r[0]]
        return sorted(list(set(sections)))

    def get_frame_forces(self, frames: List[str], load_cases: List[str], start_station: bool = True) -> List[FrameForce]:
        if not frames or not self.cursor: return []

        # 使用临时表加速查询
        start_time = __import__('time').time()

        # 创建临时表存储 Frame 列表
        self.cursor.execute("CREATE TEMP TABLE IF NOT EXISTS temp_frames (frame TEXT PRIMARY KEY)")
        self.cursor.execute("DELETE FROM temp_frames")

        # 批量插入 Frame
        self.cursor.executemany("INSERT INTO temp_frames (frame) VALUES (?)", [(f,) for f in frames])

        # 使用 JOIN 查询
        query = """
            SELECT f.Frame, f.Station, f.OutputCase, f.StepType, f.P, f.V2, f.V3, f.T, f.M2, f.M3
            FROM FrameForces f
            INNER JOIN temp_frames t ON f.Frame = t.frame
        """
        params = []

        if load_cases:
            lc_placeholders = ','.join(['?' for _ in load_cases])
            query += f" WHERE f.OutputCase IN ({lc_placeholders})"
            params = load_cases

        self.cursor.execute(query, params)
        rows = self.cursor.fetchall()

        forces = []
        for r in rows:
            forces.append(FrameForce(
                frame=r[0], station=r[1], output_case=r[2], step_type=r[3],
                p=r[4], v2=r[5], v3=r[6], t=r[7], m2=r[8], m3=r[9]
            ))

        return forces

    def get_joint_forces(self, joints: List[str], load_cases: List[str]) -> List[NodeForce]:
        if not joints or not self.cursor: return []

        # 使用临时表加速查询
        self.cursor.execute("CREATE TEMP TABLE IF NOT EXISTS temp_joints (joint TEXT PRIMARY KEY)")
        self.cursor.execute("DELETE FROM temp_joints")

        # 批量插入 Joint
        self.cursor.executemany("INSERT INTO temp_joints (joint) VALUES (?)", [(j,) for j in joints])

        # 使用 JOIN 查询
        query = """
            SELECT j.Joint, j.OutputCase, j.StepType, j.F1, j.F2, j.F3, j.M1, j.M2, j.M3
            FROM JointReactions j
            INNER JOIN temp_joints t ON j.Joint = t.joint
        """
        params = []

        if load_cases:
            lc_placeholders = ','.join(['?' for _ in load_cases])
            query += f" WHERE j.OutputCase IN ({lc_placeholders})"
            params = load_cases

        self.cursor.execute(query, params)
        rows = self.cursor.fetchall()

        forces = []
        for r in rows:
            forces.append(NodeForce(
                joint=r[0], output_case=r[1], step_type=r[2],
                f1=r[3], f2=r[4], f3=r[5], m1=r[6], m2=r[7], m3=r[8]
            ))

        return forces

    def get_all_load_cases(self) -> List[str]:
        if not self.cursor: return []
        self.cursor.execute("SELECT DISTINCT OutputCase FROM FrameForces")
        return [r[0] for r in self.cursor.fetchall() if r[0]]

    def get_joints_by_coordinate_range(self, x_min: float = None, x_max: float = None,
                                        y_min: float = None, y_max: float = None,
                                        z_min: float = None, z_max: float = None) -> List[str]:
        """根据坐标范围筛选节点

        Args:
            x_min, x_max: X坐标范围 (None表示不限)
            y_min, y_max: Y坐标范围 (None表示不限)
            z_min, z_max: Z坐标范围 (None表示不限)

        Returns:
            符合条件的节点名称列表
        """
        if not self.cursor: return []

        conditions = []
        params = []

        if x_min is not None:
            conditions.append("X >= ?")
            params.append(x_min)
        if x_max is not None:
            conditions.append("X <= ?")
            params.append(x_max)
        if y_min is not None:
            conditions.append("Y >= ?")
            params.append(y_min)
        if y_max is not None:
            conditions.append("Y <= ?")
            params.append(y_max)
        if z_min is not None:
            conditions.append("Z >= ?")
            params.append(z_min)
        if z_max is not None:
            conditions.append("Z <= ?")
            params.append(z_max)

        if not conditions:
            # 没有筛选条件，返回所有节点
            self.cursor.execute("SELECT Joint FROM JointCoordinates")
            return [r[0] for r in self.cursor.fetchall()]

        query = f"SELECT Joint FROM JointCoordinates WHERE {' AND '.join(conditions)}"
        self.cursor.execute(query, params)
        return [r[0] for r in self.cursor.fetchall()]

    def get_frames_by_joints(self, joints: List[str]) -> List[str]:
        """根据节点获取相连的框架单元

        通过 FrameSections 表查找连接到指定节点的框架
        注意：此方法需要额外的连接信息，目前返回所有框架
        """
        if not self.cursor or not joints: return []

        # 尝试从 GroupAssignments 获取 Frame 对象
        # 如果有 Connectivity 表可以用，但目前没有
        # 暂时返回所有框架（后续可扩展）
        self.cursor.execute("SELECT DISTINCT Frame FROM FrameSections")
        return [r[0] for r in self.cursor.fetchall()]

    def get_joint_coordinates(self, joints: List[str]) -> Dict[str, Tuple[float, float, float]]:
        """获取节点的坐标信息

        Returns:
            {joint_name: (X, Y, Z)}
        """
        if not self.cursor or not joints: return {}

        self.cursor.execute("CREATE TEMP TABLE IF NOT EXISTS temp_coord_joints (joint TEXT PRIMARY KEY)")
        self.cursor.execute("DELETE FROM temp_coord_joints")
        self.cursor.executemany("INSERT INTO temp_coord_joints (joint) VALUES (?)", [(j,) for j in joints])

        query = """
            SELECT c.Joint, c.X, c.Y, c.Z
            FROM JointCoordinates c
            INNER JOIN temp_coord_joints t ON c.Joint = t.joint
        """
        self.cursor.execute(query)

        return {r[0]: (r[1], r[2], r[3]) for r in self.cursor.fetchall()}

    def find_nearest_joints(self, target_x: float, target_y: float, target_z: float,
                            radius: float = None, max_count: int = 1) -> List[Tuple[str, float, float, float, float]]:
        """查找距离目标坐标最近的节点

        Args:
            target_x, target_y, target_z: 目标坐标
            radius: 搜索半径 (None表示不限)
            max_count: 最多返回几个节点

        Returns:
            [(joint_name, x, y, z, distance), ...] 按距离排序
        """
        if not self.cursor: return []

        # 先检查 JointCoordinates 表是否有数据
        self.cursor.execute("SELECT COUNT(*) FROM JointCoordinates")
        count = self.cursor.fetchone()[0]

        if count == 0:
            # 如果 JointCoordinates 表为空，尝试从其他来源获取
            logger.warning(f"JointCoordinates 表为空，尝试从其他来源获取节点坐标...")
            self._populate_joint_coordinates_from_reactions()

        # 再次检查
        self.cursor.execute("SELECT COUNT(*) FROM JointCoordinates")
        count = self.cursor.fetchone()[0]
        if count == 0:
            logger.warning(f"无法获取节点坐标数据")
            return []

        if radius is not None:
            # 使用边界框加速查询
            query = """
                SELECT Joint, X, Y, Z,
                       sqrt((X - ?)*(X - ?) + (Y - ?)*(Y - ?) + (Z - ?)*(Z - ?)) as dist
                FROM JointCoordinates
                WHERE X BETWEEN ? AND ?
                  AND Y BETWEEN ? AND ?
                  AND Z BETWEEN ? AND ?
                ORDER BY dist
                LIMIT ?
            """
            params = (target_x, target_x, target_y, target_y, target_z, target_z,
                      target_x - radius, target_x + radius,
                      target_y - radius, target_y + radius,
                      target_z - radius, target_z + radius,
                      max_count)
        else:
            # 全局搜索
            query = """
                SELECT Joint, X, Y, Z,
                       sqrt((X - ?)*(X - ?) + (Y - ?)*(Y - ?) + (Z - ?)*(Z - ?)) as dist
                FROM JointCoordinates
                ORDER BY dist
                LIMIT ?
            """
            params = (target_x, target_x, target_y, target_y, target_z, target_z, max_count)

        self.cursor.execute(query, params)
        return [(r[0], r[1], r[2], r[3], r[4]) for r in self.cursor.fetchall()]

    def _populate_joint_coordinates_from_reactions(self):
        """从 Joint Reactions 表中提取节点名称并尝试从模型获取坐标"""
        try:
            # 获取所有节点名称
            self.cursor.execute("SELECT DISTINCT Joint FROM JointReactions")
            joints = [r[0] for r in self.cursor.fetchall()]

            if not joints:
                return

            # 尝试从 Frame 相关表获取节点坐标信息
            # 检查是否有其他包含坐标的表
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [r[0] for r in self.cursor.fetchall()]

            # 如果有 Connectivity 或类似的表，从中提取
            # 否则我们只能返回节点名称，坐标设为 0
            logger.warning(f"找到 {len(joints)} 个节点，但无坐标数据")

            # 插入到 JointCoordinates 表
            for joint in joints:
                try:
                    self.cursor.execute(
                        "INSERT OR REPLACE INTO JointCoordinates (Joint, X, Y, Z) VALUES (?, 0, 0, 0)",
                        (joint,)
                    )
                except:
                    pass
            self.conn.commit()
        except Exception as e:
            logger.error(f"提取节点坐标失败: {e}")

    def find_nearest_joints_multi(self, targets: List[Tuple[float, float, float]],
                                  radius: float = None, max_count_per_target: int = 1) -> List[str]:
        """查找多个目标坐标的最近节点

        Args:
            targets: [(x, y, z), ...] 目标坐标列表
            radius: 搜索半径
            max_count_per_target: 每个目标最多返回几个节点

        Returns:
            去重后的节点名称列表
        """
        all_joints = set()
        for tx, ty, tz in targets:
            results = self.find_nearest_joints(tx, ty, tz, radius, max_count_per_target)
            for joint_name, _, _, _, _ in results:
                all_joints.add(joint_name)
        return list(all_joints)

    def get_joints_for_frames(self, frames: List[str]) -> List[str]:
        """根据 Frame 列表获取其端点节点

        Args:
            frames: Frame 名称列表

        Returns:
            去重后的节点名称列表
        """
        if not self.cursor or not frames:
            return []

        # 检查 Connectivity 表是否有数据
        self.cursor.execute("SELECT COUNT(*) FROM Connectivity")
        count = self.cursor.fetchone()[0]

        if count == 0:
            return []

        # 使用临时表加速查询
        self.cursor.execute("CREATE TEMP TABLE IF NOT EXISTS temp_frames_conn (frame TEXT PRIMARY KEY)")
        self.cursor.execute("DELETE FROM temp_frames_conn")
        self.cursor.executemany("INSERT INTO temp_frames_conn (frame) VALUES (?)", [(f,) for f in frames])

        query = """
            SELECT DISTINCT Joint FROM (
                SELECT Joint1 as Joint FROM Connectivity c
                INNER JOIN temp_frames_conn t ON c.Frame = t.frame
                UNION
                SELECT Joint2 as Joint FROM Connectivity c
                INNER JOIN temp_frames_conn t ON c.Frame = t.frame
            ) WHERE Joint IS NOT NULL AND Joint != ''
        """
        self.cursor.execute(query)
        return [r[0] for r in self.cursor.fetchall()]

    def get_frames_for_joints(self, joints: List[str]) -> List[str]:
        """根据节点列表获取相连的 Frame

        Args:
            joints: 节点名称列表

        Returns:
            去重后的 Frame 名称列表
        """
        if not self.cursor or not joints:
            return []

        # 检查 Connectivity 表是否有数据
        self.cursor.execute("SELECT COUNT(*) FROM Connectivity")
        count = self.cursor.fetchone()[0]

        if count == 0:
            return []

        # 使用临时表加速查询
        self.cursor.execute("CREATE TEMP TABLE IF NOT EXISTS temp_joints_conn (joint TEXT PRIMARY KEY)")
        self.cursor.execute("DELETE FROM temp_joints_conn")
        self.cursor.executemany("INSERT INTO temp_joints_conn (joint) VALUES (?)", [(j,) for j in joints])

        query = """
            SELECT DISTINCT Frame FROM Connectivity c
            WHERE c.Joint1 IN (SELECT joint FROM temp_joints_conn)
               OR c.Joint2 IN (SELECT joint FROM temp_joints_conn)
        """
        self.cursor.execute(query)
        return [r[0] for r in self.cursor.fetchall()]

    def get_joint_loads(self, joints: List[str], load_cases: List[str] = None) -> List[dict]:
        """获取节点荷载数据

        Args:
            joints: 节点名称列表
            load_cases: 荷载工况列表 (可选，None 表示所有工况)

        Returns:
            [{'joint': str, 'load_case': str, 'coord_sys': str,
              'f1': float, 'f2': float, 'f3': float,
              'm1': float, 'm2': float, 'm3': float}, ...]
        """
        if not joints or not self.cursor:
            return []

        # 使用临时表加速查询
        self.cursor.execute("CREATE TEMP TABLE IF NOT EXISTS temp_jla_joints (joint TEXT PRIMARY KEY)")
        self.cursor.execute("DELETE FROM temp_jla_joints")
        self.cursor.executemany("INSERT INTO temp_jla_joints (joint) VALUES (?)", [(j,) for j in joints])

        query = """
            SELECT j.Joint, j.LoadCase, j.CoordSys, j.F1, j.F2, j.F3, j.M1, j.M2, j.M3
            FROM JointLoadAssignments j
            INNER JOIN temp_jla_joints t ON j.Joint = t.joint
        """
        params = []

        if load_cases:
            lc_placeholders = ','.join(['?' for _ in load_cases])
            query += f" WHERE j.LoadCase IN ({lc_placeholders})"
            params = load_cases

        self.cursor.execute(query, params)
        rows = self.cursor.fetchall()

        return [
            {
                'joint': r[0],
                'load_case': r[1],
                'coord_sys': r[2],
                'f1': r[3], 'f2': r[4], 'f3': r[5],
                'm1': r[6], 'm2': r[7], 'm3': r[8]
            }
            for r in rows
        ]

    def get_all_joint_load_cases(self) -> List[str]:
        """获取所有节点荷载工况"""
        if not self.cursor:
            return []
        self.cursor.execute("SELECT DISTINCT LoadCase FROM JointLoadAssignments")
        return [r[0] for r in self.cursor.fetchall() if r[0]]

    def get_joints_by_single_coord(self, axis: str, value: float, tolerance: float = 0.1) -> List[str]:
        """根据单一坐标轴筛选节点

        Args:
            axis: 坐标轴 ('x', 'y', 或 'z')
            value: 坐标值
            tolerance: 容差范围

        Returns:
            符合条件的节点名称列表
        """
        if not self.cursor:
            return []

        axis = axis.lower()
        if axis not in ['x', 'y', 'z']:
            return []

        query = f"""
            SELECT Joint FROM JointCoordinates
            WHERE {axis.upper()} BETWEEN ? AND ?
        """
        self.cursor.execute(query, (value - tolerance, value + tolerance))
        return [r[0] for r in self.cursor.fetchall()]

    def get_joints_by_multi_axis(self, conditions: List[Tuple[str, float, float]]) -> List[str]:
        """根据多个坐标轴条件筛选节点

        Args:
            conditions: [(axis, value, tolerance), ...] 条件列表

        Returns:
            同时满足所有条件的节点名称列表
        """
        if not self.cursor or not conditions:
            return []

        where_clauses = []
        params = []

        for axis, value, tolerance in conditions:
            axis = axis.lower()
            if axis in ['x', 'y', 'z']:
                where_clauses.append(f"{axis.upper()} BETWEEN ? AND ?")
                params.extend([value - tolerance, value + tolerance])

        if not where_clauses:
            return []

        query = f"""
            SELECT Joint FROM JointCoordinates
            WHERE {' AND '.join(where_clauses)}
        """
        self.cursor.execute(query, params)
        return [r[0] for r in self.cursor.fetchall()]
