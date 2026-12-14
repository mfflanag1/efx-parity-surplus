# Verification Supplement — Parity Matching and Surplus Thresholds (Theorem AH)

Theorem AH is a **pure hand proof** (no finite enumeration). This supplement contains the polynomial-time constructor, its two bundled pure-hand-proof core dependencies (AC and repaired AG), independent interval verification, direct Hall matching comparisons, forced barrier tests, and adversarial regressions.

## Files

- `allocate.py` — Polynomial-time constructor for Theorem AH (requires NetworkX).
- `prior/ac.py`, `prior/efx-lines.pdf` — Bundled Theorem AC ($\lambda \ge s$) pure hand proof (13 pp.) and polynomial-time implementation.
- `prior/ag.py`, `prior/efx-canopy.pdf` — Bundled repaired Theorem AG ($\lambda \ge s-1, j \le s-2$) pure hand proof (23 pp.) and polynomial-time implementation.
- `audit.py`, `examples.jsonl`, `audit.log` — Independent standard-library verifier checking 2,838 labelled profiles across 26,306 intervals/rays and 10,457,498 directed deletion comparisons.
- `compare.py`, `compare.log` — Direct Hall matching decision comparisons across 5,571 tests (5,480 feasible, 91 obstructions).
- `barriers.py`, `barriers.log` — 151 constructed barrier patterns (106 maximizing deletions and 45 non-maximizing `special few` fixtures exercising `avoid special`).
- `generate.py` — Regenerates `examples.jsonl` deterministically.
- `replay.py` — End-to-end replay driver including adversarial counterexample regressions.

## Commands

Run from the repository root:

```sh
# Standard library only (Python 3.10+): verify checksums and 2,838 stored interval profiles
python3 -B supplement/replay.py

# Full check (requires NetworkX): regenerate examples, run Hall comparisons, barrier tests, and adversarial regressions
python3 -B supplement/replay.py --all
```
