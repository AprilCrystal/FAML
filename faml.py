"""FAML 1. Human-unreadable. Machine-inconvenient."""

import argparse
import re
import string
from pathlib import Path

ALPHABET = string.ascii_letters + string.digits + " " + string.punctuation
CODES = {c: str(i) for i, c in enumerate(ALPHABET, 1)}
REFERENCE = re.compile(r"1:L([1-9][0-9]*)S([1-9][0-9]*)E([1-9][0-9]*)")
ESCAPE = re.compile(r"0:([0-9A-F]{1,6})")
MIN_MATCH = 5


def lines(text):
    """Treat only CR, LF and CRLF as physical line breaks."""
    start = 0
    for match in re.finditer(r"\r\n?|\n", text):
        yield text[start:match.start()], match[0]
        start = match.end()
    if start < len(text):
        yield text[start:], ""


def encode(text: str) -> str:
    # Keep the latest complete occurrence of each five-character prefix.
    previous = []
    latest = {}
    output = []
    for number, (line, ending) in enumerate(lines(text), 1):
        tokens = []
        pos = 0
        while pos < len(line):
            hit = latest.get(line[pos:pos + MIN_MATCH])
            if hit is None:
                char = line[pos]
                tokens.append(CODES.get(char) or f"0:{ord(char):X}")
                size = 1
            else:
                row, start = hit
                source = line if row == number else previous[row - 1]
                boundary = pos if row == number else len(source)
                size = MIN_MATCH
                while (pos + size < len(line) and start + size < boundary
                       and line[pos + size] == source[start + size]):
                    size += 1
                tokens.append(f"1:L{row}S{start + 1}E{start + size}")
            # Index even the text produced by references, including across tokens.
            for end in range(max(MIN_MATCH, pos + 1), pos + size + 1):
                latest[line[end - MIN_MATCH:end]] = (number, end - MIN_MATCH)
            pos += size
        previous.append(line)
        output.append(" ".join(tokens) + ending)
    return "".join(output)


def decode(text: str, *, limit: int = 4_000_000) -> str:
    """Decode up to limit Unicode characters, including line breaks."""
    previous = []
    output = []
    remaining = limit
    for number, (line, ending) in enumerate(lines(text), 1):
        current = []
        remaining -= len(ending)
        if remaining < 0:
            raise ValueError(f"line {number}: decoded size limit exceeded")
        for index, token in enumerate(line.split(" ") if line else (), 1):
            where = f"line {number}, token {index}"
            if ref := REFERENCE.fullmatch(token):
                if any(len(field) > 10 for field in ref.groups()):
                    raise ValueError(f"{where}: coordinate too large")
                row, start, end = map(int, ref.groups())
                if row > number:
                    raise ValueError(f"{where}: the future is not a valid source")
                source = current if row == number else previous[row - 1]
                if end > len(source) or end - start + 1 < MIN_MATCH:
                    raise ValueError(f"{where}: invalid reference {token}")
                if end - start + 1 > remaining:
                    raise ValueError(f"{where}: decoded size limit exceeded")
                piece = source[start - 1:end]
            elif match := ESCAPE.fullmatch(token):
                code = int(match[1], 16)
                if code > 0x10FFFF or 0xD800 <= code <= 0xDFFF or code in (10, 13):
                    raise ValueError(f"{where}: invalid Unicode escape")
                piece = chr(code)
            elif re.fullmatch(r"[1-9][0-9]?", token) and int(token) <= len(ALPHABET):
                piece = ALPHABET[int(token) - 1]
            else:
                raise ValueError(f"{where}: invalid token {token[:40]!r}")
            remaining -= len(piece)
            if remaining < 0:
                raise ValueError(f"{where}: decoded size limit exceeded")
            current.extend(piece)
        previous.append("".join(current))
        output.append(previous[-1] + ending)
    return "".join(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["encode", "decode"])
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("-f", "--force", action="store_true", help="overwrite existing output")
    args = parser.parse_args()
    try:
        if args.target.exists() and args.target.samefile(args.source):
            parser.error("input and output must be different files")
        data = args.source.read_bytes()
        codec = encode if args.operation == "encode" else decode
        result = codec(data.decode("utf-8")).encode("utf-8")
        with args.target.open("wb" if args.force else "xb") as target:
            target.write(result)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    ratio = f"{len(result) / len(data):.2f}x" if data else "empty"
    print(f"{len(data):,} -> {len(result):,} bytes ({ratio})")


if __name__ == "__main__":
    main()
