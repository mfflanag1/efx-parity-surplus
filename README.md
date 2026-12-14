# Parity Matching and Surplus Thresholds for Bi-Valued Chore EFX

**Author:** Maxwell Flanagan (Independent researcher, Brooklyn, NY, USA)  
**ORCID:** [0009-0004-0602-1440](https://orcid.org/0009-0004-0602-1440)  
**Manuscript:** [`efx-parity-surplus.pdf`](efx-parity-surplus.pdf) (10 pages) · [`manuscript.tex`](manuscript.tex) · [`supplement/README.md`](supplement/README.md)

**Status.** Preprint 1, 13 December 2026. This is an AI-assisted **pure hand proof** proposal (no finite census or computer-assisted case enumeration). No human specialist has refereed it, and no priority is claimed.

## Overview

For additive indivisible chores drawn from a common positive bi-valued pair $\{1, r\}$ ($r \ge 1$), let $m = 2n + s$ ($5 \le s \le n$), let $N(A)$ denote the union of chores cheap to agents in $A$, and let $\lambda = \min_{A \ne \varnothing} (|N(A)| - |A|)$ be the minimum cheap-neighborhood surplus.

1. **All-visible-counts surplus theorem (Theorem AH):** Whenever $\lambda \ge s - 1$, a complete EFX allocation exists for **every** feasible count of visible chores $L = |N(V)|$ and arbitrary distinct agent cost rows, computable in polynomial time for explicit chores and rational prices.
2. **General-graph parity gadget & Tutte–Berge exchanges (§4–§12):** For large visible counts ($L \ge n + 2s - 1$), an even-order general-graph gadget selects all triple and quadruple owners simultaneously. When no perfect matching exists, a Tutte–Berge maximizing deletion yields either private-stock components admitting cyclic reservation exchanges (with at most one deleted owner) or two separated components admitting exact side quotas.
3. **Self-contained pure-hand-proof dependencies (`supplement/prior/`):** Internal concentration projections and lower visible counts ($L \le n + 2s - 2$) invoke two bundled pure hand proofs—**Theorem AC** ($\lambda \ge s$, `prior/efx-lines.pdf`) and repaired **Theorem AG** ($\lambda \ge s - 1, L \le n + 2s - 2$, `prior/efx-canopy.pdf`)—requiring no finite census.

**Scope.** Theorem AH assumes a common positive bi-valued pair, $m = 2n + s$ with $5 \le s \le n$, and $\lambda \ge s - 1$. (For $s \le 4$, unrestricted existence with no surplus assumption is treated in [`mfflanag1/efx-four-extra-chores`](https://github.com/mfflanag1/efx-four-extra-chores).) Unrestricted arbitrary-population common-pair EFX, lower surpluses $\lambda < s - 1$, personalized cost pairs, and Pareto optimality remain open here.

## Where a referee can start

1. **Internal projection and core interface (§2–§3).** Check the smallest-maximizer projections ($c = 2$ and $c = 3$), the shift ceiling $d$, the AC no-singleton property at $2 \le l < b, b > (H-1)l$ or $l = 0$, and the repaired three-case $j = 1, \lambda \ge s$ argument in `supplement/prior/efx-canopy.pdf` (§15).
2. **Parity gadget & Tutte–Berge deletion analysis (§4–§8).** Check normalization to whole owners and deletion of all dummy vertices (§6), the exact deficiency identities for $d \ge t$ (§7) and $d < t$ (§8), and the exceptional excess-three configurations.
3. **Private-stock trimming, rotations, and separated sides (§9–§12).** Check local trimming, the fixed-triple singleton bound ($M_{\text{base}}(Z) \le 2$) in §10, the fixed-triple owner's exemption from rival-visibility exclusion in §11, and the separated-side quota interval in §12.

## Repository Layout

- `efx-parity-surplus.pdf` — Compiled standalone preprint.
- `manuscript.tex` — Self-contained LaTeX source.
- `build.sh` — Reproducible pdfLaTeX build script (checks log for warnings and bad boxes).
- `VERIFICATION.md` — Summary of the two rounds of independent Codex adversarial audits, repairs applied, and replayed checks.
- `supplement/` — Polynomial-time constructor `allocate.py`, bundled pure hand proofs and implementations (`prior/ac.py`, `prior/ag.py`, `prior/efx-lines.pdf`, `prior/efx-canopy.pdf`), independent standard-library interval verifier `audit.py`, direct Hall comparison `compare.py`, forced barrier suite `barriers.py`, and replay driver `replay.py`. See [`supplement/README.md`](supplement/README.md).
- `SHA256SUMS` — SHA-256 checksums for all repository files.
- `LICENSE` — MIT License.

## Reproduce

### Verify checksums and 2,838 stored interval profiles (Python 3.10+ standard library only)
```sh
shasum -a 256 -c SHA256SUMS
python3 -B supplement/replay.py
```
On Linux, replace `shasum -a 256 -c` with `sha256sum -c`.

### Full replay: regenerate examples, run Hall comparisons, barrier tests, and adversarial regressions
Requires Python 3.10+ and NetworkX:
```sh
python3 -B supplement/replay.py --all
```

### Build the PDF
Requires TeX Live with New TX fonts (`newtxtext`, `newtxmath`) and `microtype`:
```sh
sh build.sh
```

## Authorship, AI use and review

OpenAI Codex was used to develop the mathematical arguments, polynomial-time constructors, test harnesses, and initial proof notes. Separate read-only Codex sessions performed two rounds of independent adversarial referee audits across AC, AG, and AH, uncovering and verifying repairs for the AG §15 one-owner Hall bug, the AH fixed-triple rival-visibility over-check, and local proof clarifications (see [`VERIFICATION.md`](VERIFICATION.md)). Google Gemini (Antigravity) implemented the verified repairs, prepared the standalone preprint package, and verified reproducibility. The author takes full responsibility for the content.

No human specialist has refereed this proof, and no priority is claimed. Corrections and specific objections are welcome via [GitHub issues](https://github.com/mfflanag1/efx-parity-surplus/issues).

## Related repositories

- Main EFX research repository and research map: [mfflanag1/efx-for-chores](https://github.com/mfflanag1/efx-for-chores)
- Personalized four-agent EFX preprint: [mfflanag1/four-agent-efx](https://github.com/mfflanag1/four-agent-efx)
- Five-agent common-pair EFX preprint: [mfflanag1/five-agent-efx](https://github.com/mfflanag1/five-agent-efx)
- Arbitrary-population $m \le 2n + 4$ EFX preprint: [mfflanag1/efx-four-extra-chores](https://github.com/mfflanag1/efx-four-extra-chores)

## License

Code and supplementary verification materials are released under the [MIT License](LICENSE).
