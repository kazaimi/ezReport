"""
SAP2000 数据导出独立脚本
由 GUI 通过 subprocess 调用，避免 COM 线程冲突
"""
import sys
import os
import json
import time

# 确保路径正确
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

def format_size(size_bytes):
    """格式化文件大小"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

def format_time(seconds):
    """格式化时间"""
    if seconds < 60:
        return f"{seconds:.0f}秒"
    elif seconds < 3600:
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins}分{secs}秒"
    else:
        hours = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        return f"{hours}时{mins}分"

def export_data(model_path: str, output_dir: str):
    """导出 SAP2000 数据到 CSV 文件"""

    start_time = time.time()
    table_start_time = None

    def progress(msg):
        """输出进度信息 (JSON 格式，便于 GUI 解析)"""
        print(json.dumps({"type": "progress", "msg": msg}, ensure_ascii=False))
        sys.stdout.flush()

    def error(msg):
        """输出错误信息"""
        print(json.dumps({"type": "error", "msg": msg}, ensure_ascii=False))
        sys.stdout.flush()

    def success(files: list):
        """输出成功信息"""
        print(json.dumps({"type": "success", "files": files}, ensure_ascii=False))
        sys.stdout.flush()

    # 导入 SAP2000 接口
    from ezReport.core.sap2000_interface import SAP2000Interface

    # ========== 步骤1: 连接 SAP2000 ==========
    progress("【步骤 1/7】连接 SAP2000...")

    sap = SAP2000Interface()

    # 直接通过 COM API 启动 SAP2000（不要尝试 attach 已单独运行的 SAP2000，
    # 因为 COM 实例和手动启动的实例是隔离的，无法互相操作）
    progress("  -> 正在启动 SAP2000 程序...")
    if not sap.connect(visible=True):
        error("无法启动 SAP2000，请检查 SAP2000 是否正确安装。")
        return False
    progress("  -> SAP2000 已启动")

    # ========== 步骤2: 打开模型 ==========
    progress(f"【步骤 2/7】打开模型: {os.path.basename(model_path)}")
    progress("  -> 正在加载模型文件...")
    if not sap.open_file(model_path):
        import pathlib
        p = pathlib.Path(model_path)
        diag = ""
        if not p.exists():
            diag = f"文件已不存在（可能被清理或移动）"
        elif p.suffix.lower() not in ('.sdb', '.sbk', '.s2k'):
            diag = f"文件扩展名异常: {p.suffix or '(无)'}"
        else:
            diag = "SAP2000 无法读取该文件，可能路径含特殊字符或文件被占用"
        error(
            f"无法打开模型文件: {model_path}\n"
            f"诊断: {diag}\n\n"
            f"请尝试:\n"
            f"1. 将 .sdb 文件复制到本地目录（如桌面），不要从企业微信/邮件的临时目录直接打开\n"
            f"2. 手动启动 SAP2000 并尝试打开该模型\n"
            f"3. 如果仍失败，请检查模型文件是否完整（未被截断）"
        )
        sap.disconnect()
        return False
    progress("  -> 模型已打开")

    # ========== 步骤3: 获取模型信息 ==========
    progress("【步骤 3/7】获取模型信息...")
    try:
        version = sap.get_version()
        if version:
            progress(f"  -> 版本: {version}")
    except:
        pass

    # ========== 步骤3.5: 选择所有荷载工况（关键！）==========
    progress("【步骤 4/7】选择所有荷载工况...")
    try:
        db_tables = sap.sap_model.DatabaseTables

        # 选择所有荷载模式 (Load Patterns)
        progress("  -> 正在选择荷载模式...")
        try:
            ret = sap.sap_model.LoadPatterns.GetNameList()
            if ret and len(ret) >= 2:
                patterns = ret[1] if isinstance(ret[1], (list, tuple)) else []
                if patterns:
                    progress(f"     找到 {len(patterns)} 个荷载模式")
                    try:
                        db_tables.SetLoadPatternsSelectedForDisplay(list(patterns))
                    except:
                        pass
        except Exception as e:
            progress(f"     荷载模式选择失败: {e}")

        # 选择所有荷载工况 (Load Cases)
        progress("  -> 正在选择荷载工况...")
        try:
            ret = sap.sap_model.LoadCases.GetNameList()
            if ret and len(ret) >= 2:
                cases = ret[1] if isinstance(ret[1], (list, tuple)) else []
                if cases:
                    progress(f"     找到 {len(cases)} 个荷载工况")
                    db_tables.SetLoadCasesSelectedForDisplay(list(cases))
        except Exception as e:
            progress(f"     荷载工况选择失败: {e}")

        # 选择所有荷载组合 (Load Combinations)
        progress("  -> 正在选择荷载组合...")
        try:
            ret = sap.sap_model.RespCombo.GetNameList()
            if ret and len(ret) >= 2:
                combos = ret[1] if isinstance(ret[1], (list, tuple)) else []
                if combos:
                    progress(f"     找到 {len(combos)} 个荷载组合")
                    db_tables.SetLoadCombinationsSelectedForDisplay(list(combos))
        except Exception as e:
            progress(f"     荷载组合选择失败: {e}")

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

        progress("  -> 荷载工况选择完成")

    except Exception as e:
        progress(f"  -> 警告: 选择荷载工况时出错: {e}")

    # ========== 步骤5: 导出表格数据 ==========
    progress("【步骤 5/7】导出表格数据（这可能需要几分钟）...")

    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    exported_files = []
    failed_tables = []
    total_size = 0

    # 要导出的表格（包含备用名称）
    tables = [
        (["Groups 2 - Assignments", "Group Assignments", "Groups - Assignments"], "Group Assignments.csv"),
        (["Frame Section Assignments", "Frame Section Prop Assignments"], "Frame Section Assignments.csv"),
        (["Joint Reactions"], "Joint Reactions.csv"),
        (["Element Forces - Frames", "Frame Forces", "Element Forces - Frame"], "Element Forces - Frames.csv"),
        (["Joint Loads - Force", "Joint Loads"], "Joint Load Assignments.csv"),
        (["Connectivity - Frame", "Connectivity", "Frame Connectivity"], "Connectivity.csv"),
        (["Joint Coordinates", "Point Coordinates", "Joint Coords"], "Joint Coordinates.csv"),
    ]

    total_tables = len(tables)

    for idx, (table_names, file_name) in enumerate(tables, 1):
        output_path = os.path.join(output_dir, file_name)
        table_start_time = time.time()

        progress(f"")
        progress(f"  [{idx}/{total_tables}] 导出: {table_names[0]}")
        progress(f"      正在从 SAP2000 提取数据...")

        # 尝试多个可能的表格名称
        exported = False
        # 大型表格（内力、反力）可能需要数分钟，设置 5 分钟超时
        table_timeout = 300
        for table_name in table_names:
            try:
                if sap.export_table(table_name, output_path, timeout=table_timeout):
                    if os.path.exists(output_path):
                        size = os.path.getsize(output_path)
                        elapsed = time.time() - table_start_time

                        if size > 50:  # 确保有实际数据
                            progress(f"      [OK] 完成: {format_size(size)} (耗时 {format_time(elapsed)})")
                            exported_files.append(file_name)
                            total_size += size
                            exported = True
                            break
            except Exception as e:
                continue

        if not exported:
            progress(f"      [X] 导出失败或超时（已尝试所有备用名称）")
            failed_tables.append(table_names[0])

    # 如果关键表格失败，给出警告
    critical_tables = ["Groups 2 - Assignments", "Element Forces - Frames", "Joint Reactions"]
    critical_failed = [t for t in critical_tables if t in failed_tables]
    if critical_failed:
        progress(f"  [!] 警告: 关键表格导出失败: {', '.join(critical_failed)}")

    # ========== 步骤6: 断开连接 ==========
    progress("")
    progress("【步骤 6/7】断开连接...")
    try:
        # 使用 ApplicationExit(False) 静默退出，不弹出保存对话框
        if sap.sap_app:
            try:
                sap.sap_app.ApplicationExit(False)
            except:
                pass
        sap.sap_model = None
        sap.sap_app = None
        sap.is_connected = False
        progress("  -> 已断开")
    except Exception as e:
        progress(f"  -> 断开时出错（已忽略）: {e}")

    # ========== 步骤7: 完成 ==========
    total_elapsed = time.time() - start_time
    progress("")
    progress(f"【步骤 7/7】完成!")
    progress(f"  -> 总耗时: {format_time(total_elapsed)}")
    progress(f"  -> 导出文件: {len(exported_files)} 个")
    progress(f"  -> 总大小: {format_size(total_size)}")
    progress(f"  -> 输出目录: {output_dir}")

    success(exported_files)

    # 确保所有输出都已刷新
    sys.stdout.flush()
    sys.stderr.flush()

    return True


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(json.dumps({"type": "error", "msg": "用法: sap2000_export_worker.py <model_path> <output_dir>"}))
        sys.stdout.flush()
        sys.exit(1)

    model_path = sys.argv[1]
    output_dir = sys.argv[2]

    result = export_data(model_path, output_dir)
    sys.exit(0 if result else 1)
