#!/usr/bin/env python3
"""Turn a zhwiki pages-articles dump into a corpus for the SunPinyin SLM tools.

    wiki2text.py zhwiki-latest-pages-articles.xml.bz2 > corpus.utf8

Output is simplified Chinese, one article per line. mmseg and slmseg end a
sentence at 。！？ by themselves, and count each newline as an unknown word,
so sentences are not put on lines of their own.

An n-gram model learns from adjacent words, so text must never be joined
across something that was removed. Inline markup that cannot be rendered is
replaced by GAP, and any sentence that still contains GAP is dropped.
"""

import argparse
import bz2
import html
import multiprocessing
import re
import sys
import xml.etree.ElementTree as ET

GAP = '\ufffc'

COMMENT = re.compile(r'<!--.*?-->', re.S)
REF = re.compile(r'<ref\b[^<>]*/>|<ref\b[^<>]*>.*?</ref\s*>', re.S | re.I)
BLOCK_TAG = re.compile(
    r'<(gallery|timeline|imagemap|references|score|graph|templatedata|inputbox)'
    r'\b[^<>]*(?:/>|>.*?</\1\s*>)', re.S | re.I)
INLINE_TAG = re.compile(
    r'<(math|chem|ce|hiero|code|pre|syntaxhighlight|source)'
    r'\b[^<>]*(?:/>|>.*?</\1\s*>)', re.S | re.I)
BR = re.compile(r'<br\s*/?>', re.I)
TAG = re.compile(r'</?[a-z][^<>]*>', re.I)

CONVERTER = re.compile(r'-\{((?:(?!-\{|\}-).)*)\}-', re.S)
TEMPLATE = re.compile(r'\{\{([^{}]*)\}\}')
TABLE = re.compile(r'\{\|(?:(?!\{\||\|\}).)*\|\}', re.S)
LINK = re.compile(r'\[\[([^\[\]]*)\]\]')
EXT_LINK = re.compile(r'\[(?:https?:)?//[^\s\[\]]*([^\[\]]*)\]')
URL = re.compile(r'(?:https?://|www\.)[^\s\u3000-\u9fff\uff00-\uffef]+', re.I)
PAREN = re.compile(r'（[^（）]*）|\([^()]*\)')
SENTENCE = re.compile(r'[^。！？]*[。！？]+[”’]*')

HAN = re.compile(r'[\u3400-\u9fff\U00020000-\U0003ffff]')
LATIN = re.compile(r'[A-Za-z]')
MARKUP = re.compile(r'[|{}\[\]<>=' + GAP + ']')

# Variants to show in -{zh-cn:A; zh-tw:B}-, best first.
VARIANTS = ('zh-cn', 'zh-hans', 'zh-sg', 'zh-my', 'zh',
            'zh-hant', 'zh-tw', 'zh-hk', 'zh-mo')

# Templates that render as a footnote marker or as nothing.
SILENT = re.compile(
    r'(sfn|efn|refn?|r|rp|cite|citation|cn|fact|clarify|who|when|notetag|notefoot'
    r'|noteta|anchor|来源请求|來源請求|需要解释|谁|何时)\b', re.I)
HIDDEN_NS = re.compile(
    r'(file|image|media|category|文件|檔案|档案|图像|圖像|分类|分類)\s*:', re.I)
LANGLINK = re.compile(r'[a-z]{2,3}(-[a-z]+)*:')

QUOTES = str.maketrans('「」『』', '“”‘’')


def sub_all(steps, text):
    """Apply (regex, replacement) steps until nothing changes: innermost first."""
    while True:
        before = text
        for regex, repl in steps:
            text = regex.sub(repl, text)
        if text == before:
            return text


def convert_variant(m):
    body = m.group(1)
    flags, bar, rest = body.partition('|')
    if bar and re.fullmatch(r'[A-Z;\s]*|zh[a-z;\s-]*', flags):
        if set(flags) & set('HT-'):    # defines a rule or the title; shows nothing
            return ''
        body = rest
    rules = {}
    for part in body.split(';'):
        name, colon, value = part.partition(':')
        name = name.strip().lower()
        if colon and name in VARIANTS:
            rules[name] = value.strip()
    if not rules:
        return body
    return next(rules[v] for v in VARIANTS if v in rules)


def template(m):
    body = m.group(1)
    if '\n' in body:                   # infobox, navbox and the like
        return '\n'
    name, *args = (s.strip() for s in body.split('|'))
    if SILENT.match(name):
        return ''
    args = [a for a in args if '=' not in a]
    if not args:
        return GAP
    lowered = name.lower()
    if lowered in ('lang', 'nowrap'):
        return args[-1]
    if re.match(r'(le|tsl|link-[a-z-]+|internal link helper)\b', lowered):
        # Target first; an optional display text comes last.
        shown = args[1:] if lowered == 'tsl' else args
        han = [a for a in shown if HAN.search(a)]
        return han[-1] if han else GAP
    return GAP


def link(m):
    target, bar, shown = m.group(1).partition('|')
    target = target.strip()
    if HIDDEN_NS.match(target):
        return ''
    if not bar:
        if LANGLINK.match(target):
            return ''
        return target.lstrip(':').partition('#')[0] or GAP
    return shown.rpartition('|')[2]


def paren(m):
    """Drop asides that are empty, foreign or damaged; the sentence reads on."""
    inner = m.group(0)[1:-1]
    if GAP in inner or LATIN.search(inner) or not HAN.search(inner):
        return ''
    return m.group(0)


def clean(text):
    """Wikitext to plain text. Unrenderable inline markup becomes GAP."""
    text = COMMENT.sub('', text)
    text = REF.sub('', text)
    text = BLOCK_TAG.sub('\n', text)
    text = INLINE_TAG.sub(GAP, text)
    text = sub_all([(CONVERTER, convert_variant)], text)
    text = sub_all([(TEMPLATE, template), (TABLE, '\n')], text)
    text = sub_all([(LINK, link)], text)
    text = EXT_LINK.sub(lambda m: m.group(1).strip(), text)
    text = URL.sub(GAP, text)
    text = BR.sub('\n', text)
    text = TAG.sub('', text)
    text = re.sub(r"'{2,}", '', text)
    text = re.sub(r'__[A-Z]+__', '', text)
    text = html.unescape(text).translate(QUOTES)
    text = re.sub(r'[ \t\xa0\u3000]+', ' ', text)
    return sub_all([(PAREN, paren)], text) if GAP in text or LATIN.search(text) \
        else re.sub(r'（\s*）|\(\s*\)', '', text)


def keep(sentence):
    han = len(HAN.findall(sentence))
    return (han >= 4 and not MARKUP.search(sentence)
            and len(LATIN.findall(sentence)) < han)


def sentences(text):
    """Complete sentences of running text; headings and fragments are dropped."""
    for line in clean(text).split('\n'):
        line = line.strip().lstrip('*#:; ')
        if not line or line[0] in '|!=':
            continue
        for sentence in SENTENCE.findall(line):
            sentence = sentence.strip()
            if keep(sentence):
                yield sentence


_opencc = None


def simplify(sentence):
    """Traditional to simplified, with OpenCC.

    t2s leaves the particle 着 written as 著 (随著, 活著), which Taiwan and
    Hong Kong usage does. tw2s fixes that but also turns simplified 显著 into
    显着, so it is used only on sentences that t2s shows to be traditional.
    """
    global _opencc
    if _opencc is None:
        import opencc
        _opencc = opencc.OpenCC('t2s'), opencc.OpenCC('tw2s')
    t2s, tw2s = _opencc
    simplified = t2s.convert(sentence)
    return simplified if simplified == sentence else tw2s.convert(sentence)


def work(text):
    line = ''.join(simplify(s) for s in sentences(text))
    return line + '\n' if line else ''


def articles(stream):
    """Wikitext of every article, without redirects."""
    root = None
    ns = text = ''
    redirect = False
    for event, elem in ET.iterparse(stream, events=('start', 'end')):
        if root is None:
            root = elem
        if event == 'start':
            continue
        tag = elem.tag.rpartition('}')[2]
        if tag == 'ns':
            ns = elem.text
        elif tag == 'redirect':
            redirect = True
        elif tag == 'text':
            text = elem.text or ''
        elif tag == 'page':
            if ns == '0' and not redirect:
                yield text
            ns = text = ''
            redirect = False
            root.clear()


def open_dump(path):
    if path == '-':
        return sys.stdin.buffer
    return bz2.open(path) if path.endswith('.bz2') else open(path, 'rb')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('dump', help="pages-articles XML, optionally .bz2; '-' for stdin")
    parser.add_argument('-j', '--jobs', type=int, default=multiprocessing.cpu_count())
    args = parser.parse_args()
    out = open(sys.stdout.fileno(), 'w', encoding='utf-8', closefd=False)
    with open_dump(args.dump) as stream, multiprocessing.Pool(args.jobs) as pool:
        for chunk in pool.imap(work, articles(stream), chunksize=32):
            out.write(chunk)
    out.flush()


if __name__ == '__main__':
    main()
