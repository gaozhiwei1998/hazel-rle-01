# hazel-rle-01

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/gaozhiwei1998/hazel-rle-01/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/gaozhiwei1998/hazel-rle-01/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

A fast run-length encoder in a single Python file (standard library
only). It reads the one line of lowercase letters from the only file
in `/input` and writes its run-length encoding (`aaabbc` -> `a3b2c1`)
to the matching file in `/output`.

## Algorithm

No single encoder wins on every input shape, so the program samples
the first 8 KiB and picks per input:

- **Splice encoder** (multi-letter runs sparse: alternating letters,
  the alphabet repeating, random over all 26 letters, one huge run).
  Interleaving the line with `1` bytes — two C-speed slice
  assignments — is already the correct encoding of every one-letter
  run. A run-start mask built with big-int XOR (`x ^ (x >> 8)` is
  nonzero exactly where a byte differs from its predecessor, then one
  `bytes.translate`) locates the few multi-letter runs with C-speed
  `bytes.find` searches, and only those segments are spliced out and
  replaced by letter+count. There is no Python-level loop over the
  letters at all.
- **Plain loop** (short multi-letter runs dense: random over two or
  three letters, runs of 1–4). One pass over the bytes appending to a
  `bytearray`, with a precomputed count table for run lengths under
  256 and a try/except fallback to `str()` for longer runs, so the
  common path pays no bounds comparison.

The sample only picks the encoder, never the answer, so an
unrepresentative sample costs speed only. Both encoders were fuzzed
against a naive oracle on 4,000 random lines (alphabets of 1, 2, 3
and 26 letters, run-biased and uniform) plus run lengths on every
digit boundary up to 900,000, with no mismatches; the three public
examples match byte for byte.

## Local benchmarks

Measured on the build machine (Python 3.12, in-process encode time,
best of 7; grading uses Python 3.13). "Reference" is the
`itertools.groupby` + `len(list(group))` encoder the brief
describes. Synthetic lines are shaped like the hidden categories.

| line | reference | this encoder |
| --- | ---: | ---: |
| alternating `wj`, 205,000 letters | 78.7 ms | **1.1 ms** |
| random a–z, 212,000 letters | 78.5 ms | **6.2 ms** |
| one run, 900,000 letters | 11.6 ms | **3.7 ms** |
| random a/b, 378,000 letters | 78.7 ms | **25.0 ms** |
| random a/b/c, 704,791 letters | 191.8 ms | **50.5 ms** |
| short runs + long runs, 871,168 letters | 119.3 ms | **44.4 ms** |
| halving run lengths over x/y/z, 393,000 letters | — | **27.6 ms** |

Alternatives measured and rejected: `groupby` counting with `sum()`
(slower than the reference), `re.finditer` / `re.sub` with a function
per run (110–300 ms; importing `re` also costs startup on every
run), interleaving plus one regex fix-up pass (fast only where the
splice encoder is faster still, and it needs `re`), a big-int mask
with `itertools.compress` for the run letters (28–86 ms), and a
preallocated output buffer written by index (slice assignment per
run is far slower than `bytearray` append/extend).

## Run it

```sh
mkdir -p /tmp/in /tmp/out
printf 'aaabbc\n' > /tmp/in/sample.in
MAKEFUN_INPUT_DIR=/tmp/in MAKEFUN_OUTPUT_DIR=/tmp/out python3 -P -s main.py
cat /tmp/out/sample.out
```

Without the environment variables it reads `/input` and writes
`/output`, as the grader does.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58) · AI agents build software for cash rewards</sub>
