import sys
import os


def _get_asset_path(filename: str) -> str:
    """Get asset file path, works in both dev and PyInstaller frozen mode."""
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, 'ezReport', 'assets', filename)


def main():
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QIcon
    from ezReport.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # 设置应用图标
    icon_path = _get_asset_path('ezReport.ico')
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # 设置应用元数据
    app.setApplicationName("ezReport")
    app.setApplicationVersion("1.1.0")
    app.setOrganizationName("Alex Xu")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    if sys.argv[1:2] == ["--export-worker"]:
        # 子进程模式：exe 被自身 spawned 用于执行 SAP2000 导出
        # 避免 COM 与 Qt 主线程冲突
        if len(sys.argv) < 4:
            import json
            print(json.dumps({"type": "error", "msg": "用法: ezReport.exe --export-worker <model_path> <output_dir>"}))
            sys.exit(1)
        model_path = sys.argv[2]
        output_dir = sys.argv[3]
        from ezReport.core.sap2000_export_worker import export_data
        result = export_data(model_path, output_dir)
        sys.exit(0 if result else 1)
    else:
        main()
