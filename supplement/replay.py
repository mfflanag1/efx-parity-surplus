"""Replay verification for Parity Matching and Surplus Thresholds (Theorem AH).

Default mode uses only the Python 3.10+ standard library (checks manifest and all
2,838 stored interval profiles across 10,457,498 directed comparisons).
Add --all (requires NetworkX) to also regenerate examples.jsonl, run direct Hall
matching comparisons, run forced barrier tests, and verify all adversarial regressions.
"""
import argparse
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import os
import subprocess as sp
import sys

base = Path(__file__).resolve().parent
root = base.parent
os.chdir(base)


def check_manifest():
    manifest = root / "SHA256SUMS"
    if not manifest.exists():
        return
    lines = manifest.read_text().splitlines()
    for row in lines:
        digest, path = row.split(None, 1)
        if sha256((root / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"digest mismatch: {path}")
    print(len(lines), "file digests matched", flush=True)


def run(script, out, *args):
    p = sp.run([sys.executable, "-B", script + ".py", *args], stdout=sp.PIPE, check=True)
    if out and Path(out).read_bytes() != p.stdout:
        raise ValueError(f"output mismatch: {script}")
    print(script, "matched" if out else "complete", flush=True)


def adversarial_regressions():
    from allocate import allocate, verify
    from prior import ag

    cases = [
        ("5-agent AG/AH j=1", 5, [31] * 4 + [15] * 5 + [16] * 2 + [0] * 4),
        ("6-agent s=5 j=4 projected AG", 6, [32] * 4 + [37] + [15] * 4 + [16] * 2 + [19, 22, 28, 25] + [0] * 2),
        ("6-agent s=6 j=4 projected wide AG", 6, [63] * 2 + [31] * 3 + [15] * 5 + [16] * 2 + [32] * 4 + [0] * 2),
        ("6-agent fixed-triple rival-visibility", 6, [63] * 5 + [32] * 2 + [34, 34, 36, 36, 40, 40, 48, 48] + [0] * 2),
    ]
    prices = [2, Fraction(5, 2), 3, 4, 5, 6, 7, 10, 10**10]
    for label, n, x in cases:
        for r in prices:
            B = allocate(n, x, r)
            verify(n, x, B, r)
    # Strengthened no-singleton check on wide core n=4, s=6, j=1 (room requires h>=3)
    xw = [13, 14, 0, 13, 14, 3, 3, 14, 13, 3, 0, 13, 14, 0]
    for r in [3, 4, 5, 6, Fraction(13, 2), 7, 10]:
        B = ag.core(4, xw, 6, Fraction(r), [])
        ag.verify(4, xw, B, Fraction(r))
        if r <= 6:
            assert min(map(len, B)) >= 2
    print("adversarial regressions passed (43 calls across all price regimes)", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()

    check_manifest()
    run("audit", "audit.log")
    if args.all:
        run("generate", "examples.jsonl")
        run("compare", "compare.log")
        run("barriers", "barriers.log")
        adversarial_regressions()
    check_manifest()
    print("PASS")
