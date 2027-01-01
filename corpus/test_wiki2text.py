#!/usr/bin/env python3
import io
import unittest

from wiki2text import articles, sentences, simplify


class SentencesTest(unittest.TestCase):
    def check(self, text, *expected):
        self.assertEqual(list(sentences(text)), list(expected))

    def test_never_joins_across_removed_markup(self):
        self.check('定义<math>x</math>为一个集合。后面的句子保留。', '后面的句子保留。')
        self.check('高度约为{{convert|3|m}}左右。')

    def test_footnotes_are_transparent(self):
        self.check('北京是首都<ref name="a">注。</ref>，也是直辖市{{sfn|王|2001}}。',
                   '北京是首都，也是直辖市。')

    def test_links_show_their_label(self):
        self.check('[[北京市|北京]]是[[中国]]的[[首都#定义|首都]]。', '北京是中国的首都。')
        self.check('他用[[Python]]写了这个程序。', '他用Python写了这个程序。')
        self.check('[[File:a.jpg|thumb|[[北京]]的图片。]]这是正文的第一句。', '这是正文的第一句。')
        self.check('见[https://example.com/a 这个例子]的说明。', '见这个例子的说明。')

    def test_interlanguage_templates(self):
        self.check('他是{{le|图论|Graph theory}}的专家。', '他是图论的专家。')
        self.check('他是{{tsl|en|Graph theory|图论}}的专家。', '他是图论的专家。')

    def test_language_converter(self):
        self.check('这个-{zh-cn:软件;zh-tw:軟體}-很好用。', '这个软件很好用。')
        self.check('-{H|zh-cn:甲;zh-tw:乙}-这是正文内容。', '这是正文内容。')
        self.check('他在-{于}-家庄住了三年。', '他在于家庄住了三年。')

    def test_asides(self):
        self.check('北京（英语：{{lang|en|Beijing}}）是首都。', '北京是首都。')
        self.check('北京（旧称北平）是首都。', '北京（旧称北平）是首都。')

    def test_blocks(self):
        self.check('{{Infobox\n|名称=甲。\n|图={{x|y}}\n}}\'\'\'北京\'\'\'是一座城市。', '北京是一座城市。')
        self.check('{| class="wikitable"\n|表格里的一句话。\n|}\n表格后面的文字。', '表格后面的文字。')
        self.check('== 历史 ==\n* 列表项没有句号\n* 列表里的完整句子。', '列表里的完整句子。')

    def test_quotes_and_entities(self):
        self.check('他说：「你好，世界。」然后就离开了。', '他说：“你好，世界。”', '然后就离开了。')
        self.check('研究&amp;开发都很重要。', '研究&开发都很重要。')


class SimplifyTest(unittest.TestCase):
    def test_traditional(self):
        self.assertEqual(simplify('隨著時間推移，他活著回來，顯著提升。'),
                         '随着时间推移，他活着回来，显著提升。')

    def test_simplified_is_left_alone(self):
        self.assertEqual(simplify('他活着回来，显著提升。'), '他活着回来，显著提升。')


class ArticlesTest(unittest.TestCase):
    def test_skips_redirects_and_other_namespaces(self):
        page = '<page><ns>%d</ns>%s<revision><text>%s</text></revision></page>'
        xml = '<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.11/">%s</mediawiki>' % (
            page % (0, '<redirect title="x"/>', 'a') + page % (1, '', 'b') + page % (0, '', 'c'))
        self.assertEqual(list(articles(io.BytesIO(xml.encode()))), ['c'])


if __name__ == '__main__':
    unittest.main()
