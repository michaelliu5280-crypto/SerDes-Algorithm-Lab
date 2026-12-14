# 02 — From ideal sampling to a constrained digital loop

Source: historical report pp. 19–31 and final `first_order_cdr.py`.

## Incremental nonidealities

| Historical stage | Open SER | CDR SER | Residual RMS (samples) |
|---|---:|---:|---:|
| Add 50 ppm frequency offset | 0.2437 | 0.0129 | 1.3575 |
| Add 1/32 UI phase resolution | 0.2437 | 0.0144 | 1.3652 |
| Add thresholds −1.8, 0.1, 2.2 | 0.2474 | 0.0159 | 1.3682 |

These are progressive historical experiments, not final-case data. A 50 ppm clock mismatch accumulates 4 samples of drift over 10,000 symbols at 8 samples/UI. The 1/32 UI step is 0.25 samples, implemented through fractional interpolation; it is not 32 physical samples/UI.

![frequency offset tracking](../figures/historical/33_frequency_offset_tracking.png)
![quantized phase tracking](../figures/historical/35_quantized_phase_tracking.png)
![nonideal thresholds](../figures/historical/37_nonideal_thresholds.png)

## Remove oracle-like symbol-center anchoring

The early simulator sampled using a known symbol index, nominal center and disturbance. Such anchoring hides important acquisition/alignment problems. The final model instead initializes a receiver time state at `GUARD*SPS + INITIAL_PHASE`; it advances by SPS per symbol plus delayed phase updates. The environment applies timing warp at the resulting receiver time. True symbol index and true shift are used to calculate diagnostic relative error, not the controller update.

The historical initial-phase sweep shows why this distinction matters: settings 0.0–4.0 samples acquired the intended UI (SER around 0.01); settings 4.5–7.5 instead exhibited mean error near +8 samples and SER around 0.75. For iid equiprobable PAM4, a one-symbol alignment error naturally gives roughly 3/4 mismatch probability. This is a neighboring-symbol false alignment, not necessarily proof of a transient cycle-slip event. See the [complete initial-phase sweep](../figures/historical/40_initial_phase_sweep_log.png) and [actual initial-error sweep](../figures/historical/42_actual_initial_error_sweep_log.png).

| Initial phase (samples) | SER | Mean relative phase (samples) | Lock |
|---:|---:|---:|---|
| 0.0 | 0.0101 | +0.0176 | True |
| 3.5 | 0.0101 | +0.0171 | True |
| 4.0 | 0.0127 | +0.0165 | True |
| 4.5 | 0.7546 | +8.0174 | False |
| 7.5 | 0.7550 | +8.0158 | False |

## Feedback latency and block update

![latency frequency map](../figures/historical/44_latency_frequency_map.png)

The historical latency-vs-frequency heatmap shows high SER islands under some combinations. A high SER alone is not a definitive slip detector. In the final model, early/late TED is evaluated every symbol, accumulated over 32 UI, scaled by MU=0.02 and applied 8 UI after the next nominal update opportunity (`i + 8 + 1`). This is a sum, not an average; the effective loop gain depends on the block length. A smaller update rate is motivated by parallel DSP/pipeline implementations, but no RTL timing or power is modeled.

![block phase updates](../figures/historical/52_block_phase_updates.png)
![acquisition trend](../figures/historical/53_acquisition_trend.png)
![lock acquisition](../figures/historical/54_lock_acquisition.png)

## Final behavioral settings

| Parameter | Value |
|---|---|
| Baud / waveform oversampling | 56 GBd / 8 samples per UI |
| Shaper | [0.05, 0.10, 0.20, 0.30, 0.20, 0.10, 0.05], symmetric, sum 1 |
| PAM4 / thresholds | [−3, −1, +1, +3] / [−1.8, 0.1, 2.2] |
| Nominal center / initial phase | 3.5 / 0.8 samples |
| TED delta | 1 sample (0.125 UI) each side |
| Loop | first order, MU=0.02, 32-UI sum, 8-UI delay |
| Phase quantization | 0.25 samples = 1/32 UI |
| Clock offset | 50 ppm |
| RJ | 0.08 samples RMS = 0.01 UI RMS |
| AWGN | sigma=0.05 normalized amplitude |

The report mentions a 40 kHz / 5 UIpp candidate but the final code validates 1.333 MHz, 4 MHz and 40 MHz only. The smaller final RJ/AWGN settings are chosen modeling assumptions, not a verified compliance noise budget. A first-order phase loop has no independent integral frequency state; sustained clock mismatch is accommodated through phase correction, motivating the second-order study in Project 06.
