# open-gram data files

This directory holds the data files that `sunpinyin-dictgen` downloads: the
newest `dict.utf8-*.tar.bz2` and `lm_sc.3gm.arpa-*.tar.bz2` by date.

`lm_sc.3gm.arpa-20270102` is a SunPinyin trigram language model in the ARPA
dialect read by `slmpack`. It goes with `dict.utf8-20131214`, which is the
`dict.utf8` that `data/dict.full` in this commit builds.

    tar xjf dict.utf8-20131214.tar.bz2
    tar xjf lm_sc.3gm.arpa-20270102.tar.bz2
    cp /path/to/SLM-inst.mk Makefile    # from sunpinyin doc/
    make && make install

It is about twice the size of `lm_sc.3gm.arpa-20270101`, which is kept here:
the `lm_sc.t3g` built from it is 85 MB instead of 39 MB.

## lm_sc.3gm.arpa-20270102: training text

5.0 GB of simplified Chinese, 1.10 billion words after segmentation:

- **FineWeb-2**, Mandarin (`cmn_Hani`), `data/cmn_Hani/train/000_00000.parquet`,
  the first 4.5 GB of the output of `corpus/fineweb2text.py -n 4500000000`.
  FineWeb-2 is released under ODC-By 1.0 and is subject to Common Crawl's terms
  of use.
- **Chinese Wikipedia**, 505 MB: `20231101.zh/train-00001-of-00006.parquet` and
  `train-00003-of-00006.parquet` of the `wikimedia/wikipedia` dataset on
  Hugging Face, converted with `corpus/fineweb2text.py`; the last 5,000
  articles of the output were held out for testing. Wikipedia text is licensed
  under CC BY-SA.

Wikipedia is a tenth of the text, where it was 43% for 20270101. More of it
makes the model better at encyclopedic text and worse at everything else.

## Training

SunPinyin `3d2ad39` (difanz/sunpinyin), `doc/SLM-train.mk`, keeping twice as
many bigrams and three times as many trigrams as its default:

    K='SLM3_KEEP=100000 5000000 3000000'
    make JOBS=4 "$K" mmseg_trigram
    make JOBS=4 "$K" slm_trigram
    make JOBS=4 "$K" slm3_info lexicon3

That is one maximum-matching segmentation and one re-segmentation with the
first model. The model keeps 73,734 unigrams, 5,000,000 bigrams and 3,000,000
trigrams, with 58,831 distinct words at the end of its trigrams.

## Evaluation

Pinyin-to-hanzi character accuracy, measured with `eval/harness` of SunPinyin
in mode `run`: 4,000 sentences per test set, every run of in-lexicon words
typed with the most common reading of each word and decoded with the same
lexicon.

| test set | 20270101 | 20270102 |
|---|---|---|
| TNEWS (news headlines) | 89.30% | 91.27% |
| FineWeb-2 `cmn_Hani` test split | 90.69% | 92.22% |
| iflytek (app descriptions) | 92.40% | 93.95% |
| ChID (news and fiction) | 90.28% | 91.56% |
| CSL (paper abstracts) | 89.59% | 90.45% |
| Chinese Wikipedia, held-out articles | 90.39% | 89.26% |

The Wikipedia articles of the last row were held out from 20270102 only; the
dump 20270101 was trained on contains them.

Decoding a run takes 10 to 15% longer with the larger model.

For 20270101 against the release before it, 20140820, see the history of this
file.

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

