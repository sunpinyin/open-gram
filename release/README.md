# open-gram data files

This directory holds the data files that `sunpinyin-dictgen` downloads: the
newest `dict.utf8-*.tar.bz2` and `lm_sc.3gm.arpa-*.tar.bz2` by date.

`lm_sc.3gm.arpa-20270101` is a SunPinyin trigram language model in the ARPA
dialect read by `slmpack`. It goes with `dict.utf8-20131214`, which is the
`dict.utf8` that `data/dict.full` in this commit builds.

    tar xjf dict.utf8-20131214.tar.bz2
    tar xjf lm_sc.3gm.arpa-20270101.tar.bz2
    cp /path/to/SLM-inst.mk Makefile    # from sunpinyin doc/
    make && make install

## lm_sc.3gm.arpa-20270101: training text

5.3 GB of simplified Chinese, 1.12 billion words after segmentation:

- **Chinese Wikipedia**, `zhwiki-20261201-pages-articles.xml.bz2`, converted
  with `corpus/wiki2text.py`; every 100th article was held out for testing.
  Wikipedia text is licensed under CC BY-SA.
- **FineWeb-2**, Mandarin (`cmn_Hani`), `data/cmn_Hani/train/000_00000.parquet`,
  the first 3 GB of the output of `corpus/fineweb2text.py -n 3000000000`.
  FineWeb-2 is released under ODC-By 1.0 and is subject to Common Crawl's terms
  of use.

## Training

SunPinyin `a8eca49` (difanz/sunpinyin), which has the `slmprune` fix,
`doc/SLM-train.mk` with its default parameters:

    make JOBS=4 mmseg_trigram
    make JOBS=4 slm_trigram
    make JOBS=4 slm3_info lexicon3

That is one maximum-matching segmentation and one re-segmentation with the
first model. The model keeps 71,743 unigrams, 2,500,000 bigrams and 1,000,000
trigrams.

## Evaluation

Pinyin-to-hanzi character accuracy, 10,000 runs of in-lexicon words per test
set, each word typed with its most common reading, decoded with the same
lexicon:

| test set | 20140820 | 20270101 |
|---|---|---|
| Chinese Wikipedia, held-out articles | 82.2% | 91.8% |
| FineWeb-2 `cmn_Hani` test split | 86.1% | 91.9% |
| ChID (news and fiction) | 87.2% | 90.6% |
| TNEWS (news headlines) | 83.5% | 89.4% |
| iflytek (app descriptions) | 85.7% | 91.7% |
| CSL (paper abstracts) | 81.8% | 90.5% |

The previous release kept only 9 distinct words at the end of its trigrams,
because of the `slmprune` bug; this one keeps 43,640.

## License

`lm_sc.3gm.arpa` is licensed under the Creative Commons
Attribution-ShareAlike 4.0 International license, the successor of the
CC BY-SA 3.0 the earlier open-gram models were published under; see
[`LICENSE`](LICENSE) or https://creativecommons.org/licenses/by-sa/4.0/.

It was built from:

- text of the Chinese Wikipedia, by the Wikipedia contributors, licensed under
  CC BY-SA 4.0 (edits before June 2023: CC BY-SA 3.0);
- contains information from [FineWeb-2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2),
  which is made available under the
  [ODC Attribution License](https://opendatacommons.org/licenses/by/1-0/).

The word list, `data/dict.full` and the `dict.utf8` built from it, is under
the Apache License 2.0; see `data/dict_license`.

