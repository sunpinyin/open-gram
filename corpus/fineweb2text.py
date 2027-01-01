#!/usr/bin/env python3
"""Turn FineWeb-2 cmn_Hani parquet files into a corpus for the SunPinyin SLM tools.

    fineweb2text.py 000_00000.parquet ... > corpus.utf8

FineWeb-2 (https://huggingface.co/datasets/HuggingFaceFW/fineweb-2) is
released under ODC-By 1.0 and is also subject to Common Crawl's terms of use.

Output is simplified Chinese, one document per line. Only complete sentences
of running text are kept, so menus, listings and other page furniture are
dropped, and a sentence seen before is not written again.
"""

import argparse
import hashlib
import multiprocessing
import re
import sys

import pyarrow.parquet as pq

from wiki2text import HAN, SENTENCE, keep, simplify

URL_OR_MAIL = re.compile(r'https?://|www\.|\.com|\.cn\b|@[\w-]+\.', re.I)
# Digits and Latin letters in a row: phone numbers, prices, product codes.
CODE = re.compile(r'[0-9A-Za-z]{9,}')


def good(sentence):
    return (keep(sentence) and not URL_OR_MAIL.search(sentence)
            and not CODE.search(sentence)
            and len(HAN.findall(sentence)) >= 0.6 * len(sentence))


def work(text):
    out = []
    for line in text.split('\n'):
        for sentence in SENTENCE.findall(line.strip()):
            sentence = sentence.strip()
            if good(sentence):
                out.append(simplify(sentence))
    return out


def documents(paths):
    for path in paths:
        for batch in pq.ParquetFile(path).iter_batches(batch_size=1024, columns=['text']):
            yield from batch.column(0).to_pylist()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('parquet', nargs='+')
    parser.add_argument('-n', '--max-bytes', type=int, default=0,
                        help='stop after writing about this many bytes')
    parser.add_argument('-j', '--jobs', type=int, default=multiprocessing.cpu_count())
    args = parser.parse_args()
    out = open(sys.stdout.fileno(), 'w', encoding='utf-8', closefd=False)
    seen = set()
    written = 0
    with multiprocessing.Pool(args.jobs) as pool:
        for sentences in pool.imap(work, documents(args.parquet), chunksize=64):
            line = []
            for sentence in sentences:
                digest = hashlib.blake2b(sentence.encode(), digest_size=8).digest()
                if digest not in seen:
                    seen.add(digest)
                    line.append(sentence)
            if line:
                line = ''.join(line) + '\n'
                out.write(line)
                written += len(line.encode())
                if args.max_bytes and written >= args.max_bytes:
                    pool.terminate()
                    break
    out.flush()


if __name__ == '__main__':
    main()
