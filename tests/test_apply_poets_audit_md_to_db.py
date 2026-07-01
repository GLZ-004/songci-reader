import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.core.db import Database
from app.core.parser import ParsedPoet, ParsedSongCi
from tools import apply_poets_audit_md_to_db as audit


class ApplyPoetsAuditMdToDbTests(unittest.TestCase):
    def test_parse_poets_audit_reads_real_poet_entries_only(self):
        rows = audit.parse_poet_audit_blocks()

        self.assertEqual(len(rows), 70)
        self.assertEqual(rows[0]["id"], "1")
        self.assertEqual(rows[0]["name"], "敦煌曲子词")
        self.assertIn("敦煌遗书", rows[0]["bio"])

    def test_parse_poet_audit_prefers_suggested_bio_over_current_bio(self):
        text = """
### 1. 李白

- ID：1
- 朝代：唐五代
- 词人：李白
- 标记：无

**当前简介**

> 旧简介。

**校对建议**

- 校对状态：1
- 建议词人：
- 建议朝代：
- 建议简介：新简介。
- 处理建议：
- 备注：
""".strip()

        rows = audit.parse_poet_audit_text(text)

        self.assertEqual(rows[0]["bio"], "新简介。")

    def test_apply_poets_audit_updates_database_by_id(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "poems.db"
            db = Database(db_path)
            db.initialize()
            db.import_parsed(
                ParsedSongCi(
                    poets=[ParsedPoet(name="李白", dynasty="唐五代", bio="旧简介。")],
                    poems=[],
                )
            )
            rows = [
                {
                    "id": "1",
                    "name": "李白",
                    "dynasty": "唐五代",
                    "bio": "新简介。",
                }
            ]

            audit.apply_poet_updates(db_path, rows)

            with closing(sqlite3.connect(db_path)) as conn:
                self.assertEqual(
                    conn.execute("SELECT bio FROM poets WHERE id = 1").fetchone()[0],
                    "新简介。",
                )


if __name__ == "__main__":
    unittest.main()
