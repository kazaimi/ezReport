"""
测试实际的导出 Worker
"""
import sys
import os

# 清除缓存，确保加载最新代码
if 'ezReport.ui.main_window' in sys.modules:
    del sys.modules['ezReport.ui.main_window']
if 'ezReport.ui' in sys.modules:
    del sys.modules['ezReport.ui']

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

def test_export_worker():
    # 重新导入
    import importlib
    import ezReport.ui.main_window
    importlib.reload(ezReport.ui.main_window)
    from ezReport.ui.main_window import FileExportWorker

    results = {
        'progress_count': 0,
        'success_called': False,
        'files': None
    }

    model_path = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\PvModel-basic.sdb'
    output_dir = r'C:\Users\Alex.Xu\Documents\trae_projects\ezReport_ver1\test_worker_output'

    # 清空输出目录
    if os.path.exists(output_dir):
        import shutil
        shutil.rmtree(output_dir)
    os.makedirs(output_dir, exist_ok=True)

    def on_progress(msg):
        results['progress_count'] += 1
        if results['progress_count'] % 10 == 0:
            print(f"[Progress {results['progress_count']}] {msg[:50]}...")

    def on_success(files):
        results['success_called'] = True
        results['files'] = files
        print(f"\n[SUCCESS] Called with {len(files)} files: {files}")

    def on_error(msg):
        print(f"\n[ERROR] {msg}")

    def on_finished():
        print(f"\n[FINISHED] Worker thread finished")
        # 延迟检查，确保信号处理完成
        QTimer.singleShot(500, check_result)

    def check_result():
        print(f"\n=== Test Results ===")
        print(f"Progress count: {results['progress_count']}")
        print(f"Success called: {results['success_called']}")
        print(f"Files: {results['files']}")

        print(f"\n=== Worker State ===")
        print(f"Worker success: {worker.success}")
        print(f"Worker exported_files: {worker.exported_files}")
        print(f"Worker error_info: {worker.error_info}")

        if results['success_called']:
            print("\n[OK] TEST PASSED!")
        else:
            print("\n[FAIL] Success callback was NOT called!")

        app.quit()

    app = QApplication.instance() or QApplication([])

    print("Creating worker...")
    worker = FileExportWorker(model_path, output_dir)
    worker.progress_msg.connect(on_progress)
    worker.finished_success.connect(on_success)
    worker.finished_error.connect(on_error)
    worker.finished.connect(on_finished)

    # 10分钟后检查结果（导出可能需要几分钟）
    QTimer.singleShot(600000, check_result)

    print("Starting worker...")
    worker.start()

    app.exec()


if __name__ == "__main__":
    test_export_worker()
