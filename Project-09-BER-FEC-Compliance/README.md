# Project 09 — PAM4 BER, FEC and Compliance-Style Verification

**56 GBd / 112 Gbps context | Python / NumPy / SciPy | Error statistics | Bathtub | JTOL | FEC robustness**

This project moves from receiver design to verification methodology. Its objective is to distinguish finite observed error counts from statistical confidence, translate PAM4 decision margins into meaningful timing/error metrics, and understand why a link may fail BER or FEC criteria even while the CDR appears to track. It extends the verification ideas behind Projects 07–08 and informs the Project 10 capstone.

> Scope: behavioral, teaching-level verification using several distinct models. The original source is a closure/report generator using stored historical results; it is not an end-to-end simulator or standards-compliance suite. This repository preserves the original source and historical evidence, and separately provides new executable experiments.

## Final historical closure (recalculated / replayed)

| Test | Project requirement | Result | Status |
|---|---|---|---|
| Threshold-aware vertical margin | Q ≥3 | 6.1693 | PASS |
| Horizontal opening | ≥0.150 UI at BER 1e-3 | 0.176511 UI (3.152 ps) | PASS |
| BER-qualified JTOL lookup | Six-point teaching mask | Last tested PASS meets each point | PASS |
| IID FEC proxy | Post-BER ≤1e-5 | 4.33e-6 | PASS |
| Burst FEC proxy | Post-BER ≤1e-5 | 1.002e-3 | **FAIL** |

**Original overall label: PASS WITH OPEN RISK.** The burst criterion remains failed. The final matrix is not a common-channel integrated sign-off, and the IID and burst closure rows have different pre-BERs. The targets are not industry standards. [Full scope and closure](docs/05_signoff_and_evidence_scope.md).

## Key findings

### 1. Finite observation and Gray-coded PAM4

Zero errors over 100,000 independent symbols give a one-sided 95% upper SER bound of 2.996e-5, not true SER=0. For nonzero errors, report an interval as well as the point estimate. Gray-coded BER≈SER/2 applies only when one-bit symbol errors dominate; exact BER uses a Hamming-weighted transition matrix.

![Historical error confidence](figures/historical/007_ser_confidence.png)

[Statistics and vertical margin](docs/01_statistics_and_vertical_margin.md)

### 2. Conditional bathtub: deterministic ISI is not Gaussian noise

The historical simple low-pass phase sweep has a strongly asymmetric eye. Its aggregate-Gaussian worst-Q estimate at the best phase was ~1.03e-3 although ~1 million directly simulated bits contained zero errors (IID upper display ~3e-6). Separating previous/current symbol transitions exposes conditional clusters and reduces the model mismatch. The predicted ultra-low BER is still extrapolation, not measurement.

![Historical conditional bathtub](figures/historical/044_conditional_bathtub.png)

The closure's direct-count-based opening is 0.176511 UI at the 1e-3 target, with −0.144435 UI early edge and +0.032076 UI late edge. The original geometric Q=0 opening was ~0.641 UI, demonstrating why geometric opening is not a BER qualification.

![Closure bathtub replotted from stored counts](figures/reproduced/closure_bathtub.png)

[Horizontal margin and bathtub analysis](docs/02_horizontal_margin_and_bathtub.md)

### 3. CDR tracking is not BER qualification

The original JTOL estimates separate a 0.5 UI timing-excursion proxy from the mean-BER lookup criterion. At 500 MHz, the estimated BER boundary is 0.075 UIpp (PASS .05, FAIL .10), compared with 1.025 UIpp for the timing-excursion proxy. All six last-tested PASS values meet the teaching mask; midpoint estimates are not tested amplitudes. A supplemental steady-state linear PI model checks the historical lookup logic and matches the last-pass grid points, without simulating a complete receiver.

![Historical JTOL comparison](figures/historical/050_slip_vs_ber_jtol.png)

[JTOL method, brackets and linear-loop check](docs/03_jitter_tolerance.md)

### 4. FEC cliff and correlated errors

A toy model corrects all errors in 544-bit words with at most 15 bit errors and leaves all errors in failed words. It is not RS-FEC. The IID post-BER expectation is `p * binom.sf(t-1, n-1, p)`. Historical codeword failure rate first exceeds 1e-3 at pre-BER≈.01202. New Monte Carlo simulations agree with the analytical trend.

![Supplemental binomial FEC cliff](figures/reproduced/supplemental_fec_cliff.png)

At exactly .001 pre-BER in the supplemental matched-error-count experiment, both models have 16,320 input bit errors. Uniformly dispersed errors produce zero observed residual errors; word-contained 20-bit bursts retain all 16,320. This illustrates the effect of error concentration, not a universal burst-channel prediction.

![Supplemental matched-count error distributions](figures/reproduced/supplemental_burst_distribution.png)

[FEC and burst robustness](docs/04_fec_and_error_correlation.md)

## Technical notes and experimental evidence

| Document | Coverage |
|---|---|
| [01](docs/01_statistics_and_vertical_margin.md) | Binomial confidence, Wilson intervals, Gray coding, SNR normalization, vertical margin |
| [02](docs/02_horizontal_margin_and_bathtub.md) | Phase alignment, geometric vs BER opening, aggregate vs conditional tails |
| [03](docs/03_jitter_tolerance.md) | Residual timing, severe-excursion proxy, BER lookup, JTOL brackets |
| [04](docs/04_fec_and_error_correlation.md) | IID binomial analysis, FEC cliff, matched-count burst experiment |
| [05](docs/05_signoff_and_evidence_scope.md) | Sign-off decision, evidence provenance, caveats and reproducibility |
| [Figure index](figures/README.md) | Historical plots/tables and generated figures |

## Run the project

```bash
python -m pip install -r requirements.txt
python src/reproduce.py
python src/extend_validation.py
```

- `src/closure_report.py`: original source, renamed only. The plots display historical arrays.
- `src/reproduce.py`: headless original closure rerun and CSV/JSON export.
- `src/extend_validation.py`: independent seeded AWGN/low-pass phase/FEC simulations, analytical statistics and linear-loop lookup check.
- `results/`: original data exports and separately named supplemental results. [Sign-off CSV](results/signoff.csv), [closure summary](results/closure_summary.json), [supplemental settings](results/supplemental_environment.json).

## Limitations and engineering decisions

Finite trials and correlated errors limit confidence; conditional Gaussian extrapolation is model-dependent; horizontal and vertical data use different channel models; JTOL is a lookup proxy using historical bathtub samples, not a nonlinear full-link test; FEC is a count-based abstraction without parity or decoding. No standards certification, measured hardware BER or actual ultra-low post-FEC BER is claimed. See [verification scope](docs/05_signoff_and_evidence_scope.md).
