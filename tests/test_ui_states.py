import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QPushButton, QSizePolicy

from app.core.db import Database
from app.core.parser import ParsedPoem, ParsedPoet, ParsedSongCi
from app.ui.drawer import Drawer
from app.ui.main_window import MainWindow
from app.ui.reader import ReaderView
from app.ui.sidebar import Sidebar
from app.ui.theme import font_tokens, load_stylesheet, resolved_theme_name, sanitize_font_size


def app() -> QApplication:
    instance = QApplication.instance()
    return instance if instance is not None else QApplication(sys.argv)


class UiStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = app()

    def test_poet_drawer_omits_duplicate_found_count(self):
        drawer = Drawer()
        drawer.show_poems(
            "范成大",
            [
                {
                    "id": 1,
                    "title": "南柯子",
                    "content": "怅望梅花驿，凝情杜若洲。",
                }
            ],
            "1 首词",
        )

        self.assertEqual(drawer.subtitle.text(), "1 首词")
        self.assertEqual(drawer.message.text(), "")

    def test_search_and_favorites_page_copy(self):
        drawer = Drawer()

        drawer.show_search(["怀古", "送别"])
        self.assertEqual(drawer.title.text(), "搜索")
        self.assertTrue(drawer.word_mode_button.isChecked())
        self.assertFalse(drawer.tag_mode_button.isChecked())
        self.assertEqual(drawer.subtitle.text(), "词语检索")
        self.assertEqual(drawer.message.text(), "输入作者、标题或正文关键词后点击搜索")
        self.assertFalse(drawer.search_input.isHidden())
        self.assertTrue(drawer.tag_list_widget.isHidden())

        drawer.show_tag_search()
        self.assertFalse(drawer.word_mode_button.isChecked())
        self.assertTrue(drawer.tag_mode_button.isChecked())
        self.assertEqual(drawer.subtitle.text(), "标签检索")
        self.assertTrue(drawer.search_input.isHidden())
        self.assertFalse(drawer.tag_list_widget.isHidden())
        self.assertEqual(drawer.tag_list_widget.count(), 2)

        drawer.show_tag_results("怀古", [{"id": 1, "title": "南柯子", "content": "怅望梅花驿。"}])
        self.assertEqual(drawer.title.text(), "标签检索")
        self.assertEqual(drawer.subtitle.text(), "标签：#怀古")
        self.assertEqual(drawer.message.text(), "找到 1 首词")

        drawer.show_favorites([])
        self.assertEqual(drawer.title.text(), "收藏")
        self.assertEqual(drawer.subtitle.text(), "0 首词")
        self.assertEqual(drawer.message.text(), "暂无收藏作品")

    def test_reader_switches_between_poet_profile_and_poem_view(self):
        reader = ReaderView()
        self.assertEqual(reader.content.sizePolicy().horizontalPolicy(), QSizePolicy.Policy.Expanding)
        self.assertLessEqual(reader.root_layout.count(), 2)

        reader.show_poet({"name": "无名氏", "dynasty": "两宋", "bio": ""}, 5)
        self.assertTrue(reader.original.isHidden())
        self.assertTrue(reader.notes.isHidden())

        reader.show_poem(
            {
                "id": 1,
                "title": "忆江南",
                "dynasty": "唐五代",
                "author_name": "白居易",
                "content": "江南好。",
                "notes": "",
                "translation": "",
                "is_favorite": 0,
            },
            [],
            None,
        )
        self.assertFalse(reader.original.isHidden())
        self.assertFalse(reader.notes_header.isHidden())
        self.assertTrue(reader.notes_title.isHidden())
        self.assertTrue(reader.notes.isHidden())
        self.assertTrue(reader.translation_title.isHidden())
        self.assertTrue(reader.translation.isHidden())
        self.assertTrue(reader.records_panel.isHidden())
        self.assertEqual(reader.notes_toggle_button.text(), "展开")
        self.assertFalse(hasattr(reader, "records_title"))
        self.assertEqual(reader.tags_title.text(), "标签")
        self.assertEqual(reader.note_title.text(), "笔记")
        self.assertEqual(reader.tags_title.objectName(), "SectionTitle")
        self.assertEqual(reader.note_title.objectName(), "SectionTitle")
        self.assertTrue(reader.tag_editor.isHidden())
        self.assertFalse(reader.add_tag_toggle_button.isHidden())
        self.assertFalse(reader.note_edit.isHidden())
        self.assertFalse(reader.save_note_button.isHidden())
        self.assertFalse(hasattr(reader, "edit_tags_button"))
        self.assertFalse(hasattr(reader, "edit_note_button"))
        self.assertEqual(reader.status.text(), "上次保存：暂无")
        self.assertEqual(reader.favorite_button.text(), "☆")
        self.assertEqual(reader.translation_title.text(), "翻译")

        poem = {
            "id": 1,
            "title": "忆江南",
            "dynasty": "唐五代",
            "author_name": "白居易",
            "content": "江南好。",
            "notes": "",
            "translation": "",
            "is_favorite": 1,
        }
        reader.show_poem(poem, [], None)
        self.assertEqual(reader.favorite_button.text(), "★")
        self.assertTrue(reader.notes_title.isHidden())

        reader._toggle_notes_tail()
        self.assertFalse(reader.notes_title.isHidden())
        self.assertFalse(reader.notes.isHidden())
        self.assertFalse(reader.translation_title.isHidden())
        self.assertFalse(reader.translation.isHidden())
        self.assertFalse(reader.records_panel.isHidden())
        self.assertEqual(reader.notes_toggle_button.text(), "收起")

    def test_reader_tag_chips_wrap_and_tag_input_is_normalized(self):
        reader = ReaderView()
        added: list[str] = []
        removed: list[str] = []
        reader.tag_added.connect(lambda _poem_id, tag: added.append(tag))
        reader.tag_removed.connect(lambda _poem_id, tag: removed.append(tag))
        reader.show_poem(
            {
                "id": 1,
                "title": "忆江南",
                "dynasty": "唐五代",
                "author_name": "白居易",
                "content": "江南好。",
                "notes": "",
                "translation": "",
                "is_favorite": 0,
            },
            ["怀古", "送别"],
            None,
        )

        self.assertEqual(reader.tag_buttons_layout.__class__.__name__, "FlowLayout")
        chip_buttons = reader.tag_buttons.findChildren(QPushButton)
        self.assertEqual([button.text() for button in chip_buttons], ["怀古  ×", "送别  ×"])
        self.assertTrue(reader.tag_editor.isHidden())

        reader.add_tag_toggle_button.click()
        self.assertFalse(reader.tag_editor.isHidden())
        self.assertTrue(reader.add_tag_toggle_button.isHidden())

        reader.cancel_tag_button.click()
        self.assertTrue(reader.tag_editor.isHidden())
        self.assertFalse(reader.add_tag_toggle_button.isHidden())

        reader.tag_input.setText("#怀古")
        reader._add_tag()
        self.assertEqual(added, [])

        reader.add_tag_toggle_button.click()
        reader.tag_input.setText("  新签  ")
        reader._add_tag()
        self.assertEqual(added, ["新签"])
        self.assertTrue(reader.tag_editor.isHidden())

        reader.add_tag_toggle_button.click()
        reader.tag_input.setText("#新签")
        reader._add_tag()
        self.assertEqual(added, ["新签"])

        chip_buttons[0].click()
        self.assertEqual(removed, ["怀古"])

    def test_reader_note_preview_enters_editor_and_cancel_discards_changes(self):
        reader = ReaderView()
        reader.show_poem(
            {
                "id": 1,
                "title": "忆江南",
                "dynasty": "唐五代",
                "author_name": "白居易",
                "content": "江南好。",
                "notes": "",
                "translation": "",
                "is_favorite": 0,
            },
            [],
            {"content": "saved note", "created_at": "2026-07-01T15:41:02"},
        )
        reader._toggle_notes_tail()

        self.assertTrue(reader.note_editor.isHidden())
        self.assertFalse(reader.note_preview.isHidden())
        self.assertEqual(reader.note_preview.text(), "saved note")
        self.assertEqual(reader.note_action_button.text(), "编辑笔记")
        self.assertFalse(reader.note_preview_status.isHidden())
        self.assertEqual(reader.note_preview_status.text(), "上次保存：2026-07-01T15:41:02")
        self.assertEqual(reader.status.text(), "上次保存：2026-07-01T15:41:02")

        reader.note_action_button.click()
        self.assertFalse(reader.note_editor.isHidden())
        self.assertTrue(reader.note_preview.isHidden())
        self.assertEqual(reader.note_edit.toPlainText(), "saved note")

        reader.note_edit.setPlainText("draft note")
        reader.cancel_note_button.click()

        self.assertTrue(reader.note_editor.isHidden())
        self.assertFalse(reader.note_preview.isHidden())
        self.assertEqual(reader.note_preview.text(), "saved note")

    def test_reader_note_save_returns_to_preview_and_empty_note_shows_empty_state(self):
        reader = ReaderView()
        saved: list[str] = []
        reader.note_saved.connect(lambda _poem_id, content: saved.append(content))
        reader.show_poem(
            {
                "id": 1,
                "title": "忆江南",
                "dynasty": "唐五代",
                "author_name": "白居易",
                "content": "江南好。",
                "notes": "",
                "translation": "",
                "is_favorite": 0,
            },
            [],
            None,
        )
        reader._toggle_notes_tail()

        self.assertTrue(reader.note_editor.isHidden())
        self.assertEqual(reader.note_preview.text(), "暂无笔记")
        self.assertEqual(reader.note_action_button.text(), "+ 添加笔记")

        reader.note_action_button.click()
        reader.note_edit.setPlainText("new note")
        reader._save_note()

        self.assertEqual(saved, ["new note"])
        self.assertTrue(reader.note_editor.isHidden())
        self.assertEqual(reader.note_preview.text(), "new note")
        self.assertEqual(reader.note_action_button.text(), "编辑笔记")

        reader.note_action_button.click()
        reader.note_edit.clear()
        reader._save_note()

        self.assertEqual(saved, ["new note", ""])
        self.assertTrue(reader.note_editor.isHidden())
        self.assertEqual(reader.note_preview.text(), "暂无笔记")
        self.assertEqual(reader.note_action_button.text(), "+ 添加笔记")

    def test_sidebar_orders_dynasties_and_keeps_settings_outside_tree(self):
        sidebar = Sidebar()
        sidebar.load_poets(
            [
                {"id": 2, "name": "李清照", "dynasty": "两宋", "bio": ""},
                {"id": 1, "name": "白居易", "dynasty": "唐五代", "bio": ""},
            ]
        )

        self.assertEqual(sidebar.tree.topLevelItem(0).text(0), "唐五代")
        self.assertEqual(sidebar.tree.topLevelItem(1).text(0), "两宋")
        self.assertEqual(sidebar.settings_button.text(), "⚙ 设置")

    def test_theme_resolution_accepts_explicit_and_auto_modes(self):
        self.assertEqual(resolved_theme_name("light"), "light")
        self.assertEqual(resolved_theme_name("dark"), "dark")
        self.assertIn(resolved_theme_name("auto"), {"light", "dark"})

    def test_font_size_is_sanitized_and_drives_qss_tokens(self):
        self.assertEqual(sanitize_font_size("11"), 12)
        self.assertEqual(sanitize_font_size("18"), 18)
        self.assertEqual(sanitize_font_size("30"), 22)
        self.assertEqual(sanitize_font_size("bad"), 14)

        tokens = font_tokens(16)
        self.assertEqual(tokens["@font-base"], "16px")
        self.assertEqual(tokens["@font-title"], "33px")
        self.assertEqual(tokens["@font-original"], "23px")

    def test_stylesheet_resolves_extended_color_tokens(self):
        for theme_name in ["light", "dark"]:
            qss = load_stylesheet(Path("app/assets/style.qss"), theme_name, 16)

            self.assertNotIn("@accent", qss)
            self.assertNotIn("-soft", qss)
            self.assertNotIn("@tag", qss)

        light_qss = load_stylesheet(Path("app/assets/style.qss"), "light", 16)
        self.assertIn("#E8F8F1", light_qss)
        self.assertIn("#16A36A", light_qss)

    def test_main_window_switches_search_favorites_and_poet_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "poems.db")
            db.initialize()
            db.import_parsed(
                ParsedSongCi(
                    poets=[ParsedPoet(name="范成大", dynasty="两宋", bio="范成大简介。")],
                    poems=[
                        ParsedPoem(
                            title="南柯子",
                            author_name="范成大",
                            dynasty="两宋",
                            content="怅望梅花驿，凝情杜若洲。",
                        )
                    ],
                )
            )
            db.add_tag(1, "怀古")
            window = MainWindow(db, Path("app"))
            self.assertEqual(window.windowTitle(), "词书")
            self.assertEqual(window.minimumSize(), window.maximumSize())
            self.assertGreaterEqual(window.reader.content.maximumWidth(), 900)
            self.assertFalse(window.reader.random_button.isHidden())

            window.load_poem(1)
            self.assertTrue(window.reader.random_button.isHidden())

            window._show_today()
            self.assertFalse(window.reader.random_button.isHidden())
            window._set_favorite(1, True)
            self.assertFalse(window.reader.random_button.isHidden())
            window._set_favorite(1, False)
            self.assertFalse(window.reader.random_button.isHidden())

            window._show_search()
            self.assertTrue(window.reader.isHidden())
            self.assertEqual(window.drawer.title.text(), "搜索")
            self.assertEqual(window.drawer.tag_list_widget.count(), 1)

            window._show_tag_results("怀古")
            self.assertTrue(window.reader.isHidden())
            self.assertEqual(window.drawer.subtitle.text(), "标签：#怀古")
            self.assertEqual(window.drawer.message.text(), "找到 1 首词")

            window._remove_tag(1, "怀古")
            window._show_search()
            self.assertEqual(window.drawer.tag_list_widget.count(), 0)

            window._show_favorites()
            self.assertTrue(window.reader.isHidden())
            self.assertEqual(window.drawer.message.text(), "暂无收藏作品")

            poet = db.list_poets()[0]
            window._show_poet_poems(poet["id"], poet["name"])
            self.assertFalse(window.reader.isHidden())
            self.assertEqual(window.reader.title.text(), "范成大")
            self.assertEqual(window.reader.original.text(), "范成大简介。")

    def test_reader_keeps_expanded_records_after_confirming_tag_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "poems.db")
            db.initialize()
            db.import_parsed(
                ParsedSongCi(
                    poets=[ParsedPoet(name="范成大", dynasty="两宋", bio="范成大简介。")],
                    poems=[
                        ParsedPoem(
                            title="南柯子",
                            author_name="范成大",
                            dynasty="两宋",
                            content="怅望梅花驿，凝情杜若洲。",
                        )
                    ],
                )
            )
            window = MainWindow(db, Path("app"))
            window.load_poem(1)
            window.reader._toggle_notes_tail()
            self.assertFalse(window.reader.records_panel.isHidden())

            window.reader.add_tag_toggle_button.click()
            window.reader.tag_input.setText("山水")
            window.reader._add_tag()

            self.assertFalse(window.reader.records_panel.isHidden())
            self.assertFalse(window.reader.notes.isHidden())
            self.assertEqual(window.reader.notes_toggle_button.text(), "收起")


if __name__ == "__main__":
    unittest.main()
