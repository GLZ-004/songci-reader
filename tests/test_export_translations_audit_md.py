import unittest

from tools import export_translations_audit_md as export


class ExportTranslationsAuditMdTests(unittest.TestCase):
    def test_first_batch_has_50_nonempty_translations(self):
        self.assertEqual(len(export.FIRST_50_TRANSLATIONS), 50)
        self.assertTrue(all(text.strip() for text in export.FIRST_50_TRANSLATIONS.values()))

    def test_render_entry_includes_translation_and_review_fields(self):
        row = {
            "id": 1,
            "dynasty": "唐五代",
            "author_name": "敦煌曲子词",
            "title": "凤归云·闺怨",
            "content": "征夫数载，萍寄他邦。",
            "notes": "",
        }

        text = export.render_entry(row, "丈夫出征多年，漂泊在异乡。")

        self.assertIn("#### 1. 凤归云·闺怨", text)
        self.assertIn("**AI白话翻译初稿**", text)
        self.assertIn("> 丈夫出征多年，漂泊在异乡。", text)
        self.assertIn("- 建议翻译：", text)


if __name__ == "__main__":
    unittest.main()
