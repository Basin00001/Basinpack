import os
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QFrame, QProgressBar, QMessageBox, QLineEdit, QListWidget,
    QListWidgetItem, QStackedWidget, QComboBox, QInputDialog
)
from .extractor import ExtractWorker
from .torrent import TorrentWorker

STYLE = """
QMainWindow, QWidget { background: #080e1d; color: #eef3ff; font-family: 'Segoe UI'; font-size: 10pt; }
QFrame#sidebar { background: rgba(22, 30, 58, 220); border: 1px solid #344b88; border-radius: 20px; }
QFrame#panel { background: rgba(28, 39, 72, 185); border: 1px solid #536aab; border-radius: 18px; }
QLabel#brand { font-size: 30pt; font-weight: 700; letter-spacing: 1px; }
QLabel#muted { color: #aab8df; }
QPushButton { color: #edf3ff; background: rgba(66, 83, 135, 120); border: 1px solid #536aa9; border-radius: 12px; padding: 11px 16px; }
QPushButton:hover { background: rgba(57, 118, 205, 150); border-color: #42d9f4; }
QPushButton#primary { color: #071126; font-weight: 700; border: 0; padding: 14px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #20dfd6, stop:0.52 #5878ff, stop:1 #c14cf3); }
QPushButton#nav { text-align: left; padding: 13px; background: transparent; border: 1px solid transparent; }
QPushButton#nav:checked { background: rgba(75, 96, 170, 140); border: 1px solid #36d8f1; }
QLineEdit, QComboBox, QListWidget { background: rgba(7, 14, 31, 180); border: 1px solid #455b96; border-radius: 10px; padding: 10px; color: #eef3ff; }
QProgressBar { background: #26345c; border: 0; border-radius: 7px; height: 14px; text-align: center; }
QProgressBar::chunk { border-radius: 7px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #19d9df, stop:0.55 #5279ff, stop:1 #c44df1); }
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Basinpack")
        self.resize(1120, 720)
        self.setMinimumSize(900, 600)
        self.worker = None
        self.torrent_worker = None
        self.archive_path = ""
        self.games = []
        self._build()
        self.setStyleSheet(STYLE)

    def _build(self):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(16)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 20, 16, 16)
        logo = QLabel("𝓑")
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("font-size: 58pt; color: #8d68ff; font-family: 'Segoe Script';")
        side.addWidget(logo)
        for label in ["Главная", "Мои игры", "Архивы", "Настройки", "О программе"]:
            btn = QPushButton(label)
            btn.setObjectName("nav")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked=False, name=label: self.show_section(name))
            side.addWidget(btn)
            if label == "Главная":
                btn.setChecked(True)
        side.addStretch()
        status = QLabel("●  Готов к работе\n    Версия 0.2.0")
        status.setStyleSheet("color:#25e4c4; padding:12px; background:rgba(22,48,70,160); border:1px solid #3b6594; border-radius:12px;")
        side.addWidget(status)
        layout.addWidget(sidebar)

        content = QVBoxLayout()
        content.setSpacing(14)
        brand = QLabel("Basinpack")
        brand.setObjectName("brand")
        content.addWidget(brand)

        self.stack = QStackedWidget()
        self.home = self._home_page()
        self.games_page = self._list_page("Мои игры", "Здесь будут отображаться распакованные игры.")
        self.archives_page = self._list_page("Архивы", "Добавляйте архивы и отправляйте их на распаковку.")
        self.settings_page = self._settings_page()
        self.about_page = self._about_page()
        for page in [self.home, self.games_page, self.archives_page, self.settings_page, self.about_page]:
            self.stack.addWidget(page)
        content.addWidget(self.stack, 1)
        layout.addLayout(content, 1)

    def _panel(self):
        frame = QFrame()
        frame.setObjectName("panel")
        frame.setFrameShape(QFrame.StyledPanel)
        return frame

    def _home_page(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setSpacing(14)
        panel = self._panel()
        p = QVBoxLayout(panel)
        title = QLabel("Распаковка игрового архива")
        title.setStyleSheet("font-size:18pt;font-weight:600;")
        p.addWidget(title)
        self.file_label = QLabel("Архив не выбран")
        self.file_label.setObjectName("muted")
        p.addWidget(self.file_label)
        row = QHBoxLayout()
        self.percent_label = QLabel("Ожидание")
        self.percent_label.setStyleSheet("font-size:25pt;font-weight:700;")
        row.addWidget(self.percent_label)
        row.addStretch()
        self.size_label = QLabel("0 Б / —")
        self.size_label.setObjectName("muted")
        row.addWidget(self.size_label)
        p.addLayout(row)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        p.addWidget(self.progress)
        self.speed_label = QLabel("Скорость: —")
        self.speed_label.setObjectName("muted")
        p.addWidget(self.speed_label)
        self.destination = QLineEdit(str(Path.home() / "Games"))
        self.destination.setPlaceholderText("Папка назначения")
        p.addWidget(self.destination)
        actions = QHBoxLayout()
        choose = QPushButton("Выбрать архив")
        choose.clicked.connect(self.choose_archive)
        folder = QPushButton("Папка назначения")
        folder.clicked.connect(self.choose_destination)
        self.start_btn = QPushButton("Начать распаковку")
        self.start_btn.setObjectName("primary")
        self.start_btn.clicked.connect(self.start_extraction)
        actions.addWidget(choose)
        actions.addWidget(folder)
        actions.addWidget(self.start_btn)
        p.addLayout(actions)
        self.cancel_btn = QPushButton("Отменить")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_extraction)
        p.addWidget(self.cancel_btn, alignment=Qt.AlignRight)
        v.addWidget(panel)
        v.addStretch()
        return page

    def _list_page(self, title, hint):
        page = QWidget()
        v = QVBoxLayout(page)
        panel = self._panel()
        p = QVBoxLayout(panel)
        heading = QLabel(title)
        heading.setStyleSheet("font-size:20pt;font-weight:600;")
        p.addWidget(heading)
        desc = QLabel(hint)
        desc.setObjectName("muted")
        p.addWidget(desc)
        list_widget = QListWidget()
        p.addWidget(list_widget)
        if title == "Мои игры":
            self.games_list = list_widget
        else:
            self.archives_list = list_widget
            actions = QHBoxLayout()
            add = QPushButton("Добавить архив")
            add.setObjectName("primary")
            add.clicked.connect(self.choose_archive)
            torrent_file = QPushButton("Добавить .torrent")
            torrent_file.clicked.connect(self.choose_torrent)
            magnet = QPushButton("Добавить Magnet")
            magnet.clicked.connect(self.add_magnet)
            actions.addWidget(add)
            actions.addWidget(torrent_file)
            actions.addWidget(magnet)
            p.addLayout(actions)
            self.torrent_status = QLabel("BitTorrent: ожидание задачи")
            self.torrent_status.setObjectName("muted")
            p.addWidget(self.torrent_status)
            self.torrent_progress = QProgressBar()
            self.torrent_progress.setRange(0, 100)
            p.addWidget(self.torrent_progress)
            self.torrent_details = QLabel("0 Б / —     Скорость: —")
            self.torrent_details.setObjectName("muted")
            p.addWidget(self.torrent_details)
            self.torrent_destination = QLineEdit(str(Path.home() / "Downloads" / "Basinpack"))
            self.torrent_destination.setPlaceholderText("Папка загрузки торрентов")
            p.addWidget(self.torrent_destination)
            torrent_actions = QHBoxLayout()
            choose_download_folder = QPushButton("Папка загрузки")
            choose_download_folder.clicked.connect(self.choose_torrent_destination)
            self.stop_torrent_btn = QPushButton("Остановить загрузку")
            self.stop_torrent_btn.setEnabled(False)
            self.stop_torrent_btn.clicked.connect(self.cancel_torrent)
            torrent_actions.addWidget(choose_download_folder)
            torrent_actions.addWidget(self.stop_torrent_btn)
            p.addLayout(torrent_actions)
        v.addWidget(panel)
        return page

    def _settings_page(self):
        page = QWidget()
        v = QVBoxLayout(page)
        panel = self._panel()
        p = QVBoxLayout(panel)
        p.addWidget(QLabel("Настройки"))
        p.addWidget(QLabel("Папка по умолчанию для распаковки:"))
        self.default_folder = QLineEdit(str(Path.home() / "Games"))
        p.addWidget(self.default_folder)
        save = QPushButton("Применить")
        save.clicked.connect(lambda: self.destination.setText(self.default_folder.text()))
        p.addWidget(save)
        p.addStretch()
        v.addWidget(panel)
        return page

    def _about_page(self):
        page = QWidget()
        v = QVBoxLayout(page)
        panel = self._panel()
        p = QVBoxLayout(panel)
        p.addWidget(QLabel("Basinpack 0.2.0"))
        p.addWidget(QLabel("Лёгкий менеджер локальных игровых архивов."))
        p.addWidget(QLabel("ZIP распаковывается встроенными средствами Python. Для RAR/7Z используется установленный 7-Zip."))
        p.addStretch()
        v.addWidget(panel)
        return page

    def show_section(self, name):
        mapping = {"Главная":0, "Мои игры":1, "Архивы":2, "Настройки":3, "О программе":4}
        self.stack.setCurrentIndex(mapping[name])

    def choose_archive(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выберите архив", "", "Архивы (*.zip *.7z *.rar *.tar *.gz *.bz2);;Все файлы (*)")
        if path:
            self.archive_path = path
            self.file_label.setText(Path(path).name)
            self.archives_list.addItem(QListWidgetItem(path))

    def choose_torrent(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выберите файл .torrent", "", "Torrent (*.torrent)")
        if path:
            self.start_torrent(path)

    def add_magnet(self):
        value, ok = QInputDialog.getText(self, "Magnet-ссылка", "Вставьте magnet-ссылку:")
        if ok and value.strip():
            if not value.strip().lower().startswith("magnet:?"):
                QMessageBox.warning(self, "Basinpack", "Ссылка должна начинаться с magnet:?")
                return
            self.start_torrent(value.strip())

    def choose_torrent_destination(self):
        path = QFileDialog.getExistingDirectory(self, "Папка загрузки", self.torrent_destination.text())
        if path:
            self.torrent_destination.setText(path)

    def start_torrent(self, source):
        if self.torrent_worker and self.torrent_worker.isRunning():
            QMessageBox.information(self, "Basinpack", "Сначала остановите текущую BitTorrent-загрузку.")
            return
        destination = self.torrent_destination.text().strip()
        if not destination:
            QMessageBox.warning(self, "Basinpack", "Укажите папку загрузки.")
            return
        self.torrent_worker = TorrentWorker(source, destination)
        self.torrent_worker.progress.connect(self.on_torrent_progress)
        self.torrent_worker.finished_ok.connect(self.on_torrent_finished)
        self.torrent_worker.failed.connect(self.on_torrent_failed)
        self.stop_torrent_btn.setEnabled(True)
        self.torrent_status.setText("Подключение к BitTorrent-сети…")
        self.torrent_worker.start()

    def on_torrent_progress(self, percent, done, total, speed, state):
        self.torrent_progress.setValue(percent)
        total_text = self._fmt(total) if total else "размер определяется"
        self.torrent_details.setText(f"{self._fmt(done)} / {total_text}     Скорость: {speed}")
        self.torrent_status.setText(f"Состояние: {state}")

    def on_torrent_finished(self, folder):
        self.stop_torrent_btn.setEnabled(False)
        self.torrent_status.setText("Загрузка завершена. Файлы сохранены в выбранную папку.")
        self.archives_list.addItem(QListWidgetItem(f"Загружено через BitTorrent — {folder}"))
        QMessageBox.information(self, "Basinpack", "Загрузка завершена. Выберите полученный архив для распаковки.")

    def on_torrent_failed(self, message):
        self.stop_torrent_btn.setEnabled(False)
        self.torrent_status.setText("Ошибка BitTorrent-загрузки")
        QMessageBox.critical(self, "Ошибка загрузки", message)

    def cancel_torrent(self):
        if self.torrent_worker and self.torrent_worker.isRunning():
            self.torrent_worker.cancel()
            self.torrent_status.setText("Остановка загрузки…")
            self.stop_torrent_btn.setEnabled(False)

    def choose_destination(self):
        path = QFileDialog.getExistingDirectory(self, "Куда распаковать", self.destination.text())
        if path:
            self.destination.setText(path)

    def start_extraction(self):
        if not self.archive_path:
            QMessageBox.information(self, "Basinpack", "Сначала выберите архив.")
            return
        dest = self.destination.text().strip()
        if not dest:
            QMessageBox.warning(self, "Basinpack", "Укажите папку назначения.")
            return
        self.worker = ExtractWorker(self.archive_path, dest)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished_ok.connect(self.on_finished)
        self.worker.failed.connect(self.on_failed)
        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.worker.start()

    def cancel_extraction(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.percent_label.setText("Отмена…")

    def on_progress(self, percent, done, status):
        self.progress.setValue(percent)
        self.percent_label.setText(f"{percent}%")
        if done:
            self.size_label.setText(f"{self._fmt(done)} распаковано")
        self.speed_label.setText(status)

    def on_finished(self, destination):
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.percent_label.setText("Готово")
        self.games_list.addItem(QListWidgetItem(f"{Path(self.archive_path).stem} — {destination}"))
        QMessageBox.information(self, "Basinpack", "Распаковка завершена.")

    def on_failed(self, message):
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        QMessageBox.critical(self, "Ошибка распаковки", message)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(2500)
        if self.torrent_worker and self.torrent_worker.isRunning():
            self.torrent_worker.cancel()
            self.torrent_worker.wait(2500)
        event.accept()

    @staticmethod
    def _fmt(value):
        return f"{value / (1024**3):.2f} ГБ" if value >= 1024**3 else f"{value / (1024**2):.1f} МБ"
