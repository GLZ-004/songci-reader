import unittest
from pathlib import Path

from app.core.parser import parse_songci_text


SAMPLE_TEXT = """
===== Page 1 =====

唐五代词选 .......................... 1
白居易 ......................................... 5
*忆江南（江南好） ............................................ 5

===== Page 18 =====

 5
白居易
白居易（772—846），字乐天。唐代诗人。

忆江南
江南好，风景旧曾谙。日出江花红胜火，春来江水绿如蓝。能不忆江南。
江南忆，最忆是杭州。山寺月中寻桂子，郡亭枕上看潮头。何日更重游。
[旧曾谙]：从前很熟悉。
【附录】
《白氏长庆集》有相关记载。

刘禹锡
刘禹锡（772—842），字梦得。

忆江南
和乐天春词，依《忆江南》曲拍为句。
春去也，多谢洛城人。弱柳从风疑举袂，丛兰裛露似沾巾。独坐亦含嚬。
[裛]：同“浥”，打湿。
""".strip()


class ParserTests(unittest.TestCase):
    def test_parse_songci_text_extracts_poets_poems_notes_and_empty_translation(self):
        parsed = parse_songci_text(SAMPLE_TEXT)

        self.assertEqual([poet.name for poet in parsed.poets], ["白居易", "刘禹锡"])
        self.assertEqual(parsed.poets[0].dynasty, "唐五代")
        self.assertIn("唐代诗人", parsed.poets[0].bio)

        self.assertEqual(len(parsed.poems), 2)
        first = parsed.poems[0]
        self.assertEqual(first.title, "忆江南")
        self.assertEqual(first.author_name, "白居易")
        self.assertIn("江南好", first.content)
        self.assertIn("旧曾谙", first.notes)
        self.assertIn("附录", first.notes)
        self.assertEqual(first.translation, "")

    def test_parse_songci_text_skips_toc_page_markers_and_page_numbers(self):
        parsed = parse_songci_text(SAMPLE_TEXT)
        joined = "\n".join(poem.content + "\n" + poem.notes for poem in parsed.poems)

        self.assertNotIn("===== Page", joined)
        self.assertNotIn("..........................", joined)
        self.assertNotIn("\n 5\n", joined)

    def test_parse_real_source_has_many_poems(self):
        source = Path(__file__).resolve().parents[1] / "宋词导读作品选.txt"
        parsed = parse_songci_text(source.read_text(encoding="utf-8"))

        self.assertGreater(len(parsed.poets), 20)
        self.assertGreater(len(parsed.poems), 100)
        self.assertTrue(
            any(poem.title == "点绛唇" and "雨恨云愁" in poem.content for poem in parsed.poems)
        )

    def test_parse_real_source_keeps_appendix_text_out_of_poem_content(self):
        source = Path(__file__).resolve().parents[1] / "宋词导读作品选.txt"
        parsed = parse_songci_text(source.read_text(encoding="utf-8"))

        yufu = next(
            poem
            for poem in parsed.poems
            if poem.author_name == "张志和" and poem.title == "渔父"
        )
        self.assertIn("西塞山边白鹭飞", yufu.content)
        self.assertNotIn("吴曾《能改斋漫录》", yufu.content)
        self.assertIn("吴曾《能改斋漫录》", yufu.notes)

        yiqine = next(
            poem
            for poem in parsed.poems
            if poem.author_name == "李白" and poem.title == "忆秦娥"
        )
        self.assertNotIn("乐游原]：古苑名", yiqine.content)
        self.assertIn("乐游原]：古苑名", yiqine.notes)

    def test_parse_real_source_removes_pdf_line_wraps_from_content_and_notes(self):
        source = Path(__file__).resolve().parents[1] / "宋词导读作品选.txt"
        parsed = parse_songci_text(source.read_text(encoding="utf-8"))

        yiqine = next(
            poem
            for poem in parsed.poems
            if poem.author_name == "李白" and poem.title == "忆秦娥"
        )
        self.assertNotIn("\n", yiqine.content)
        self.assertNotIn("\n", yiqine.notes)
        self.assertIn("乐游原上清秋节", yiqine.content)
        self.assertIn("善吹箫，能致孔雀白鹤于庭", yiqine.notes)

    def test_parse_real_source_combines_tune_title_and_subtitle(self):
        source = Path(__file__).resolve().parents[1] / "宋词导读作品选.txt"
        parsed = parse_songci_text(source.read_text(encoding="utf-8"))

        qingyuan = next(
            poem
            for poem in parsed.poems
            if poem.author_name == "辛弃疾" and poem.title == "青玉案·元夕"
        )
        self.assertTrue(qingyuan.content.startswith("东风夜放花千树"))
        self.assertNotIn("[花千树][星如雨]", qingyuan.content)
        self.assertIn("[花千树][星如雨]", qingyuan.notes)

        zhuyingtai = next(
            poem
            for poem in parsed.poems
            if poem.author_name == "辛弃疾" and poem.title == "祝英台近·晚春"
        )
        self.assertTrue(zhuyingtai.content.startswith("宝钗分"))
        self.assertIn("[桃叶渡]", zhuyingtai.notes)

    def test_parse_real_source_includes_dunhuang_quzici_as_poet_group(self):
        source = Path(__file__).resolve().parents[1] / "宋词导读作品选.txt"
        parsed = parse_songci_text(source.read_text(encoding="utf-8"))

        dunhuang = next(poet for poet in parsed.poets if poet.name == "敦煌曲子词")
        self.assertEqual(dunhuang.dynasty, "唐五代")
        self.assertIn("敦煌莫高窟藏经洞", dunhuang.bio)

        poems = [poem.title for poem in parsed.poems if poem.author_name == "敦煌曲子词"]
        self.assertEqual(poems[:5], ["凤归云·闺怨", "菩萨蛮", "定风波", "又", "感皇恩"])

    def test_parse_real_source_includes_anonymous_poet_group(self):
        source = Path(__file__).resolve().parents[1] / "宋词导读作品选.txt"
        parsed = parse_songci_text(source.read_text(encoding="utf-8"))

        anonymous = next(poet for poet in parsed.poets if poet.name == "无名氏")
        self.assertEqual(anonymous.dynasty, "两宋")
        self.assertEqual(anonymous.bio, "")

        poems = [poem.title for poem in parsed.poems if poem.author_name == "无名氏"]
        self.assertEqual(poems[:5], ["九张机", "青玉案", "水调歌头", "长相思", "青玉案"])
        self.assertFalse(any(poem.title == "无名氏·九张机" for poem in parsed.poems))

    def test_parse_real_source_keeps_first_poem_after_bio_without_blank_line(self):
        source = Path(__file__).resolve().parents[1] / "宋词导读作品选.txt"
        parsed = parse_songci_text(source.read_text(encoding="utf-8"))

        self.assertTrue(
            any(
                poem.author_name == "李白"
                and poem.title == "菩萨蛮"
                and "平林漠漠烟如织" in poem.content
                for poem in parsed.poems
            )
        )
        self.assertTrue(
            any(
                poem.author_name == "皇甫松"
                and poem.title == "梦江南"
                and "兰烬落" in poem.content
                for poem in parsed.poems
            )
        )


if __name__ == "__main__":
    unittest.main()
