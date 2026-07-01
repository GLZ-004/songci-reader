import unittest

from app.core.parser import ParsedPoem, ParsedPoet, ParsedSongCi
from tools import apply_audit_md_to_db as audit


class ApplyAuditMdToDbTests(unittest.TestCase):
    def test_parse_audit_blocks_reads_all_entries_by_default(self):
        if not audit.AUDIT_PATH.exists():
            self.skipTest("poems_audit.md has been removed after poem audit completion")
        corrections = audit.parse_audit_blocks()

        self.assertEqual(len(corrections), 263)
        self.assertEqual(corrections[-1]["id"], "263")

    def test_apply_corrections_appends_unmatched_audit_poem(self):
        parsed = ParsedSongCi(
            poets=[ParsedPoet(name="贺铸", dynasty="两宋", bio="")],
            poems=[
                ParsedPoem(
                    title="芳心苦（踏莎行）",
                    author_name="贺铸",
                    dynasty="两宋",
                    content="杨柳回塘。",
                )
            ],
        )
        corrections = [
            {
                "id": "999",
                "title": "半死桐（思越人，亦名鹧鸪天）",
                "dynasty": "两宋",
                "author_name": "贺铸",
                "content": "重过阊门万事非。",
                "notes": "无",
                "translation": "无",
            }
        ]

        corrected = audit.apply_corrections(parsed, corrections)

        self.assertEqual(len(corrected.poems), 2)
        appended = next(
            poem
            for poem in corrected.poems
            if poem.title == "半死桐（思越人，亦名鹧鸪天）"
        )
        self.assertEqual(appended.author_name, "贺铸")
        self.assertEqual(appended.title, "半死桐（思越人，亦名鹧鸪天）")
        self.assertEqual(appended.content, "重过阊门万事非。")
        self.assertEqual(appended.notes, "")
        self.assertEqual(appended.translation, "")

    def test_apply_corrections_keeps_audit_order_when_inserting_unmatched_poem(self):
        parsed = ParsedSongCi(
            poets=[ParsedPoet(name="贺铸", dynasty="两宋", bio="")],
            poems=[
                ParsedPoem(
                    title="芳心苦（踏莎行）",
                    author_name="贺铸",
                    dynasty="两宋",
                    content="杨柳回塘。",
                ),
                ParsedPoem(
                    title="行路难（小梅花）",
                    author_name="贺铸",
                    dynasty="两宋",
                    content="缚虎手。",
                ),
            ],
        )
        corrections = [
            {
                "id": "1",
                "title": "芳心苦（踏莎行）",
                "dynasty": "两宋",
                "author_name": "贺铸",
                "content": "杨柳回塘。",
                "notes": "无",
                "translation": "无",
            },
            {
                "id": "2",
                "title": "台城游（水调歌头）",
                "dynasty": "两宋",
                "author_name": "贺铸",
                "content": "南国本潇洒。",
                "notes": "无",
                "translation": "无",
            },
            {
                "id": "3",
                "title": "行路难（小梅花）",
                "dynasty": "两宋",
                "author_name": "贺铸",
                "content": "缚虎手。",
                "notes": "无",
                "translation": "无",
            },
        ]

        corrected = audit.apply_corrections(parsed, corrections)

        self.assertEqual(
            [poem.title for poem in corrected.poems],
            ["芳心苦（踏莎行）", "台城游（水调歌头）", "行路难（小梅花）"],
        )


if __name__ == "__main__":
    unittest.main()
