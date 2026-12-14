# 112 Gbps PAM4 — Second-Order Digital CDR & Frequency Acquisition

**Project 06 | Python / NumPy | Digital timing recovery | PI loop tuning | UI/phase acquisition | Residual jitter characterization**

## Overview

This project extends [Project 05](../Project-05-First-Order-CDR/) from proportional timing recovery to a digital PI loop with an explicit frequency state. The objective is to separate phase acquisition, frequency acquisition and actual symbol-decision quality under finite phase resolution, block processing, feedback latency, channel ISI and jitter. The project progresses from an idealized healthy channel to training-assisted alignment and deliberately failing combined-stress cases. It is a 56 GBd PAM4 behavioral model, not a hardware compliance demonstration.

**Key outcomes (live or supplemental simulations, fixed seeds):**

- Final residual -3 dB tracking boundary: **74.44 MHz**; maximum sampled residual amplification **+1.155 dB at 200 MHz** (0.05 UIpp SJ). Earlier tuning run: 73.48 MHz / +1.048 dB; the two records are distinct.
- Static +50, +250 and +500 ppm: steady frequency correction within 0.60 ppm of the nominal target; zero observed errors in 130,000 evaluated symbols per case on the healthy channel.
- Matched-model +500 → -500 ppm reversal: second-order control reduces steady wrapped phase bias from approximately ±0.05 UI to below 0.0001 UI, while both controls observe zero errors after initial 20k UI. The supplemental causal confirmation metric is 87.02 ns, distinct from the historical 62.55 ns metric.
- Joint UI/phase acquisition with known training symbols: channel stress increases observed SER from 0/95,000 to 0.9495% and 3.0189%, even while the mean frequency correction stays around -49.25 ppm.
- Combined stress on medium ISI channel at +500 ppm: **71.42% and 72.05% SER** at 0.15 and 0.30 UIpp SJ, respectively; frequency mean remains near -500 ppm. This is a useful system failure, not a passing link.

![Final residual transfer](figures/reproduced/residual_transfer.png)

## Architecture

```mermaid
flowchart LR
    TX[56 GBd PAM4 symbols] --> CH[Oversampled synthetic channel]
    CH --> IMP[AWGN and timing disturbance]
    IMP --> SAM[Fractional sampler / finite phase grid]
    IMP --> ACQ[Known-training 2D UI and phase search]
    ACQ -->|Selected phase| SAM
    ACQ -->|Training thresholds| SL[PAM4 slicer]
    SAM --> SL
    SL --> TED[Decision-directed early-late TED]
    SAM --> TED
    TED --> ACC[32-UI sum]
    ACC --> P[Kp phase increment]
    ACC --> I[Ki frequency increment]
    P --> D[Scheduled feedback]
    I --> D
    D --> CLK[Receiver time and frequency state]
    CLK --> SAM
```

The source contains two receiver paths: the generic healthy-channel runner starts with fixed thresholds and an initial phase; the channel-validation runner uses 2D training and calibrated slicer thresholds. The diagram shows the latter architecture with its fine loop. The historical windowed acquisition/frequency initializer is documented but absent from the final source.

For block error $E=\sum_{k=1}^{32}(x_{L,k}-x_{E,k})d_k$, the controller schedules $\Delta\phi=K_p E$ and $\Delta f=K_i E$. The receiver's time state advances by one UI plus the frequency correction, with scheduled phase increments. The frequency state is in samples/UI, and the reported ppm is `f_state / sps * 1e6`.

| System parameter | Value |
|---|---:|
| PAM4 raw bit rate | 112 Gbps |
| Symbol rate | 56 GBd |
| Samples/UI | 8 |
| Kp / Ki | 0.02 / 2.5e-5 |
| TED accumulation | Sum over 32 UI |
| Feedback latency | 8 UI (after next-symbol scheduling) |
| Phase grid | 1/32 UI |
| Baseline SJ | 1.333 MHz, 0.15 UIpp |
| Baseline RJ / AWGN | 0.01 UI RMS / sigma 0.05 |
| Baseline frequency offset | +50 ppm |

## 1. Integral gain and frequency-state noise

The initial integral-gain experiment established that phase lock is not the same as frequency lock. Historical frequency-state std dropped from 55.50 ppm to 15.70 ppm when Ki was reduced from 2e-4 to 5e-5. Final gain selection further reduced Ki to 2.5e-5 to improve the frequency-noise/peaking trade-off. The supplemental gain sweep uses a common final receiver model to check this trend independently.

| Ki | Supplemental baseline frequency std (ppm) | Supplemental residual transfer at 200 MHz (dB) |
|---:|---:|---:|
| 2e-4 | 54.00 | +3.192 |
| 1e-4 | 27.66 | +1.972 |
| 5e-5 | 16.09 | +1.425 |
| 2.5e-5 | 10.46 | +1.155 |

![Supplemental gain/noise comparison](figures/reproduced/supplemental_gain_noise.png)

[Loop derivation, historical gains and step response](docs/01_pi_loop_and_frequency_dynamics.md) · [Supplemental gain data](results/supplemental_gain_sweep.csv)

## 2. First-order versus second-order: matched frequency reversal

The original project used a +500 to -500 ppm reversal to distinguish continuous phase correction from frequency-state tracking. The original intermediate step code is not included. The supplemental experiment uses the final generic runner, a continuous phase-drift reversal at UI 150,000 and identical Kp, channel and random seeds; only Ki changes. Both cases have zero observed errors across the 280,000-symbol interval after the initial 20,000 UI. The first-order phase bias, rather than its random phase variation, explains most of its steady RMS disadvantage.

![Supplemental matched-model RMS](figures/reproduced/supplemental_matched_order_rms.png)

| Supplemental comparison | Ki = 0 | Ki = 2.5e-5 |
|---|---:|---:|
| Pre-step wrapped bias (UI) | +0.04991 | +0.000079 |
| Post-step wrapped bias (UI) | -0.05000 | -0.000088 |
| Post-step wrapped std (UI) | 0.01469 | 0.01249 |
| Peak post-step absolute wrapped error, first 20k UI | 0.10293 | 0.13937 |
| Post-step nearest-UI transitions | 0 | 0 |
| Frequency correction after settling (ppm) | No integral state | +499.9502 |
| Frequency reacquisition confirmation (ns) | N/A | 87.02 |

![Supplemental frequency reversal](figures/reproduced/supplemental_frequency_step.png)

The added frequency criterion confirms 1024 consecutive trailing-average windows within ±5 ppm (each window 1024 UI). The historical 62.55 ns reversal result is retained with its original provenance, not presented as a new run. The matched first-order test is not the separate Project 05 source.

## 3. Acquisition failure and UI alignment

In the early challenging-channel test, a large timing error prompted investigation of TED quality. A 25-sample asymmetric channel had its largest coefficient at index 8 rather than the convolution array center at index 12. This exposed a timing-reference error in addition to ISI. A phase-only search also could not resolve the symbol label alignment. The project therefore introduced joint integer UI offset and fractional phase search, using worst adjacent conditional-cluster separation divided by the sum of the two standard deviations as the metric.

![Historical phase-only search](figures/historical/27_phase_only_acquisition.png)

![Historical two-dimensional acquisition](figures/historical/31_two_dimensional_acquisition.png)

The final code searches 5 offsets × 32 phases with 5,000 known training symbols and calibrates three slicer thresholds. Historical windowed acquisition and coarse frequency estimation are retained in the analysis but are not implemented in the final channel function. [Full acquisition investigation](docs/02_acquisition_and_channel_diagnostics.md).

## 4. Final characterization

| Test | Reproduced result | Evidence |
|---|---|---|
| Residual transfer | 74.44 MHz crossing; +1.155 dB at 200 MHz | [CSV](results/residual_transfer.csv) |
| Channel A / B / C | 0 / 902 / 2868 errors per 95,000 | [CSV](results/channel_stress.csv) |
| SJ, 0.30 UIpp | -36.45 / -2.25 / +1.54 dB at 4 / 73.5 / 200 MHz | [CSV](results/sj_stress.csv) |
| RJ, 0.005 → 0.020 UI RMS | wrapped timing std 0.01174 → 0.01993 UI | [CSV](results/rj_stress.csv) |
| Static +50 / +250 / +500 ppm | -49.64 / -249.61 / -499.41 ppm mean correction | [CSV](results/static_ppm.csv) |

![Static frequency tracking](figures/reproduced/frequency_tracking.png)

![Channel stress](figures/reproduced/channel_stress.png)

## 5. Combined-stress failure: correct frequency is not sufficient

Under medium ISI, +500 ppm, 0.02 UI RMS RJ, 73.5 MHz SJ and AWGN sigma 0.05, the training metric collapses and the receiver selects offset +2 UI. Supplemental execution reproduces the recorded 0.15 UIpp and 0.30 UIpp error counts and frequency means, respectively.

| SJ | Training quality | Observed SER | Frequency mean |
|---:|---:|---:|---:|
| 0.15 UIpp | 0.28693 | 78,565/110,000 = 71.42% | -499.9501 ppm |
| 0.30 UIpp | 0.28531 | 79,258/110,000 = 72.05% | -500.0995 ppm |

The original report diagnoses UI/phase misalignment. The final channel runner does not return timing traces, so the historical slip proxy and timing RMS are not independently verified by the added combined-stress tests. Equalization and reliable acquisition are required to address this boundary; increasing the frequency integrator gain alone is not a demonstrated fix.

[Full characterization and stress analysis](docs/03_characterization_and_stress.md) · [Combined stress CSV](results/supplemental_combined_stress.csv)

## Technical documentation

| Document | Scope |
|---|---|
| [01 — PI loop and frequency dynamics](docs/01_pi_loop_and_frequency_dynamics.md) | Historical gain tuning, phase/frequency lock, first-vs-second order, peaking |
| [02 — Acquisition and channel diagnostics](docs/02_acquisition_and_channel_diagnostics.md) | TED reference error, 2D alignment, windowed history, channel stress |
| [03 — Characterization and stress](docs/03_characterization_and_stress.md) | Residual transfer, SJ, RJ, ppm, reversal and combined failure |
| [04 — Verification scope](docs/04_verification_scope.md) | Metric definitions, data provenance, original vs supplemental code, limitations |
| [Figure index](figures/README.md) | Historical plots, numerical evidence and newly generated figures |

## Reproducibility

From this project directory:

```bash
python -m pip install -r requirements.txt
python src/reproduce.py --output reproduced
python src/extend_validation.py --output extended
python src/gain_sweep.py --output gain_sweep
```

The original code is [second_order_cdr.py](src/second_order_cdr.py), unchanged except for its filename. The original showcase live tests 1–5 were executed; tests 6–7 only print recorded historical values. The additional scripts independently execute the matched frequency-step, combined-stress and integral-gain experiments with the original runner, clearly separated from the historical results. See [execution environment](results/environment.json), [original showcase log](results/original_showcase.log), [supplemental validation log](results/supplemental_validation.log) and [gain sweep log](results/supplemental_gain_sweep.log).

## Limitations

This project uses fixed random seeds, synthetic channels, linear interpolation and behavioral timing warping. It has no RX equalizer, no production link-training protocol, no RTL/hardware implementation, no standards-compliant JTOL mask and no demonstrated ultra-low error rate. The original `timing_rms` field is a wrapped standard deviation, not RMS including bias; the original slip metric is a dominant UI-offset proxy. A mean frequency close to the expected value does not establish phase lock, and a phase lock does not establish correct data alignment. Finite-record zero errors are reported as observed counts, not as true zero SER.
