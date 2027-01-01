#!/usr/bin/env python3
import unittest

from fineweb2text import work


class WorkTest(unittest.TestCase):
    def test_keeps_sentences_only(self):
        text = '首页 / 联系我们\n这款手机的电池很耐用，我用了两年。\n电话：13923216273。\n详见www.example.com的说明页面。'
        self.assertEqual(work(text), ['这款手机的电池很耐用，我用了两年。'])

    def test_simplifies_traditional(self):
        self.assertEqual(work('他們隨著人群走進車站。'), ['他们随着人群走进车站。'])


if __name__ == '__main__':
    unittest.main()
