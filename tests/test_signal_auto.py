"""
自动测试信号和线程是否正常工作
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QThread, Signal, QTimer

class TestWorker(QThread):
    progress_msg = Signal(str)
    finished_success = Signal(list)
    finished_error = Signal(str)

    def __init__(self):
        super().__init__()
        self.success = False
        self.exported_files = []
        self.error_info = None

    def run(self):
        print("[Worker] Starting...")
        import time
        for i in range(3):
            self.progress_msg.emit(f"Progress {i+1}/3")
            time.sleep(0.3)

        self.success = True
        self.exported_files = ["file1.csv", "file2.csv"]
        print(f"[Worker] Finished, emitting signal with files: {self.exported_files}")
        self.finished_success.emit(self.exported_files)
        print("[Worker] Signal emitted")


def test_signal():
    results = {
        'progress_count': 0,
        'success_called': False,
        'finished_called': False,
        'files': None
    }

    def on_progress(msg):
        results['progress_count'] += 1
        print(f"[Callback] Progress: {msg}")

    def on_success(files):
        results['success_called'] = True
        results['files'] = files
        print(f"[Callback] SUCCESS called with: {files}")

    def on_error(msg):
        print(f"[Callback] ERROR: {msg}")

    def on_finished():
        results['finished_called'] = True
        print("[Callback] Worker finished signal")

    def check_result():
        print(f"\n=== Test Results ===")
        print(f"Progress count: {results['progress_count']}")
        print(f"Success callback called: {results['success_called']}")
        print(f"Finished callback called: {results['finished_called']}")
        print(f"Files: {results['files']}")

        if results['success_called']:
            print("\n[OK] TEST PASSED: Signal works correctly!")
        else:
            print("\n[FAIL] TEST FAILED: Success callback was NOT called!")
            print("  This confirms the signal is not being delivered to the callback.")

        app.quit()

    app = QApplication.instance() or QApplication([])

    worker = TestWorker()
    worker.progress_msg.connect(on_progress)
    worker.finished_success.connect(on_success)
    worker.finished_error.connect(on_error)
    worker.finished.connect(on_finished)

    # 2秒后检查结果
    QTimer.singleShot(2000, check_result)

    worker.start()

    app.exec()


if __name__ == "__main__":
    test_signal()
