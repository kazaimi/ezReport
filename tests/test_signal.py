"""
测试信号和线程是否正常工作
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget, QMessageBox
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
            time.sleep(0.5)

        self.success = True
        self.exported_files = ["file1.csv", "file2.csv"]
        print(f"[Worker] Finished, emitting signal with files: {self.exported_files}")
        self.finished_success.emit(self.exported_files)
        print("[Worker] Signal emitted")


class TestWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Signal Test")
        self.setGeometry(100, 100, 400, 200)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self.btn = QPushButton("Start Test")
        self.btn.clicked.connect(self.start_test)
        layout.addWidget(self.btn)

        self.worker = None

    def start_test(self):
        print("[UI] Starting test...")
        self.btn.setEnabled(False)
        self.btn.setText("Running...")

        self.worker = TestWorker()
        self.worker.progress_msg.connect(self.on_progress)
        self.worker.finished_success.connect(self.on_success)
        self.worker.finished_error.connect(self.on_error)
        self.worker.finished.connect(self.on_finished)
        self.worker.start()

    def on_progress(self, msg):
        print(f"[UI] Progress: {msg}")

    def on_success(self, files):
        print(f"[UI] SUCCESS callback called with: {files}")
        self.btn.setEnabled(True)
        self.btn.setText("Start Test")
        QMessageBox.information(self, "Success", f"Files: {files}")

    def on_error(self, msg):
        print(f"[UI] ERROR callback called: {msg}")
        self.btn.setEnabled(True)
        self.btn.setText("Start Test")

    def on_finished(self):
        print("[UI] Worker finished signal")
        # 备用检查
        QTimer.singleShot(100, self.check_result)

    def check_result(self):
        print(f"[UI] Check result: btn enabled = {self.btn.isEnabled()}")
        if not self.btn.isEnabled() and self.worker:
            print("[UI] Button still disabled, manually handling...")
            if self.worker.success:
                self.on_success(self.worker.exported_files)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TestWindow()
    window.show()
    sys.exit(app.exec())
