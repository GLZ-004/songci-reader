from __future__ import annotations

from pathlib import Path
from contextlib import closing
import shutil
import sqlite3


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DB = ROOT / "app" / "data" / "poems.db"
RELEASE_DB = ROOT / "dist" / "SongCi" / "app" / "data" / "poems.db"


def prepare_release_db(source_db: Path = SOURCE_DB, release_db: Path = RELEASE_DB) -> None:
    if not source_db.exists():
        raise FileNotFoundError(f"Source database not found: {source_db}")
    release_db.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_db, release_db)
    with closing(sqlite3.connect(release_db)) as conn, conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("DELETE FROM poem_tags")
        conn.execute("DELETE FROM tags")
        conn.execute("DELETE FROM favorites")
        conn.execute("DELETE FROM user_notes")
        conn.execute("DELETE FROM metadata WHERE key IN ('theme_mode', 'font_size')")


def main() -> int:
    prepare_release_db()
    print(RELEASE_DB)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
