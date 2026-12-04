"""BitTorrent download worker for legally distributable files."""
from pathlib import Path
import time

from PySide6.QtCore import QThread, Signal


class TorrentWorker(QThread):
    progress = Signal(int, int, int, str, str)  # percent, done, total, speed, state
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(self, source: str, destination: str):
        super().__init__()
        self.source = source.strip()
        self.destination = str(Path(destination).expanduser().resolve())
        self._cancel = False
        self._handle = None
        self._session = None

    def cancel(self):
        self._cancel = True
        if self._handle is not None:
            try:
                self._handle.pause()
            except Exception:
                pass

    def run(self):
        try:
            try:
                import libtorrent as lt
            except ImportError as exc:
                raise RuntimeError(
                    "BitTorrent-модуль не установлен. Переустановите Basinpack "
                    "из актуальной сборки или установите зависимости проекта."
                ) from exc

            Path(self.destination).mkdir(parents=True, exist_ok=True)
            self._session = lt.session()
            self._session.listen_on(49152, 49252)

            if self.source.lower().startswith("magnet:"):
                params = lt.parse_magnet_uri(self.source)
            else:
                torrent_path = Path(self.source)
                if not torrent_path.is_file() or torrent_path.suffix.lower() != ".torrent":
                    raise ValueError("Выберите корректный файл .torrent или magnet-ссылку.")
                params = lt.add_torrent_params()
                params.ti = lt.torrent_info(str(torrent_path))

            params.save_path = self.destination
            self._handle = self._session.add_torrent(params)

            while not self._cancel:
                status = self._handle.status()
                total = int(getattr(status, "total_wanted", 0) or 0)
                done = int(getattr(status, "total_wanted_done", 0) or 0)
                rate = int(getattr(status, "download_rate", 0) or 0)
                percent = int(done * 100 / total) if total else 0
                speed = self._format_speed(rate)
                state = str(getattr(status, "state", "Загрузка"))
                self.progress.emit(min(percent, 100), done, total, speed, state)
                if bool(getattr(status, "is_seeding", False)) or (total and done >= total):
                    self.progress.emit(100, total, total, speed, "Загрузка завершена")
                    self.finished_ok.emit(self.destination)
                    return
                time.sleep(1)

            if self._handle is not None:
                self._handle.pause()
        except Exception as exc:
            self.failed.emit(str(exc))

    @staticmethod
    def _format_speed(value: int) -> str:
        units = ["Б/с", "КБ/с", "МБ/с", "ГБ/с"]
        amount = float(value)
        index = 0
        while amount >= 1024 and index < len(units) - 1:
            amount /= 1024
            index += 1
        return f"{amount:.1f} {units[index]}"
