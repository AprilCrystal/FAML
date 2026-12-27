# FAML · Fuck Any Markup Language

**English** · [简体中文](README.zh-CN.md)

**Human-unreadable. Machine-inconvenient.**

I got tired of every config format ending in ML, so I wrote my own.
I noticed the problem halfway through naming it.

FAML is a lossless UTF-8 text codec. It replaces letters with numbers and repeated
text with directions to where you last saw it. Here's how it compresses three hellos.

| Line | Input | FAML |
| ---: | --- | --- |
| 1 | `hello` | `8 5 12 12 15` |
| 2 | `hello` | `1:L1S1E5` |
| 3 | `hello` | `1:L2S1E5` |

Line 3 refers you to line 2. Line 2 refers you to line 1.
If you've ever called customer support, you already know how to decode FAML.

## Reproduce a production incident in 30 seconds

Run this from the repository root with Python 3.11 or later. The demo uses only
the standard library, edits a copy in memory, and makes no network requests.

```console
python demo.py
```

Seven services share a cache in [cluster.toml](examples/cluster.toml). The first
line is simple enough.

```toml
host = "cache01.example.org"
```

Here's the same line after [encoding](examples/cluster.faml).

```text
8 15 19 20 63 82 63 65 3 1 3 8 5 53 54 77 5 24 1 13 16 12 5 77 15 18 7 65
```

The demo changes `54` to `55` in the **encoded** file. That's the digit `1`
becoming `2`. Line 4 copies line 1 with `1:L1S1E28`. Line 8 copies line 4
with `1:L4S1E28`. The rest follow suit.

```text
One byte changed in line 1: 54 -> 55
Default: cache01.example.org -> cache02.example.org
...
7/7 services redirected. TOML still valid.
Single point of failure. Distributed by design.
```

Editing the original TOML and encoding it again rebuilds the references.
This is considerably less exciting.

## Benchmarks we decided to publish anyway

| File | Original | FAML | Size multiplier | Round trip |
| --- | ---: | ---: | ---: | --- |
| [Our own pyproject.toml](pyproject.toml) | 335 B | [738 B](examples/pyproject.faml) | 2.20× | Byte-exact |
| [Seven services, one cache](examples/cluster.toml) | 448 B | [466 B](examples/cluster.faml) | 1.04× | Byte-exact |

## Try it on a file you have backed up

```console
python faml.py encode pyproject.toml my.faml
python faml.py decode my.faml restored.toml
python -m unittest -v
```

The CLI refuses to overwrite an existing file unless you pass `--force`.
Input and output must always be different files. The codec preserves comments,
blank lines, the UTF-8 BOM if present, and your exact choice of line endings,
including whether you ended the file with one.

FAML reads the whole file into memory. The decoder defaults to a limit of
4,000,000 Unicode code points, including line breaks. There's no checksum or
encryption. Anyone with a copy of `faml.py` can read your secrets.

## FAML 1 pocket reference

| Token | Meaning |
| --- | --- |
| 1–26 | a–z |
| 27–52 | A–Z |
| 53–62 | 0–9 |
| 63 | Space |
| 64–95 | Punctuation in ASCII order |
| `0:96E8` | Other characters use hexadecimal Unicode code points. This one is 雨 (rain). |
| `1:L6S3E9` | Copy decoded line 6, characters 3 through 9 inclusive. |

Separate tokens with one ASCII space. Count lines and characters from 1.
Each Unicode code point counts as one character. CR, LF, and CRLF pass through
unchanged. A reference must stay within one line and may point into the part
of the current line that's already been decoded.

The encoder scans left to right. If the next five characters have appeared
together before, it picks the most recent occurrence and extends the match
as far as possible without overlap. Copied text is fair game for later references.

An older match might be longer. Writing the literal characters might be cheaper.
FAML remains committed to its first bad decision.
