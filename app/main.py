from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
import sys

ROOT_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.db import Database
from app.core.parser import parse_songci_text


APP_DIR = ROOT_DIR / "app"
DATA_DIR = APP_DIR / "data"
SOURCE_PATH = DATA_DIR / "source.txt"
ROOT_SOURCE_PATH = ROOT_DIR / "宋词导读作品选.txt"
DB_PATH = DATA_DIR / "poems.db"
IMPORT_VERSION = "parser-v4"


def ensure_database() -> Database:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not SOURCE_PATH.exists() and ROOT_SOURCE_PATH.exists():
        shutil.copyfile(ROOT_SOURCE_PATH, SOURCE_PATH)

    db = Database(DB_PATH)
    db.initialize()
    if SOURCE_PATH.exists():
        source_text = SOURCE_PATH.read_text(encoding="utf-8")
        source_hash = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
        if (
            db.get_metadata("source_hash") != source_hash
            or db.get_metadata("import_version") != IMPORT_VERSION
            or not db.list_poems()
        ):
            parsed = parse_songci_text(source_text)
            db.replace_parsed(parsed)
            db.set_metadata("source_hash", source_hash)
            db.set_metadata("import_version", IMPORT_VERSION)
    return db


def main() -> int:
    try:
        from PyQt6.QtWidgets import QApplication
        from app.ui.main_window import MainWindow
    except ModuleNotFoundError as exc:
        if exc.name == "PyQt6":
            print("PyQt6 is required. Install PyQt6 in your Python environment, then run again.")
            return 1
        raise

    app = QApplication(sys.argv)
    window = MainWindow(ensure_database(), APP_DIR)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
