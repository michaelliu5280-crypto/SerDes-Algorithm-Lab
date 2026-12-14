# 112 Gbps PAM4 — TX/RX AFE Behavioral Modeling and Margin Sensitivity

**Project 08 | Python / NumPy | Analog–digital workload partition | ADC and calibration trade-offs**

## Overview

This project extends the receiver of [Project 07](../Project-07-Channel-Equalization/) with transmitter and receiver front-end impairments. The goal is to identify which degradations can be compensated by DSP and which need analog conditioning, converter design or calibration. It is a behavioral communications-system study, not a transistor-level analog design or production link sign-off.

## Architecture

```mermaid
flowchart TD
    A[PAM4 symbols and level compression] --> B[TX FIR and 35 GHz TX pole]
    B --> C[Synthetic lossy channel]
    C --> D[RX pole and front-end noise]
    D --> E[CTLE]
    E --> F[RX offset and mean subtraction]
    F --> G[AGC and ADC range setting]
    G --> H[ADC internal noise and 6-bit quantizer]
    H --> I[Second-order CDR sampling]
    I --> J[Constrained 3-tap FFE]
    J --> K[3-tap DFE]
    K --> L[Calibrated PAM4 slicer]
    L -. Past decisions .-> K
```

The reference model uses 56 GBd PAM4, a 28 GHz Nyquist frequency and a synthetic channel with about 12 dB target insertion loss at Nyquist. TX FIR taps are `[0.82,-0.18]`; RX bandwidth is 32 GHz; CTLE asymptotic boost is 4 dB (28 GHz pole); ADC is 6-bit with an ENOB-5 noise proxy and half-range 0.85 times the case waveform peak. The early–late PI CDR uses Kp=0.02, Ki=2.5e-5, a 32-UI block sum, 8-UI feedback latency and 1/32 UI phase resolution. The final reference tests +50 ppm without injected RJ or SJ.

The receiver proceeds through CDR sampling, supervised FFE training, gain calibration, supervised DFE training, joint decision-directed EQ tracking, threshold calibration and frozen validation. It uses known channel cursor information and offline calibration; see [verification scope](docs/05_verification_scope.md).

## Design development: why these blocks are needed

| Stage | Engineering question | Historical result |
|---|---|---|
| TX finite bandwidth | Does the front end itself introduce ISI? | Main cursor 0.5178 → 0.4671; cursor magnitude sum +24% |
| RLM-style level compression | Can threshold calibration recover the middle eye? | Spacing 2 → 1.70; boundary calibration cannot recover lost spacing |
| TX FIR | Can TX pre-emphasis offload RX feedback? | DFE tap sum 0.3278 → 0.0794, at reduced main cursor / DC gain |
| RX bandwidth | Does the old FFE topology still work? | Precursor increases; pre/main/post FFE improves adjacent-cluster eye proxy 3.48 → 7.73 under same shape-noise budget |
| AGC / RX offset | What does calibration actually correct? | Gain positions the waveform; DC calibration removes common translation, not ISI |
| CTLE | How much boost is useful? | Historical eye proxy peaks at 4 dB among 0/4/8/11 dB choices |
| ADC | Is more resolution or more range always better? | ENOB loss raises random error; range trades code granularity against clipping |
| Thresholds | What if the decision boundary moves? | Use threshold-aware margin rather than cluster separation alone |

Historical results use their own experimental definitions and should not be mixed with the final reference score.

### Shared FFE resource: topology before tap count

![Two-tap versus three-tap FFE](figures/historical/024_ffe_topology_distribution.png)

The precursor and postcursor share the same constraint, `10 log10(1+w_pre²+w_post²) ≤ 0.3 dB`. This is a main-fixed coefficient-norm/white-noise shape proxy, not a complete receiver noise figure. The historical 3-tap design uses approximately `[-0.1100,1,-0.2437]`, recovering vertical quality without adding side-tap budget.

### CTLE operating-point selection

![CTLE strength trade-off](figures/historical/052_ctle_eye_quality.png)

The tested 4 dB asymptotic boost achieves the best historical eye proxy (8.3067), whereas stronger boost increases the noise RMS and does not improve the final eye. CTLE, FFE and DFE share the equalization workload; the preferred setting is not necessarily the one with the smallest digital tap sum.

## Final reference results — reproduced

The original seven cases were executed twice (direct reference and wrapper) with matching printed results. The final metric is the minimum, over the four transmitted levels, of the distance from the cluster mean to its nearest decision boundary divided by that cluster's standard deviation. It is a threshold-aware dimensionless margin, not physical eye height or standards Q.

![Margin across seven cases](figures/reproduced/margin_summary.png)

| Case | Worst normalized margin | Observed errors / validation symbols | Observed SER |
|---|---:|---:|---:|
| Nominal | 6.1695 | 0 / 117148 | 0 |
| RLM inner 0.75 | 5.4572 | 0 / 117532 | 0 |
| RX BW 26 GHz | 5.5125 | 0 / 116540 | 0 |
| ENOB 4 | 4.6749 | 0 / 117820 | 0 |
| ADC FS 0.75 x peak | 5.8059 | 0 / 118268 | 0 |
| Middle threshold +0.70 | 1.1010 | 3980 / 117148 | 3.3974e-2 |
| Combined stress | 3.0807 | 35 / 117052 | 2.9901e-4 |

The largest margin loss for the *tested perturbations* comes from residual slicer offset, followed by ENOB loss. This is not an intrinsic ranking across hardware technologies. The threshold residual is added only after calibration, so upstream CDR and EQ do not experience that displacement during adaptation. Clipping fractions refer to the oversampled ADC waveform, not symbol centers.

![Per-level margin](figures/reproduced/per_level_margin.png)

### Supplemental matched diagnostic — combined stress

The original combined case uses inner levels ±0.80, RX BW 29 GHz, ENOB proxy 4.5, range 0.80 times peak and +0.30 middle-threshold residual. A new run retains the same data, noise, configuration and source functions but removes the residual threshold displacement.

| Metric | Combined residual +0.30 | Combined residual 0 |
|---|---:|---:|
| Minimum normalized margin | 3.0807 | 4.8772 |
| Validation errors | 35 / 117052 | 0 / 117052 |
| Centered timing std | 0.014490 UI | 0.014490 UI |
| FFE shape penalty | 0.299957 dB | 0.299957 dB |

![Matched threshold ablation](figures/reproduced/supplemental_threshold_margin.png)

Correcting the residual restores part of the margin and removes the observed errors in this finite test, without changing upstream timing and EQ. The margin remains below nominal because the other impairments remain. This is an additional diagnostic, not a historical result or proof of a zero-error link.

## Engineering conclusion

Finite bandwidth and deterministic ISI are addressed through TX FIR, CTLE and digital EQ; precursor ISI requires a suitable feedforward path. PAM4 level compression needs transmitter-level design and suitable slicer calibration. RX offset needs DC calibration, ADC uncertainty needs converter/noise design, and clipping requires dynamic-range management. Decision-boundary errors need threshold calibration. Adding EQ taps cannot solve every AFE problem.

## Technical documentation and evidence

| Document | Scope |
|---|---|
| [01 — TX AFE and pre-emphasis](docs/01_tx_afe_and_preemphasis.md) | TX bandwidth, RLM-style proxy, swing and cursor trade-offs |
| [02 — RX AFE and CTLE](docs/02_rx_afe_and_ctle.md) | RX bandwidth, FFE topology, AGC, offset, CTLE sweep |
| [03 — ADC and slicer](docs/03_adc_and_slicer.md) | Resolution, ENOB proxy, range/clipping, threshold calibration |
| [04 — Integrated validation](docs/04_integrated_validation.md) | Final architecture, staged training, all cases and matched diagnostic |
| [05 — Verification scope](docs/05_verification_scope.md) | Assumptions, metrics, provenance and reproducibility |
| [Figure index](figures/README.md) | Historical and reproduced evidence |

Results: [scenario summary](results/scenario_summary.csv), [detailed metrics](results/scenario_details.json), [per-level metrics](results/per_level_metrics.csv), [supplemental comparison](results/supplemental_threshold.csv), [original run log](results/original_run.log).

## Reproduce

```bash
python -m pip install -r requirements.txt
python src/afe_link.py
# Headless export, with optional extra matched diagnostic:
python src/reproduce.py --output rerun --supplemental
```

`afe_link.py` is the original source unchanged except for its filename. `reproduce.py` saves the plots and exports metrics without changing the core algorithm. The earlier phase scripts were not included in the source archive; historical evidence is separated from executed tests.

## Limitations

Fixed seeds and finite validation lengths; case-specific retraining, offline range/AGC and lock reference, known channel cursor normalization, ENOB and RLM proxies, and no complete slip detector, BER/FEC, JTOL or hardware compliance testing. Zero observed errors does not imply zero true SER. See the full [verification scope](docs/05_verification_scope.md) for measurement definitions.
