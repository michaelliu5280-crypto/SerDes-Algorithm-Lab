# Project 01 — ML-Assisted Adaptive EQ and CDR

**Python / NumPy | PAM4 | LMS | Timing recovery | Exploratory prototype**

## Overview

This early project investigates how adaptive equalization and clock recovery interact under channel distortion, sampling phase error, jitter and persistent frequency offset. It progresses from basic decision-directed LMS to staged acquisition and an experimental neural-network frequency prior for a second-order CDR.

The final implementation reproduces a selected +20 ppm case, but it is not a reliable general-purpose PPM estimator. Both successful and failed experiments are retained.

## Development path

| Stage | Investigation | Evidence |
|---|---|---|
| 1 | ISI, fixed EQ and adaptive LMS across short, long and reflective channels | [Figures 01–06](docs/development_history.md#1-equalization) |
| 2 | Sampling phase error, concurrent EQ/CDR and staged acquisition | [Figures 07–14](docs/development_history.md#2-timing-recovery-and-staged-acquisition) |
| 3 | 200 ppm stress, limited taps and misleading eye visualization | [Figures 15–17](docs/development_history.md#3-frequency-offset-and-failure-analysis) |
| 4 | ML frequency prior and residual CDR | [Figures 18–19](docs/development_history.md#4-ml-assisted-frequency-compensation) |

![Concurrent acquisition failure](figures/08_concurrent_eq_cdr.png)

*Historical experiment: concurrent adaptation did not reach the reference phase. An early staged strategy allowed EQ to adapt before CDR updates.*

![Staged acquisition in reflective channel with jitter](figures/14_staged_reflection_jitter.png)

*Historical experiment: a staged receiver under reflection and sinusoidal jitter. These early results are not a validation of the final ML implementation.*

## Final implementation

```mermaid
flowchart TD
    A[PAM4 symbols] --> B[Normalized channel and noise]
    B --> C[Interpolated data and edge samples]
    C --> D[5-tap FFE and 3-tap DFE]
    D --> E[PAM4 slicer]
    C --> F[Six statistics from first 1999 data samples]
    F --> G[6-32-1 NumPy MLP]
    G --> H[Coarse frequency prior]
    C --> I[Transition-gated phase detector]
    E -. sign transition .-> I
    I --> J[Residual integral and phase updates]
    H --> K[Sampling phase control]
    J --> K
    K --> C
    E -. decision-directed error .-> D
```

In the final code, both EQ and CDR updates are frozen during initial feature collection. At symbol 2000 the MLP estimates PPM and both adaptation loops begin updating. This differs from the earlier EQ-first experiment.

| Setting | Value |
|---|---|
| PAM4 levels | -3, -1, +1, +3 |
| Simulation | 75,000 symbols, 10 samples/UI; normalized time |
| Channel | L1-normalized `[1, 0.75, 0.45, 0.25, 0.1]` |
| Noise / SJ | Gaussian sigma 0.02; 1.2 sin(0.012 i) samples |
| FFE / DFE | 5 / 3 taps; decision-directed LMS |
| MLP | 6 inputs, 32 ReLU units, 1 linear output; 257 parameters |
| Training | 1,500 synthetic examples, -100 to +100 ppm labels |
| Default CDR | Kp = 0.012, Ki = 2e-7, ML gain = 1.05 |

See [implementation notes](docs/implementation.md) for equations, six features, training and parameter sweep details.

## Reproduced results

The packaged receiver was rerun with the supplied weights and normalization reconstructed from the original CSV. All four cases completed. The final slicer MSE is measured against the receiver's own decisions; diagnostic SER compares against the transmitted sequence using a fixed expected delay over 64,000 symbols, without realignment after slips.

| Case | ML estimate (ppm) | Residual (samples) | Slicer MSE (dB) | Diagnostic SER |
|---|---:|---:|---:|---:|
| +20 ppm, seed 9487 | 20.913 | -0.177 | -36.23 | 0/64,000 |
| +20 ppm, seed 9488 | 2.149 | 13.284 | -8.96 | 69.22% |
| -20 ppm, seed 9487 | 20.629 | -31.410 | -35.63 | 67.24% |
| +20 ppm, seed 9487, ML gain = 0 | 20.913 (unused) | 13.831 | -7.40 | 70.38% |

![Reproduced default case](figures/21_reproduced_default_drift.png)

The default case shows 14.9998 samples of physical drift and 15.1768 samples of compensation. The negative-offset failure demonstrates that low slicer MSE alone does not establish correct timing or data recovery.

![Training set fit](figures/20_mlp_training_fit.png)

On the supplied **training set**, the MLP has 55.40 ppm RMSE and R² = 0.075, versus 57.59 ppm RMSE for a constant mean-label prediction. This is weak evidence of frequency-offset prediction, not held-out validation.

Full numerical results: [receiver cases](results/receiver_case_results.csv) and [MLP training fit](results/mlp_training_fit.csv).

## Run

From the `Project-01-Adaptive-EQ-CDR` directory:

```bash
python -m pip install -r requirements.txt
python src/verify.py
```

The default command runs one case. `python src/verify.py --all` runs all four documented cases. Add `--save` to regenerate CSVs and plots (overwrites those output files). The trained model is supplied, so retraining is not required.

To display the original receiver's full parameter-sweep plot, run `python src/receiver.py` (80 full simulations; can be slow and memory-intensive). Optional training steps are documented in [implementation notes](docs/implementation.md).

## Limitations and engineering lessons

- The six aggregate amplitude statistics do not reliably identify signed frequency offset; training omits SJ while final inference includes it.
- The final model was trained on all 1,500 rows without an independent test split. Robustness across channels and random seeds is unproven.
- Early staged acquisition and channel-comparison plots are historical; exact intermediate code versions are unavailable.
- Eye-style plots after EQ repeat symbol decisions or symbol-rate outputs and are not true oversampled waveform eyes. Low decision-directed MSE and apparent eye opening are insufficient lock criteria.
- This is normalized behavioral simulation, not measured 112 Gbps hardware, compliance or production sign-off.

The project preserves an exploratory development path and its failures rather than claiming a validated ML receiver. [Historical figure record](docs/development_history.md) · [Source and packaging notes](docs/implementation.md) · [Back to lab index](../README.md).
