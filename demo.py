"""An offline, in-memory outage simulator. No hosts are contacted."""

import tomllib
from pathlib import Path

from faml import CODES, decode, encode

ROOT = Path(__file__).resolve().parent


def roundtrip(path):
    raw = (ROOT / path).read_bytes()
    tomllib.loads(raw.decode())
    packed = encode(raw.decode())
    if decode(packed).encode() != raw:
        raise RuntimeError(f"{path}: round trip failed")
    size = len(packed.encode())
    print(f"{path}: {len(raw)} -> {size} bytes ({size / len(raw):.2f}x), byte-exact")
    return packed


def main():
    roundtrip("pyproject.toml")
    packed = roundtrip("examples/cluster.toml")
    before = tomllib.loads(decode(packed))
    first, sep, rest = packed.partition("\n")
    tokens = first.split()
    tokens[tokens.index(CODES["1"])] = CODES["2"]
    damaged = " ".join(tokens) + sep + rest
    if len(packed) != len(damaged) or sum(a != b for a, b in zip(packed, damaged)) != 1:
        raise RuntimeError("Expected a single-byte edit")
    after = tomllib.loads(decode(damaged))
    print(f"\nOne byte changed in line 1: {CODES['1']} -> {CODES['2']}")
    print(f"Default: {before['host']} -> {after['host']}")
    changed = 0
    for name, service in before["services"].items():
        new_host = after["services"][name]["host"]
        if new_host != service["host"]:
            changed += 1
            print(f"  {name:12} {service['host']} -> {new_host}")
    print(f"\n{changed}/{len(before['services'])} services redirected. TOML still valid.")
    print("Single point of failure. Distributed by design.")


if __name__ == "__main__":
    main()
