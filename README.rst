open-gram
=========

open-gram is a project tries to collect lexicon and build n-gram dataset for NLP in Chinese. This project tries to leverage existing open source resources like crfpp and CC-CEDICT.

open-gram includes 4 parts
  - corpus collection
  - segmentation
  - (new) word extraction
  - n-gram info counting

corpus collection
=================

The scripts in ``corpus/`` turn open-licensed text into the ``corpus.utf8`` that
the SunPinyin SLM tools train on: simplified Chinese, one document per line,
complete sentences only::

    pip install -r corpus/requirements.txt
    corpus/wiki2text.py zhwiki-latest-pages-articles.xml.bz2 > wiki.utf8
    corpus/fineweb2text.py -n 3000000000 000_00000.parquet > web.utf8
    cat wiki.utf8 web.utf8 > corpus.utf8

- ``wiki2text.py`` reads a Chinese Wikipedia dump (CC BY-SA).
- ``fineweb2text.py`` reads the Mandarin part (``cmn_Hani``) of FineWeb-2,
  web text from Common Crawl, released under ODC-By 1.0 and subject to Common
  Crawl's terms of use. It adds the everyday language that Wikipedia lacks.

Training itself is done with the tools in SunPinyin; see ``doc/SLM-train.mk``
there.

segmentation
============

there two ways to segment tokens into words
   * tagging
   * matching

word extraction
===============


n-gram info counting
====================

