# Hardware-Constrained 56 GBd PAM4 Channel Equalization

**Project 07 | Python / NumPy | Adaptive FFE / DFE | Second-order digital CDR | Channel stress analysis**

## Overview

A 112 Gbps raw-rate PAM4 receiver behavioral model integrating a physics-informed synthetic lossy channel, second-order timing recovery, a constrained 2-tap adaptive FFE and a 3-tap adaptive DFE. The objective is to allocate limited equalization resources, quantify the trade-off between residual ISI and noise amplification, and diagnose channel-specific failure mechanisms rather than assume ideal timing or unlimited tap precision.

## Architecture

```mermaid
flowchart LR
    TX[PAM4 TX] --> CH[Synthetic channel]
    CH --> N[AWGN / sampling jitter]
    N --> S[Early / center / late sampler]
    S --> TED[Raw-sample early-late TED]
    TED --> PI[32-UI PI updates / 8-UI latency]
    PI --> S
    S --> FFE[2-tap bounded FFE]
    FFE --> G[Training-calibrated gain]
    G --> DFE[3-tap DFE subtraction]
    DFE --> SL[PAM4 slicer]
    SL --> DFE
```

Source uses known channel pulse peak and symbol index as timing reference; CDR is computed before EQ stages and there is no EQ→TED feedback path. See [integration details](docs/03_integrated_receiver.md).

| Parameter | Final model |
|---|---|
| Symbol rate / waveform resolution | 56 GBd / 8 samples/UI |
| Channel loss | 1.1√f_GHz + 0.22 f_GHz dB; 11.98 dB at 28 GHz |
| CDR | Early-late, Kp=0.02, Ki=2.5e−5, 32 UI accumulated TED, 8 UI feedback delay, 1/32 UI phase resolution |
| FFE | [1,w₁], 0.3 dB shape-noise budget; abs(w₁) ≤ 0.26743 |
| DFE | Three postcursor coefficients, actual past decisions in DD and frozen validation |
| Bring-up | Offline lock → 2k settle → 20k FFE → gain → 20k DFE → 50k joint DD → frozen validation |

## Key results

### 1. Limited tap budget and allocation

Historical ideal-timing no-EQ case: 22,422/97,998 errors (22.88% SER); fixed 3-tap FFE: 43/97,998 (0.04388% SER). Later stages evaluated tap placement, supervised LMS, step-size sensitivity and DD tracking. A 3-tap DFE cancels dominant postcursors without linearly filtering noise under correct decisions, but feedback errors can recursively propagate. FFE and DFE must be optimized for the **effective channel after FFE** rather than reuse standalone DFE taps.

![Historical channel pulse and cursors](figures/historical/007_pulse_and_cursors.png)

![Historical fixed FFE amplitude distribution](figures/historical/017_fixed_ffe_clusters.png)

See [channel and FFE development](docs/01_channel_and_ffe.md) and [DFE and architecture](docs/02_dfe_and_architecture.md), including deliberate error injection, architecture comparisons and 0.3 dB constraint derivation.

### 2. Final integrated receiver — executable original scenarios

| Metric | Baseline | Combined timing stress |
|---|---:|---:|
| Frequency offset | +50 ppm | +500 ppm |
| AWGN / RJ | 0.02 / 0 | 0.05 / 0.020 UI RMS |
| SJ | none | 73.5 MHz / 0.15 UIpp |
| Mean frequency correction | −49.994 ppm | −500.007 ppm |
| Centered timing standard deviation | 0.01218 UI | 0.04978 UI |
| Timing bias | −0.13823 UI | −0.13931 UI |
| FFE shape penalty | 0.29985 dB | 0.29933 dB |
| DFE L1 | 0.21501 | 0.22035 |
| DD errors | 0/50,000 | 0/50,000 |
| Frozen errors | 0/218,113 | 0/220,088 |
| Worst normalized eye quality | 6.8319 | 5.2876 |

![Integrated timing](figures/reproduced/combined/cdr_timing_full_run.png)

![Adaptive FFE](figures/reproduced/baseline/joint_dd_ffe.png)

![Adaptive DFE](figures/reproduced/baseline/joint_dd_dfe.png)

![Baseline amplitude clusters](figures/reproduced/baseline/final_pam4_clusters.png)

The baseline agrees with the final report. Both original scenarios complete, with no observed errors over these finite validation intervals. Combined timing stress reduces Q and increases centered timing fluctuation. The reported 0.3 dB penalty is a main-fixed FIR shape proxy, not total receiver noise; lock is an offline diagnostic, and the normalized eye quality is a cluster metric rather than physical eye height.

### 3. Channel-specific stress — historical evidence and new corner experiments

The original development explored reflection, notch, package roll-off/resonance and independent crosstalk. The final provided code includes only baseline and combined timing stress, so an explicit **supplemental** runner reconstructs those four channel concepts with fixed final architecture and retraining for each. Exact historical corner scripts are not available; both evidence sets are preserved separately.

![Historical notch cursor structure](figures/historical/082_notch_cursors.png)

| Supplemental case | Frozen errors | Observed SER | Worst Q | DFE L1 |
|---|---:|---:|---:|---:|
| baseline | 0/218113 | 0 | 6.832 | 0.215 |
| reflection | 0/218209 | 0 | 5.550 | 0.338 |
| deep_notch | 0/218241 | 0 | 3.161 | 0.760 |
| package | 2/217601 | 9.19113e-06 | 3.313 | 0.520 |
| crosstalk | 37/219201 | 0.000168795 | 2.848 | 0.247 |

![Reconstructed scenario Q](figures/reproduced/worst_eye_quality.png)

![Reconstructed DFE workload](figures/reproduced/dfe_magnitude_sum.png)

Reflection at +3 UI falls within the DFE span; notch and package impose substantially larger feedback workload; independent crosstalk has low Q despite only moderate DFE coefficient growth. This comparison is model-specific. The reconstructed notch gave zero observed errors (historical notch did not); no claim of exact historical reproduction. See [all stress results and failure analysis](docs/04_stress_and_channel_corners.md).

## Detailed technical documentation

| Chapter | Content |
|---|---|
| [01 — Channel and FFE](docs/01_channel_and_ffe.md) | Clean baseline, frequency/pulse modeling, no EQ, fixed FFE, LMS, tap placement, step size, DD |
| [02 — DFE and architecture allocation](docs/02_dfe_and_architecture.md) | Oracle vs actual feedback, injected errors, recursive propagation, FFE/DFE handoff, constrained adaptation |
| [03 — CDR integration](docs/03_integrated_receiver.md) | TED equilibrium, lock definition, CDR retraining, staged DD, original scenario reruns |
| [04 — Stress and channel corners](docs/04_stress_and_channel_corners.md) | PPM, RJ, SJ, combined, reflection, notch, package, crosstalk; historical vs reconstructed |
| [05 — Verification scope](docs/05_reproducibility_and_scope.md) | Implementation assumptions, metric definitions, reproducibility and limitations |

[Complete figure index](figures/README.md) · [Run summary CSV](results/scenario_summary.csv) · [Historical channel pairs](results/historical_channel_pairs.csv) · [Original source](src/channel_equalization.py)

## Reproduce

From the project folder:

```bash
python -m pip install -r requirements.txt
python src/reproduce.py --case original --output reproduced_original
python src/reproduce.py --case all --output reproduced_all
```

`original` runs both supplied scenarios; `all` adds the four explicitly reconstructed corners. Original source is preserved byte-for-byte, and the runner edits only an in-memory copy. See [verification scope](docs/05_reproducibility_and_scope.md) for exact assumptions and output format.

## Limitations

Synthetic, cropped minimum-phase channel, simulation-aided timing reference, offline lock diagnostic, floating-point implementation, separate CDR and EQ computation with no reverse feedback, labeled training, gap-history initialization caveat, fixed seeds, per-case retraining and finite observation windows. No measured S-parameters, ADC/AFE model, hardware implementation, true JTOL/compliance or FEC. Zero observed errors is not zero true SER. Historical runs are evidence, not all executable in the final supplied source.
