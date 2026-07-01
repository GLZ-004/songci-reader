import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.core.db import Database
from app.core.parser import ParsedPoem, ParsedPoet, ParsedSongCi
from tools import apply_translations_txt_to_db as translations


class ApplyTranslationsTxtToDbTests(unittest.TestCase):
    def test_parse_translation_text_extracts_direct_and_free_translation(self):
        text = """
1. 凤归云·闺怨 - 敦煌曲子词
直译：直译第一句。
意译：意译第一句。

2. 菩萨蛮 - 敦煌曲子词
直译：直译第二句。
意译：意译第二句。
""".strip()

        rows = translations.parse_translation_text(text)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].poem_id, 1)
        self.assertEqual(rows[0].title, "凤归云·闺怨")
        self.assertEqual(rows[0].author_name, "敦煌曲子词")
        self.assertEqual(rows[0].translation, "直译：直译第一句。\n\n意译：意译第一句。")

    def test_validate_order_rejects_mismatched_author(self):
        parsed = [
            translations.TranslationRow(
                poem_id=1,
                title="凤归云·闺怨",
                author_name="李白",
                direct="直译。",
                free="意译。",
            )
        ]
        db_rows = [{"id": 1, "title": "凤归云·闺怨", "author_name": "敦煌曲子词"}]

        with self.assertRaisesRegex(ValueError, "author mismatch"):
            translations.validate_order(parsed, db_rows)

    def test_validate_order_accepts_display_title_for_repeated_poem(self):
        parsed = [
            translations.TranslationRow(
                poem_id=4,
                title="定风波（又）",
                author_name="敦煌曲子词",
                direct="直译。",
                free="意译。",
            )
        ]
        db_rows = [{"id": 4, "title": "又", "author_name": "敦煌曲子词"}]

        translations.validate_order(parsed, db_rows)

    def test_validate_order_accepts_yanghua_title_variant(self):
        parsed = [
            translations.TranslationRow(
                poem_id=114,
                title="水龙吟·次韵章质夫杨花词",
                author_name="苏轼",
                direct="直译。",
                free="意译。",
            )
        ]
        db_rows = [{"id": 114, "title": "水龙吟·次韵章质夫扬花词", "author_name": "苏轼"}]

        translations.validate_order(parsed, db_rows)

    def test_apply_translations_updates_database(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "poems.db"
            db = Database(db_path)
            db.initialize()
            db.import_parsed(
                ParsedSongCi(
                    poets=[ParsedPoet(name="敦煌曲子词", dynasty="唐五代", bio="")],
                    poems=[
                        ParsedPoem(
                            title="凤归云·闺怨",
                            author_name="敦煌曲子词",
                            dynasty="唐五代",
                            content="征夫数载。",
                        )
                    ],
                )
            )
            parsed = [
                translations.TranslationRow(
                    poem_id=1,
                    title="凤归云·闺怨",
                    author_name="敦煌曲子词",
                    direct="直译。",
                    free="意译。",
                )
            ]

            translations.apply_translations(db_path, parsed)

            with closing(sqlite3.connect(db_path)) as conn:
                self.assertEqual(
                    conn.execute("SELECT translation FROM poems WHERE id = 1").fetchone()[0],
                    "直译：直译。\n\n意译：意译。",
                )


if __name__ == "__main__":
    unittest.main()
