# Project 03 — Hardware-Constrained RX FIR & ADC Margin Optimization

**Python / NumPy | PAM4 receiver DSP | Least-squares equalization | ADC and coefficient quantization | Margin-based design**

## Overview

This study develops a symbol-spaced RX FIR from an ideal inverse-filter design to a hardware-constrained PAM4 receiver. Instead of minimizing ISI alone, it examines noise gain, quantized coefficients, ADC clipping, decision margin and the residual post-cursor workload left for a future DFE. It follows [TX FIR link training](../Project-02-TX-FIR/) and motivates PAM4 threshold calibration in Project 04.

```mermaid
flowchart LR
 A[PAM4 symbols] --> B[Synthetic channel]
 B --> C[Add Gaussian noise]
 C --> D[Clip and quantize ADC]
 D --> E[Quantized RX FIR]
 E --> F[Fixed-threshold PAM4 slicer]
 F --> G[Gray decode and BER / SER]
 E --> H[Margin and residual cursor analysis]
 I[Known channel LS design] --> J[Strength scaling and tap quantization]
 J --> E
```

## Design parameters

| Parameter | ADC full-scale sweep | Final channel characterization |
|---|---|---|
| Symbols per case | 50,000 | 50,000 |
| Random seed | 10 | 61 |
| PAM4 levels / thresholds | -3, -1, +1, +3 / -2, 0, +2 | Same |
| Channel | [1, 0.35, 0.15] | Five synthetic channels |
| Noise sigma | 0.25 | 0.25 |
| FIR length / main index | 3 / 1 | 3 / 1 |
| Coefficient resolution | 6-bit | 4-bit |
| Coefficient range | [-0.5, 1.0] | [-0.5, 1.0] |
| ADC resolution | 5-bit | 5-bit |
| ADC full-scale | 3.5 to 6.0 | 4.5 |
| Filter design | Fixed nominal LS | LS redesigned per channel, alpha 1 |

## Key results

### 1. RX FIR trade-off: ISI reduction versus noise enhancement

The historical three-tap LS filter reduces the nominal ISI ratio from 0.5 to approximately 0.0826; measured noise power rises by about 12.6% in the early noisy experiment. Scaling the equalizer beyond the LS point can increase residual ISI again. The design later selects 4-bit coefficient precision from a four-channel sweep, rather than assuming maximum precision is necessary.

![Historical alpha versus ISI ratio](figures/historical/08_strength_isi_ratio.png)

### 2. ADC full-scale: lowest observed BER is not necessarily the preferred operating point

| Reproduced selection | FS | Observed BER | Clipping rate | Min margin/std |
|---|---:|---:|---:|---:|
| Lowest observed BER | 3.5 | 4.9e-4 | 16.159% | 2.37462 |
| Highest min normalized margin | 4.5 | 5.6e-4 | 2.010% | 3.22075 |

FS 4.5 gives approximately 35.6% more normalized margin and 87.6% less clipping relative to FS 3.5, despite seven more observed bit errors in this 100,000-bit experiment. It is a margin-based design choice, not proof of improved true BER. An earlier multi-penalty score selected FS 5.0 in a different recorded sweep; both decisions are retained and explained.

![Reproduced ADC margin sweep](figures/reproduced/pam4_normalized_margin_vs_adc_full_scale.png)
![Reproduced clipping sweep](figures/reproduced/clipping_rate_vs_adc_full_scale.png)

### 3. Severe-channel failure: clipping and residual ISI matter beyond white-noise gain

| Reproduced channel | BER | Min margin/std | Clipping | DFE burden proxy | White noise gain |
|---|---:|---:|---:|---:|---:|
| Mild | 0.00036 | 3.21372 | 0.142% | 0.1400 | 1.09 |
| Nominal | 0.00079 | 2.99662 | 1.908% | 0.1400 | 1.16 |
| Strong | 0.00314 | 2.26017 | 6.826% | 0.0625 | 1.25 |
| Severe | 0.03705 | 1.49691 | 10.994% | 0.4125 | 1.25 |
| Very severe | 0.14541 | 0.57752 | 16.095% | 0.6150 | 1.06 |

The worst case has lower white-noise gain than the nominal case but far worse error rate, clipping and margin. Residual ISI, the coefficient bound and main-cursor reduction provide additional diagnostics. This experiment does not isolate their individual causal contributions. The DFE burden is a weighted residual-post-cursor metric, not a simulated DFE.

![Reproduced channel margin](figures/reproduced/noise_enhancement_test_minimum_normalized_margin.png)
![Reproduced channel noise gain](figures/reproduced/noise_enhancement_test_rx_fir_noise_enhancement.png)
![Reproduced channel error rate](figures/reproduced/noise_enhancement_test_error_rate.png)

## Technical documentation

| Document | Coverage |
|---|---|
| [01 — FIR design and constraints](docs/01_fir_design_and_constraints.md) | LS, noise enhancement, alpha scaling, tap precision/range/count, ADC resolution and PAM4 transition |
| [02 — ADC and robust score](docs/02_adc_and_robust_score.md) | FS sweep, cluster margin, historical multi-objective score and weight sensitivity |
| [03 — Characterization and stress](docs/03_characterization_and_stress.md) | Threshold/noise stress, fixed-filter characterization, final per-channel design and engineering conclusions |
| [Figure index](figures/README.md) | All 38 original notebook images and 10 reproduced plots |

## Reproduce the archived experiments

From the `Project-03-RX-FIR` directory:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python src/reproduce.py --output reproduced_output
```

Alternatively run `python src/adc_full_scale.py` or `python src/channel_stress.py` to view the original interactive plots. The archived extensionless files `final` and `testestestest` were renamed to the two descriptive Python filenames without changing their bytes. The added reproduction wrapper runs both scripts and saves plots, logs and CSVs. The archived results were rerun twice; CSVs and logs matched in the recorded Python 3.13.5 / NumPy 2.3.5 / Matplotlib 3.10.8 environment.

- [Full-scale results](results/adc_full_scale.csv) and [level statistics](results/adc_level_statistics.csv)
- [Channel results](results/channel_stress.csv)
- [Full-scale log](results/adc_full_scale.log) and [channel log](results/channel_stress.log)
- [Environment](results/environment.txt)

## Limitations

Only Level 6C and Level 12 have source scripts in the provided archive. The earlier alpha, resolution, precision, range, threshold and multi-objective-score experiments are documented using historical figures and terminal results, not rerun. The historical fixed-setting characterization and final per-channel LS redesign are distinct. No adaptive DFE, CDR, hardware word-length/overflow model, measured channel, FEC or standards compliance is demonstrated. Reported BER/SER are finite single-seed counts, not low-BER sign-off. The project is a behavioral study, not hardware implementation or silicon validation.
