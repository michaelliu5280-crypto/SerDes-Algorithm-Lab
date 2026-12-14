# Project 04 — Adaptive Decision-Directed MAP PAM4 Threshold Tracking

**SerDes DSP | Statistical detection | Background calibration | Adaptive control | Python / NumPy**

## Overview

Fixed PAM4 decision thresholds become miscalibrated when received level centers, noise variances, or symbol probabilities change. This project progresses from batch clustering and statistical decision boundaries to sample-wise decision-directed (DD) mean, variance and prior tracking, with an adaptive NORMAL/FAST controller. The goal is to adjust decision boundaries without using transmitted labels in the adaptation loop.

## Receiver architecture

```mermaid
flowchart LR
    A[Received PAM4 sample] --> B[Three-threshold slicer]
    B --> C[Symbol decision]
    C --> D[DD mean / variance / prior estimates]
    A --> D
    D --> E[Adjacent Gaussian MAP boundary search]
    E --> B
    A --> F[Per-level innovation EWMA]
    C --> F
    D --> F
    F --> G[Common-mode coherence detector]
    G --> H[NORMAL / FAST learning rate]
    H --> D
```

Thresholds are updated every 100 samples, after the current sample decision. True labels are used for generation and error evaluation, not for adaptation.

## Key experimental results

### Statistical detection — historical experiments

| Case | Baseline SER | Adapted SER |
|---|---:|---:|
| Receiver offset +0.4 | 0.03293 (fixed) | 0.00332 (cluster midpoint) |
| Unequal level spacing | 0.01567 (fixed) | 0.00872 (cluster midpoint) |
| Unequal variance | 0.01194 (midpoint) | 0.00514 (ML) |
| Priors [0.05,0.10,0.15,0.70] | 0.00683 (ML) | 0.00536 (MAP) |
| Unequal variance and priors | 0.01575 (DD midpoint) | 0.00668 (DD-MAP) |

The last experiment's oracle MAP SER was 0.00631. DD-MAP reduced observed midpoint SER by 57.6%. This separate historical experiment is not the final common-mode offset benchmark.

![Unequal variance and decision boundaries](figures/historical/06_unequal_variance_histogram.png)

### Tracking and rejected designs

Block-wise adaptive alpha improves response to offset steps. An attempted smoothed RMS/hysteresis controller delayed response and increased transient errors; it was rejected. A later DD guard-band experiment failed to improve observed SER and increased center RMSE at high noise in the tested sweep.

![Rejected controller SER](figures/historical/22_controller_failure_ser.png)

![Guard-band noise sweep](figures/historical/31_guard_band_noise_sweep.png)

### Final adaptive DD-MAP — reproduced benchmark

100,000 samples, nominal PAM4 levels [-3,-1,1,3], uniform priors, Gaussian sigma=0.35, seed 170. Offset changes from 0 to +0.6 at sample 40,000 and then to -0.3 at 70,000.

![Final threshold tracking](figures/reproduced/dd_map_threshold_tracking.png)

| Metric | First step | Second step |
|---|---:|---:|
| FAST entry delay (samples) | 62 | 88 |
| T2 settling time (samples) | 600 | 1,200 |
| First 1,000 samples SER | 0.024 | 0.054 |

Steady-region SER: 0.00350 / 0.00340 / 0.00295. Overall SER: 0.00407 (407/100,000). FAST mode occupies 2,453 samples (2.453%). Final thresholds [-2.253978,-0.294171,1.692324] versus ideal [-2.3,-0.3,1.7].

![Mode switching](figures/reproduced/dd_map_mode_switching.png)

![Second offset transition](figures/reproduced/dd_map_step_70000.png)

The final detector uses coherent directional per-level innovations instead of smoothing a scalar threshold error. This demonstrates tracking for the tested benchmark, not robustness under arbitrary channels or level shifts.

## Locked parameters

| Parameter | Value |
|---|---|
| Mean rate NORMAL / FAST | 0.0175 / 0.10 |
| Variance / prior EWMA | 0.01 / 0.01 |
| MAP interval | 100 samples |
| Innovation EWMA gamma | 0.01 |
| Common-mode high / low | 0.03 / 0.02 |
| Sign coherence | ≥3 of 4 levels |
| FAST / NORMAL confirmation | 20 / 200 consecutive samples |
| T2 settling | within ±0.05 for 300 consecutive samples; report start of qualifying interval |

## Technical documentation

| Document | Content |
|---|---|
| [01 — Statistical detection](docs/01_statistical_detection.md) | Offset, unequal spacing, ML/MAP, oracle comparison |
| [02 — Tracking and rejected alternatives](docs/02_tracking_and_failures.md) | Block clustering, adaptive alpha, smoothing failure, DD and guard band |
| [03 — Final DD-MAP architecture and benchmark](docs/03_dd_map_benchmark.md) | Equations, controller, reproduced results and metric caveats |
| [Figure and evidence index](figures/README.md) | 20 historical plots, 14 numerical screenshots, 7 reproduced/derived plots |

## Reproduce

From this project folder:

```bash
python -m pip install -r requirements.txt
python src/block_adaptive_alpha.py
python src/adaptive_dd_map.py
# Headless execution and export of figures, logs and CSVs:
python src/reproduce.py --output reproduction
```

The first two scripts are the original `goal` and `goal 2` files, renamed without changing their contents. The export wrapper saves their output and derives extra diagnostic summaries from their traces. Two executions in the recorded environment produced identical text/CSV outputs.

- [Final log](results/adaptive_dd_map.txt) · [Summary](results/dd_map_summary.csv) · [Region metrics](results/dd_map_regions.csv) · [Full sample trace](results/dd_map_trace.csv)
- [Block log](results/block_adaptive_alpha.txt) · [Block summary](results/block_summary.csv) · [Block history](results/block_history.csv)
- [Test environment](results/environment.txt)

## Scope and limitations

This is a symbol-spaced behavioral model with additive Gaussian noise and offsets, not a full SerDes link or hardware implementation. DD statistics depend on slicer accuracy, and the finite-grid adjacent MAP rule does not cover every possible Gaussian crossing. The final dynamic benchmark uses equal true priors and variances and initializes variance from known simulation sigma; historical unequal-statistics experiments were not rerun. Fixed seeds do not establish multi-seed robustness. The block controller adapts and scores the same block, while the final DD decisions are causal; different seeds and metrics preclude a direct SER comparison. The final detector targets common-mode shifts, not arbitrary differential drift. Threshold calibration can reposition decision boundaries but cannot restore lost physical eye opening. See the linked technical documents for details.
