import unittest

from app.ui.drawer import poem_row_label


class DrawerLabelTests(unittest.TestCase):
    def test_poem_row_label_uses_first_sentence_and_treats_comma_as_boundary(self):
        row = {
            "title": "点绛唇",
            "author_name": "王禹偁",
            "content": "雨恨云愁，江南依旧称佳丽。",
        }

        self.assertEqual(poem_row_label(row, show_author=False), "点绛唇（雨恨云愁）")
        self.assertEqual(poem_row_label(row, show_author=True), "点绛唇（雨恨云愁）  ·  王禹偁")


if __name__ == "__main__":
    unittest.main()
