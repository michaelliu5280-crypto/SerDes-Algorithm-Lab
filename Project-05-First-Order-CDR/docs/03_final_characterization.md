# 03 — Final acquisition and residual jitter characterization

Source: historical report pp. 32–37; original final source and reproduced CSVs.

## Acquisition and selected jitter points

Each case uses 100,000 payload symbols plus 200 guard symbols on either side. Symbol/RJ/AWGN seeds are 1/100/200. Lock is the first start index of 200 consecutive truth-based unwrapped timing errors strictly inside ±2 samples (±0.25 UI). The original code reports the start of this window, not the moment a causal detector could confirm it. Index 40 corresponds to 0.714 ns at 56 GBd. Index 239 is the last sample in the qualifying window (~4.27 ns from index 0); a real receiver does not observe the truth metric directly.

| SJ case | Errors / symbols | Lock index | Post-lock errors / symbols | Wrapped RMS (UI) |
|---|---:|---:|---:|---:|
| 1.333 MHz / 0.15 UIpp | 4 / 100000 | 40 | 0 / 99960 | 0.0151895 |
| 4 MHz / 0.05 UIpp | 4 / 100000 | 40 | 0 / 99960 | 0.0153279 |
| 40 MHz / 0.05 UIpp | 4 / 100000 | 40 | 0 / 99960 | 0.0167388 |

![Acquisition comparison](../figures/reproduced/acquisition_comparison.png)
![Error events](../figures/reproduced/acquisition_error_events.png)
![RMS](../figures/reproduced/validation_rms.png)

All four errors occur at indices 13, 28, 32, 35 for all three cases. Under an independent identically distributed Bernoulli-error assumption, zero observed errors over 99,960 symbols corresponds to a one-sided 95% upper bound of approximately 3.0e-5 on SER; this assumption is not guaranteed for CDR errors and shared-seed cases must not be pooled as independent trials. The original pass criterion is lock found, zero observed post-lock symbol errors and mean slip proxy zero. The slip proxy rounds the mean unwrapped phase error in UI; it can hide brief or offsetting excursions. Additional diagnostics from the same run count samples with nearest-UI offset not zero and transitions of this rounded offset: all zero after lock in the three cases. This is still a sampled diagnostic, not a proof of unlimited slip-free operation.

## Residual jitter transfer

The final sweep uses 80,000 symbols per point and discards the first 5,000. SJ=0.05 UIpp, or 0.2 samples peak. At each frequency the source projects unwrapped residual timing onto sine and cosine references, using the known injected frequency:

`a = (2/L) sum(e[n] sin(2*pi*f*n/Rs))`

`b = (2/L) sum(e[n] cos(2*pi*f*n/Rs))`

`H_res = sqrt(a^2+b^2)/A_in`, `H_res_dB = 20 log10(H_res)`.

The reference includes the guard offset. This original projection estimator assumes approximately orthogonal sine/cosine references and can be biased by finite non-integer periods, DC or noise; it is not a DC-inclusive least-squares fit. The lowest frequency contains about 5.36 observed cycles. Phase quantization and decision-dependent TED also make the model nonlinear.

| SJ MHz | H_res | dB |
|---:|---:|---:|
| 4 | 0.024283 | −32.29 |
| 12 | 0.132916 | −17.53 |
| 40 | 0.396551 | −8.03 |
| 80 | 0.678543 | −3.37 |
| 83 | 0.703041 | −3.06 |
| 120 | 0.855736 | −1.35 |

![Residual transfer](../figures/reproduced/residual_transfer_linear.png)
![Residual transfer dB](../figures/reproduced/residual_transfer_db.png)

The original report identifies approximately 83 MHz (0.00148 cycles/UI) as the effective tracking bandwidth based on the residual −3 dB criterion. At 83 MHz the measured value is −3.06 dB, so this is a near-crossing estimate, not an exact fitted pole frequency. The residual transfer behaves high-pass-like in this sweep; the recovered-clock JTF is a different metric. Neither curve alone establishes jitter tolerance.

## Reproducibility and engineering decision

The supplied final source is unchanged; the new wrapper exports per-case metrics and figure files and checks sample-level alignment. Both the source main program and wrapper ran successfully in the recorded environment and agree on the printed results. Historical waveform, stress and acquisition-sweep figures are retained but cannot be independently reproduced with the single supplied final script. No early code has been reconstructed or represented as original work.

The final design is a useful first-order reference for later second-order CDR work. The historical harmful tracking and false alignment examples are retained because lock, tracking and data recovery must be validated separately. The project demonstrates a behavioral architecture, not full JTOL, BER compliance, timing closure, or verified hardware power/area. The original source's final printed summary contains fixed claims; use the preceding computed output and CSVs for evidence.

[Validation CSV](../results/validation.csv) · [Residual transfer CSV](../results/residual_transfer.csv) · [Original script](../src/first_order_cdr.py)
