# Project 02 — Hardware-Constrained TX FIR Equalization & RX-Feedback Link Training

**Python / NumPy · NRZ behavioral modeling · Discrete tap control · Noisy link training**

## Overview

This project develops a transmitter FIR tuning algorithm from pulse-response cancellation to receiver-directed, quantized link training. The design question is how to select a TX post-cursor coefficient when transmitter swing is limited and the receiver's quality measurement is uncertain. The final implementation uses a main tap and one adjustable post tap, an RX MSE-based DEC/HOLD/INC controller, averaging and a two-stage search.

## Key results

- Historical pulse-response study: ISI ratio **0.50 → 0.4624 → 0.08** (no EQ, manual FIR, optimized FIR).
- Historical NRZ example: sample MSE **0.145 → 0.00364375** (39.8× reduction factor), before imposing swing normalization.
- Six-bit quantization and unit L1 swing budget shift the optimum from raw post ≈ −0.35 to −0.21905 in the medium-channel example; normalized taps ≈ [0, 0.82031, −0.17969].
- A historical post2-dominant experiment demonstrates the benefit of a second post tap (MSE 0.22579 → 0.11744), but the final design retains one post tap to limit TX complexity.
- Coarse-to-fine search (4 → 1 codes) improves the historical noisy-feedback comparison versus a one-code search, including convergence cost and probability of reaching the reference code. It is not uniformly superior at every noise level.
- The final 7-channel × 8-noise-level × 100-seed experiment has been rerun: **5,600 trials**, with six regenerated plots and a complete 56-row summary CSV.

![Historical coarse-to-fine success comparison](figures/historical/57_coarse_to_fine_success.png)

*Historical comparison from the development report. The earlier baseline implementation was not supplied, so this comparison is archival, not a fresh reproduction.*

## System architecture

```mermaid
flowchart LR
    A[Known NRZ training] --> B[Quantized TX FIR]
    B --> C[Symbol-spaced channel]
    C --> D[Aligned RX samples]
    D --> E[Training MSE]
    A --> E
    F[Gaussian metric uncertainty] --> E
    E --> G[Average 8 measurements]
    G --> H[RX DEC / HOLD / INC decision]
    H --> I[TX code update: step 4 then 1]
    I --> B
```

The controller searches raw codes; performance is evaluated using the **normalized** physical-model coefficients. The grid reference is offline evaluation only, not the controller's operating input.

| Parameter | Final implementation |
|---|---|
| Training | 3,000 random NRZ symbols per seed, ±1 |
| FIR | `[0, 1, p] / (1 + abs(p))` |
| Codebook | 64 uniformly spaced raw codes in [−0.6, +0.6] |
| RX alignment | Fixed sample delay = 1 symbol |
| Feedback | DEC / HOLD / INC; best improvement must exceed 0.001 |
| Averaging | 8 independent metric-noise draws per candidate |
| Search | Coarse step 4 (max 20 rounds), fine step 1 (max 100 rounds) |
| Metric noise | Gaussian added to scalar MSE, clipped at zero |
| Success | Absolute difference from per-seed grid optimum ≤ 1 code |
| Noise sweep | 0, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08 |

## Final experiment — reproduced results

At scalar measurement-noise sigma = 0.01 (100 seeds per channel):

| Channel | Success (±1 code) | Mean MSE ratio | Mean true MSE | Mean grid MSE | Mean measurements |
|---|---:|---:|---:|---:|---:|
| weak_isi | 73% | 1.3902 | 0.005062 | 0.003642 | 95.04 |
| mild_isi | 76% | 1.0581 | 0.020313 | 0.019195 | 120.72 |
| medium_isi | 91% | 1.0080 | 0.048483 | 0.048099 | 148.08 |
| strong_isi | 53% | 1.0136 | 0.096378 | 0.095088 | 192.24 |
| long_tail | 91% | 1.0068 | 0.055166 | 0.054793 | 149.28 |
| post2_dominant | 93% | 1.0017 | 0.230555 | 0.230160 | 149.76 |
| mixed_sign | 98% | 1.0024 | 0.093167 | 0.092941 | 124.56 |

![Success by channel](figures/reproduced/success_by_channel.png)

![MSE ratio versus measurement noise](figures/reproduced/mse_ratio_vs_noise.png)

![Success versus measurement noise](figures/reproduced/success_vs_noise.png)

The weak-ISI channel has a small grid-reference MSE, so even small absolute degradation produces a large ratio. Conversely, the post2-dominant channel can reach a near-optimal one-post code while retaining large absolute MSE; a successful code search does not imply sufficient link margin. Strong-ISI has only 53% code success at sigma = 0.01 and 85% even without metric noise. At sigma = 0.08, success falls to 16–34% across the seven channels. A fixed threshold can stop short of the grid minimum and a noisy local search may choose a wrong direction or hold early.

## Technical documentation

| Document | Contents |
|---|---|
| [01 — FIR and hardware constraints](docs/01_fir_and_constraints.md) | Pulse response, MSE, quantization, swing allocation, tap-count trade-off |
| [02 — RX feedback and robust search](docs/02_feedback_and_search.md) | Direction control, noisy measurements, averaging, threshold choice, coarse-to-fine |
| [03 — Channel sweep and engineering conclusions](docs/03_channel_sweep.md) | Seven profiles, metrics, limitations and final design choice |
| [Figure and evidence index](figures/README.md) | Historical and reproduced evidence with provenance |
| [Full final sweep](results/channel_sweep.csv) | All 56 condition summaries |
| [Run log](results/run.log) | Original program console output from the replay |

## Reproduce

From this project directory, with Python installed:

```bash
python -m pip install -r requirements.txt
python src/goal.py
```

For headless execution with saved figures and a CSV:

```bash
python src/reproduce.py --output reproduced
```

Tested with Python 3.13.5, NumPy 2.3.5 and Matplotlib 3.10.8. `goal.py` is the supplied final script, preserved byte-for-byte. `reproduce.py` is a packaging-only export wrapper. The raw final script runs the full sweep when executed. Earlier experimental scripts were not included in the source ZIP; earlier results are documented with original plots and selected console evidence instead.

## Scope and limitations

This is a symbol-spaced NRZ behavioral model, not a PAM4 waveform simulator or a hardware-compliant training protocol. Six-bit codes and swing normalization are illustrative hardware constraints; the realized normalized taps are not independently quantized DAC settings. The aligned sampler assumes fixed delay, and there is no physical CDR, CTLE, RX equalizer, gain loop, or time-varying channel. The final stress parameter is uncertainty in the scalar MSE measurement, not voltage-domain AWGN or SNR. Earlier slicer-error experiments use a different noise model. Grid search and final scoring use the same training sequence; no independent held-out BER is claimed. Measurement cost counts nominal candidate measurements, not actual hardware training time. Threshold and averaging selections are empirical, not universal optima. No standards compliance, silicon validation, or measured power/area savings are claimed.
