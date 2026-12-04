import os
import shutil
import subprocess
import zipfile
from pathlib import Path
from PySide6.QtCore import QThread, Signal

class ExtractWorker(QThread):
    progress = Signal(int, int, str)  # percent, bytes_done, status
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(self, archive, destination):
        super().__init__()
        self.archive = str(archive)
        self.destination = str(destination)
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        try:
            Path(self.destination).mkdir(parents=True, exist_ok=True)
            suffix = Path(self.archive).suffix.lower()
            if suffix == ".zip":
                self._extract_zip()
            else:
                self._extract_with_7zip()
            if not self._cancel:
                self.finished_ok.emit(self.destination)
        except Exception as exc:
            self.failed.emit(str(exc))

    def _extract_zip(self):
        with zipfile.ZipFile(self.archive) as zf:
            infos = [i for i in zf.infolist() if not i.is_dir()]
            total = sum(i.file_size for i in infos) or 1
            done = 0
            for info in infos:
                if self._cancel:
                    return
                # Reject paths that would escape the selected destination.
                target = (Path(self.destination) / info.filename).resolve()
                root = Path(self.destination).resolve()
                if target != root and root not in target.parents:
                    raise ValueError(f"Небезопасный путь внутри архива: {info.filename}")
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, open(target, "wb") as dst:
                    while True:
                        if self._cancel:
                            return
                        chunk = src.read(1024 * 1024)
                        if not chunk:
                            break
                        dst.write(chunk)
                        done += len(chunk)
                        pct = min(99, int(done * 100 / total))
                        self.progress.emit(pct, done, "Распаковка ZIP")
            self.progress.emit(100, total, "Завершено")

    def _extract_with_7zip(self):
        exe = shutil.which("7z") or shutil.which("7za") or shutil.which("7zz")
        if not exe:
            raise RuntimeError(
                "Для RAR/7Z и многотомных архивов нужен 7-Zip. "
                "Установите 7-Zip и убедитесь, что команда 7z доступна в PATH."
            )
        cmd = [exe, "x", self.archive, f"-o{self.destination}", "-y", "-bsp1"]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, errors="replace")
        for line in proc.stdout:
            if self._cancel:
                proc.terminate()
                proc.wait()
                return
            line = line.strip()
            if "%" in line:
                import re
                match = re.search(r"(\d{1,3})%", line)
                if match:
                    pct = min(99, int(match.group(1)))
                    self.progress.emit(pct, 0, "Распаковка через 7-Zip")
        code = proc.wait()
        if code != 0:
            raise RuntimeError(f"7-Zip завершился с кодом {code}. Проверьте архив и свободное место.")
        self.progress.emit(100, 0, "Завершено")
