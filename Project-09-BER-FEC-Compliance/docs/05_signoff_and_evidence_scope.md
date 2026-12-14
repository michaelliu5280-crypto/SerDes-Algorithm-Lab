# 5. Compliance-style closure and evidence scope

The original Phase 9.6 requirements are explicitly project-specific teaching targets, not any IEEE, PCIe, Ethernet or CXL specification. The final report combines results from distinct models: rounded Project 08 slicer statistics, a simple low-pass waveform phase sweep, a simplified CDR plus static bathtub lookup, and separate FEC error-count experiments. It is a methodology demonstration, not end-to-end 112 Gbps product sign-off.

| Item | Requirement | Closure result | Status |
|---|---|---|---|
| Vertical margin | Q ≥ 3.0 | 6.1693 (middle eye) | PASS |
| Horizontal margin | ≥.150 UI at BER 1e-3 | .176511 UI | PASS |
| BER-qualified JTOL proxy | Meet six teaching points | All six last PASS points meet mask | PASS |
| IID FEC proxy | residual BER ≤1e-5 | 4.33e-6 (historical near .01 pre-BER) | PASS |
| Burst FEC proxy | residual BER ≤1e-5 | 1.002e-3 (historical near .001 pre-BER) | FAIL |

Original overall label: **PASS WITH OPEN RISK**. The code explicitly treats the first four rows as mandatory and the burst row as an open risk. This is a project decision rule, not a claim that all requirements were met. For the final IID and burst rows, the input BERs differ; use the dedicated matched-input experiment for causal comparison. The reconstructed linear-loop check and supplemental FEC experiments do not overwrite the historical closure or substitute for an integrated sign-off. Zero errors are not zero true BER; the post-FEC bit sequence is correlated even with IID pre-FEC input because of word-level correction.

![Original sign-off table](../figures/historical/058_signoff_matrix.png)

## Evidence classification

| Evidence | Status |
|---|---|
| Original Python file `closure_report.py` | Byte-for-byte original ZIP member `side 9/warrr`, renamed only |
| Zero-error bound | Recalculated from original formula |
| Vertical margin | Recalculated from stored rounded cluster stats |
| Bathtub opening | Recalculated by log-domain interpolation of stored arrays |
| JTOL and FEC closure curves | Replotted from historical arrays, not rerun as original experiments |
| AWGN transition counts, 41-point phase sweep | New seeded simulations |
| Linear-loop JTOL | New analytical steady-state calculation using historical lookup, no full-link CDR |
| FEC IID and matched-count burst experiments | New seeded count simulations; no encoder or decoder |
| Earlier phases | Original figures/tables preserved; standalone scripts not supplied |

## Review notes

- A narrative confidence interval in the original report was inconsistent with the stated denominator; the corrected Wilson values are documented in [statistics](01_statistics_and_vertical_margin.md).
- Geometric Q=0 opening, Gaussian-predicted opening, and historical direct-count opening are different metrics and experiments.
- A worst-Q tail proxy is not a guaranteed conservative BER bound. The conditional model fits group distributions; neither model validates ultra-low BER predictions beyond sample resolution.
- JTOL midpoint estimates are brackets; 4 MHz is right-censored at 4 UIpp. A severe 0.5 UI timing excursion is not a complete cycle-slip detector.
- 544 bits / t=15 is a toy abstraction, not real RS-FEC. Retain the burst FAIL; possible mitigations include spreading errors across words and improving the upstream CDR/EQ, not implemented or demonstrated here.
- Some historical screenshots were originally printed from teaching scripts; no claim that they are hardware measurements. The original closure source uses the word "measured" to refer to historical direct simulation counts.

## Reproducibility

Install dependencies and run from this directory:

```bash
python -m pip install -r requirements.txt
python src/reproduce.py
python src/extend_validation.py
```

Both scripts work with a headless Matplotlib backend. The first reruns the unchanged closure program, captures its three plots and exports arrays and derived metrics. The second uses fixed NumPy random seeds 901/902/903 for AWGN, bathtub and FEC, respectively. SciPy provides normal CDF, first-order filtering and binomial tails. See [environment](../results/environment.json) and [supplemental settings](../results/supplemental_environment.json). The two scripts were each executed twice after final changes, and all 21 result files were byte-identical between consecutive runs in the recorded environment. Cross-platform equality is not guaranteed. Nine generated plots were visually reviewed in a contact sheet. The original source contains no external data loads; screenshots were reviewed and a visible local path cropped. The original Word is not included.

## Connection to capstone

Project 09 establishes verification vocabulary: observed counts and confidence, threshold-aware margin, phase-dependent bathtub, BER-sensitive JTOL, codeword error tails and explicit open risks. Project 10 uses its own integrated link model and verification scope. Do not transfer the simplified Project 09 horizontal opening or JTOL to Project 10 as if those were integrated-link results.
