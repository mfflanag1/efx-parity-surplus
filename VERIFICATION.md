# Verification and Release Notes — Preprint 1 (13 December 2026)

This document records the two rounds of independent adversarial Codex audits performed on Theorem AC, Theorem AG, and Theorem AH, the exact repairs incorporated before Preprint 1 (`v1.0`), and the verification checks replayed for release.

## Repairs applied after independent adversarial audits

1. **Bundled AG §15 ($j = 1, \lambda \ge s$ one-owner Hall bug):** Round 1 of independent adversarial auditing (two separate Codex sessions on `parity/` and `lines/`+`canopy/`) found that the original claim in AG §15 ("For $j = 1$ and $\lambda \ge s$ the long demands on any one owner fit directly") was false, with explicit 5-agent (`x = [31]*4 + [15]*5 + [16]*2 + [0]*4`) and 6-agent (`x = [32]*4 + [37] + [15]*4 + [16]*2 + [19,22,28,25] + [0]*2` and `x = [63]*2 + [31]*3 + [15]*5 + [16]*2 + [32]*4 + [0]*2`) counterexamples. Repaired via the three-case construction ($h \ge s+1 \to$ AC core lemma; $h \le s$ with root $\to$ distinguished owner; $h \le s$ rootless $\to$ two-block owners $u, v$ preserving pile length $\ge 2$) in both `supplement/prior/ag.py` and `supplement/prior/efx-canopy.pdf`. Round 2 of independent Codex re-auditing verified the repair exhaustively over all **229,814 eligible 3- and 4-agent mask multisets** (3,071,576 constructor calls, 0 failures) and structured tests up to 27 agents.
2. **Bundled AG `one()` representative search:** Updated `prior/ag.py` to test every member `skip` of each candidate tight block $H$ (rather than only `min(H)`), aligning implementation with the proof; tightened prose in `RETURN.md` and `CHECKS.md` of `efx-canopy.pdf`.
3. **AH Section 11 & `allocate.py` (fixed-triple rival-visibility check):** Round 2 of independent Codex re-auditing found that `allocate.py:232–234` and Section 11 asserted that no rival sees all of any rotated pile, which failed on 87 of 90 fresh fixed-triple profiles (e.g., `x = [63]*5 + [32]*2 + [34,34,36,36,40,40,48,48] + [0]*2`) even though the allocation is already EFX because the fixed-triple owner's cheap triple leaves cost $2$ against every rival pile of length $\ge 2$. Repaired by exempting `l != skip` in `allocate.py:233` and stating the exact justification in Section 11 (`manuscript.tex`).
4. **AH Sections 3, 10, and 13 clarifications:** Restricted $M'(Z) \le |Z| + 1$ to proper $Z$ in Section 3; explicitly derived the fixed-triple singleton bound $M_{\text{base}}(Z) = 1 + b - g(A) \le 2$ in Section 10; distinguished the 106 maximizing barriers from the 45 non-maximizing `special few` fixtures in Section 13.

## Checks replayed on 13 December 2026

- **Stored interval audit (`supplement/audit.py`):** 2,838 labelled profiles across 26,306 intervals/rays and 10,457,498 directed deletion comparisons (standard library only).
- **Direct Hall comparisons (`supplement/compare.py`):** 5,571 tests (5,480 feasible, 91 obstructions), 100% agreement.
- **Barrier suite (`supplement/barriers.py`):** All 151 constructed barriers passed.
- **Adversarial regressions (`supplement/replay.py --all`):** All four counterexample families above (36 calls across prices $2$ through $10^{10}$) plus the strengthened wide-core no-singleton check (`n = 4, s = 6, j = 1` across 7 prices) passed.
- **PDF build (`sh build.sh`):** Compiled cleanly on TeX Live 2026 (zero LaTeX warnings, zero overfull/underfull boxes, deterministic rebuild verified byte for byte).

## Scope of verification

Theorem AH, Theorem AC, and repaired Theorem AG are pure hand proofs; the code and test suites verify the polynomial-time constructors and sampled allocations. Independent AI-assisted adversarial review is distinct from human specialist peer review or formal proof-assistant verification.
