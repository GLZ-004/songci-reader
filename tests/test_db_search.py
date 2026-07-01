import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.core.db import Database
from app.core.parser import ParsedPoem, ParsedPoet, ParsedSongCi
from app.core.search import search_poems


def sample_parsed() -> ParsedSongCi:
    return ParsedSongCi(
        poets=[
            ParsedPoet(name="白居易", dynasty="唐五代", bio="字乐天。"),
            ParsedPoet(name="王禹偁", dynasty="两宋", bio="宋初诗人。"),
        ],
        poems=[
            ParsedPoem(
                title="忆江南",
                author_name="白居易",
                dynasty="唐五代",
                content="江南好，风景旧曾谙。",
                notes="[旧曾谙]：从前很熟悉。",
                translation="",
            ),
            ParsedPoem(
                title="点绛唇",
                author_name="王禹偁",
                dynasty="两宋",
                content="雨恨云愁，江南依旧称佳丽。",
                notes="",
                translation="",
            ),
        ],
        warnings=[],
    )


class DatabaseSearchTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "poems.db"

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_database_initializes_schema_and_import_is_idempotent(self):
        db = Database(self.db_path)
        db.initialize()
        db.import_parsed(sample_parsed())
        db.import_parsed(sample_parsed())

        self.assertEqual(len(db.list_poets()), 2)
        self.assertEqual(len(db.list_poems()), 2)
        self.assertEqual(db.get_poem(1)["translation"], "")
        self.assertEqual(db.get_poet(1)["bio"], "字乐天。")

    def test_database_favorites_tags_notes_and_daily_recommendation(self):
        db = Database(self.db_path)
        db.initialize()
        db.import_parsed(sample_parsed())

        db.set_favorite(1, True)
        db.set_favorite(1, True)
        self.assertEqual([row["id"] for row in db.list_favorites()], [1])
        db.set_favorite(1, False)
        self.assertEqual(db.list_favorites(), [])

        db.add_tag(1, "豪放")
        db.add_tag(1, "豪放")
        db.add_tag(2, "怀古")
        self.assertEqual(db.list_tags(), ["怀古", "豪放"])
        self.assertEqual(db.list_tags_for_poem(1), ["豪放"])
        self.assertEqual([row["id"] for row in db.list_poems_by_tag("豪放")], [1])
        db.remove_tag(1, "豪放")
        self.assertEqual(db.list_tags_for_poem(1), [])
        self.assertEqual(db.list_poems_by_tag("豪放"), [])
        self.assertEqual(db.list_tags(), ["怀古"])

        db.save_note(1, "读到江南。")
        self.assertEqual(db.get_note(1)["content"], "读到江南。")

        first = db.get_daily_recommendation(date(2026, 6, 30))["id"]
        second = db.get_daily_recommendation(date(2026, 6, 30))["id"]
        self.assertEqual(first, second)

    def test_random_recommendation_can_exclude_current_poem(self):
        db = Database(self.db_path)
        db.initialize()
        db.import_parsed(sample_parsed())

        random_poem = db.get_random_recommendation(exclude_id=1)

        self.assertIsNotNone(random_poem)
        self.assertEqual(random_poem["id"], 2)

    def test_word_search_matches_author_title_and_content_and_ignores_empty_query(self):
        db = Database(self.db_path)
        db.initialize()
        db.import_parsed(sample_parsed())

        self.assertEqual([row["title"] for row in search_poems(db, "忆江南")], ["忆江南"])
        self.assertEqual([row["title"] for row in search_poems(db, "雨恨云愁")], ["点绛唇"])
        self.assertEqual([row["title"] for row in search_poems(db, "白居易")], ["忆江南"])
        self.assertEqual(search_poems(db, "   "), [])

    def test_word_search_does_not_match_user_tags(self):
        db = Database(self.db_path)
        db.initialize()
        db.import_parsed(sample_parsed())
        db.add_tag(2, "怀古")

        self.assertEqual(search_poems(db, "怀古"), [])
        self.assertEqual([row["title"] for row in db.list_poems_by_tag("怀古")], ["点绛唇"])

    def test_poem_lists_include_content_for_display_labels(self):
        db = Database(self.db_path)
        db.initialize()
        db.import_parsed(sample_parsed())

        bai = db.list_poets()[0]
        self.assertIn("content", db.list_poems_by_poet(bai["id"])[0])
        self.assertIn("content", db.list_poems()[0])
        self.assertIn("content", search_poems(db, "雨恨云愁")[0])


if __name__ == "__main__":
    unittest.main()
