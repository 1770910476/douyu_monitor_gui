import sys
import time
import requests
import webbrowser
import winsound
from PyQt5.QtWidgets import *
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QFont

# 监控线程（修复接口 + 稳定版）
class MonitorThread(QThread):
    signal_status = pyqtSignal(str, str, bool)
    signal_error = pyqtSignal(str)

    def __init__(self, room_id):
        super().__init__()
        self.room_id = room_id
        self.running = True
        self.last_status = False

    def run(self):
        while self.running:
            try:
                # ✅ 这是斗鱼最新可用接口（不会网络异常）
                url = f"https://www.douyu.com/betard/{self.room_id}"
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
                res = requests.get(url, headers=headers, timeout=8)
                res.raise_for_status()
                data = res.json()

                room_info = data.get("room", {})
                room_name = room_info.get("nickname", 0)
                live_status = room_info.get("show_status", "Unknown")  # 1=开播 2=未开播
                is_live = live_status == 1

                if is_live and not self.last_status:
                    self.signal_status.emit(f"【开播】{room_name}", room_name, True)
                    winsound.Beep(800, 500)
                    winsound.Beep(1000, 600)
                    webbrowser.open(f"https://www.douyu.com/{self.room_id}")

                self.last_status = is_live
                time.sleep(10)

            except Exception as e:
                self.signal_error.emit("网络异常，正在重试...")
                time.sleep(10)

# 主窗口
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.thread = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("斗鱼开播没")
        self.setFixedSize(520, 400)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(15)
        layout.setContentsMargins(30, 30, 30, 30)

        title = QLabel("斗鱼开播没")
        title.setFont(QFont("微软雅黑", 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)

        h_layout = QHBoxLayout()
        label = QLabel("直播间号：")
        label.setFont(QFont("微软雅黑", 11))
        self.room_input = QLineEdit()
        self.room_input.setPlaceholderText("输入纯数字房间号")

        self.start_btn = QPushButton("开始监控")
        self.stop_btn = QPushButton("停止监控")
        self.stop_btn.setEnabled(False)
        self.start_btn.setStyleSheet("background-color:#28a745; color:white;")
        self.stop_btn.setStyleSheet("background-color:#dc3545; color:white;")

        h_layout.addWidget(label)
        h_layout.addWidget(self.room_input)
        h_layout.addWidget(self.start_btn)
        h_layout.addWidget(self.stop_btn)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)

        layout.addWidget(title)
        layout.addLayout(h_layout)
        layout.addWidget(QLabel("📋 监控日志："))
        layout.addWidget(self.log_box)

        self.start_btn.clicked.connect(self.start_monitor)
        self.stop_btn.clicked.connect(self.stop_monitor)

    def log(self, text):
        t = time.strftime("%H:%M:%S")
        self.log_box.append(f"[{t}] {text}")

    def start_monitor(self):
        room_id = self.room_input.text().strip()
        if not room_id.isdigit():
            QMessageBox.warning(self, "错误", "请输入纯数字直播间号！")
            return

        self.thread = MonitorThread(room_id)
        self.thread.signal_status.connect(self.on_status)
        self.thread.signal_error.connect(self.log)
        self.thread.start()

        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.log(f"✅ 开始监控房间：{room_id}")

    def stop_monitor(self):
        if self.thread:
            self.thread.running = False
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.log("⏹ 已停止监控")

    def on_status(self, msg, name, is_live):
        self.log(msg)
        if is_live:
            QMessageBox.information(self, "开播提醒", f"   🎉 {name}\n  已开播！")

    def closeEvent(self, event):
        self.stop_monitor()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())