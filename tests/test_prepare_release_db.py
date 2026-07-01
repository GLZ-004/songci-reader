import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.core.db import Database
from app.core.parser import ParsedPoem, ParsedPoet, ParsedSongCi
from tools.prepare_release_db import prepare_release_db


class PrepareReleaseDbTests(unittest.TestCase):
    def test_prepare_release_db_keeps_translations_and_removes_user_data(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            source_db = root / "source.db"
            release_db = root / "release" / "poems.db"
            db = Database(source_db)
            db.initialize()
            db.import_parsed(
                ParsedSongCi(
                    poets=[ParsedPoet(name="王禹偁", dynasty="两宋", bio="简介。")],
                    poems=[
                        ParsedPoem(
                            title="点绛唇",
                            author_name="王禹偁",
                            dynasty="两宋",
                            content="雨恨云愁。",
                            notes="注释。",
                            translation="直译：翻译。\n\n意译：翻译。",
                        )
                    ],
                )
            )
            db.set_favorite(1, True)
            db.add_tag(1, "江南")
            db.save_note(1, "personal note")
            db.set_metadata("theme_mode", "dark")

            prepare_release_db(source_db, release_db)

            with closing(sqlite3.connect(release_db)) as conn:
                self.assertEqual(
                    conn.execute("SELECT translation FROM poems WHERE id = 1").fetchone()[0],
                    "直译：翻译。\n\n意译：翻译。",
                )
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM favorites").fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM tags").fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM user_notes").fetchone()[0], 0)
                self.assertIsNone(
                    conn.execute("SELECT value FROM metadata WHERE key = 'theme_mode'").fetchone()
                )


if __name__ == "__main__":
    unittest.main()
