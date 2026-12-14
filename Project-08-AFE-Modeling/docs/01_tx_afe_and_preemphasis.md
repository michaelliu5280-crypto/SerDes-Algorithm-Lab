# 01 — Transmitter AFE and swing-constrained pre-emphasis

[Project overview](../README.md) · [Evidence index](../figures/README.md)

All results in this document are **historical** results from the original development report, pages 1–16. The supplied final source does not contain the intermediate isolated-test scripts. Different cursor windows, seeds and calibration setups were used across phases; compare values within each experiment rather than across different experiments.

## 1. Finite TX bandwidth

A rectangular PAM4 waveform assumes instantaneous transitions. A first-order low-pass approximation models finite settling:

$$a=e^{-2\pi f_{3dB}T_s},\quad y[n]=(1-a)x[n]+ay[n-1].$$

At 56 GBd the UI is 17.857 ps; at 8 samples/UI the grid is 448 GSa/s (a simulation grid, not a physical ADC rate requirement). A 35 GHz analog pole gives an approximate 10–90% rise time of 10 ps (0.56 UI) and a continuous-time magnitude loss of approximately 2.15 dB at 28 GHz. The matched-pole discrete response is an approximation to the continuous-time filter.

![TX response](../figures/historical/002_tx_frequency_response.png)
![Finite transition](../figures/historical/003_tx_waveform.png)

The synthetic channel uses `IL(f) = 1.1 sqrt(f_GHz) + 0.22 f_GHz` dB, with an approximate minimum-phase response. At 28 GHz the target insertion loss is 11.98 dB. The historical pulse study shows finite TX bandwidth widens the pulse even before additional RX impairments.

![Pulse comparison](../figures/historical/006_tx_pulse_response.png)
![Cursor comparison](../figures/historical/007_tx_symbol_cursors.png)

| Historical metric | Ideal TX | 35 GHz TX |
|---|---:|---:|
| Main cursor | 0.517788 | 0.467079 |
| Normalized ISI magnitude sum | 0.810662 | 1.005772 |
| +1 UI cursor / main | 0.37144 | 0.46420 |
| Centered timing variation (UI) | 0.012095 | 0.013241 |
| Final DFE absolute tap sum | 0.215013 | 0.327831 |
| Worst adjacent-cluster eye proxy | 6.817164 | 4.925628 |
| Observed errors | 0 | 0 |

The cursor magnitude sum rises about 24%; DFE workload rises about 52%. The timing variation only changes modestly, so the tested degradation is predominantly vertical/ISI rather than a large timing failure. Workload is a tap-norm proxy, not measured power or a causal decomposition of all noise.

Evidence: [cursor table](../figures/historical/008_tx_cursor_table.png), [receiver comparison](../figures/historical/010_tx_receiver_comparison.png).

## 2. PAM4 level geometry (RLM-style proxy)

The experiment replaces logical levels `[-3,-1,+1,+3]` with voltage levels `[-3,-0.85,+0.85,+3]`; adjacent spacings change from `[2,2,2]` to `[2.15,1.70,2.15]`. The minimum spacing divided by average spacing is 0.85. This is an RLM-style geometry proxy, not a standardized RLM measurement on a real transmitter.

| Isolated test, noise sigma = 0.45 | Observed SER |
|---|---:|
| Ideal levels, fixed thresholds | 0.019544 |
| Compressed levels, fixed thresholds | 0.023876 |
| Compressed levels, midpoint calibration | 0.023136 |

Midpoints for the compressed levels are `[-1.925,0,1.925]`. Calibration adjusts decision boundaries but cannot restore the missing middle-eye spacing. In the historical full-link test, the three adjacent-cluster quality values change from approximately `[4.93,4.94,4.94]` to `[5.38,4.26,5.39]`. The outer eyes get wider while the middle eye shrinks. CDR and DFE change little in this experiment. These are finite-run comparisons and do not imply that all nonlinear transmitters behave identically.

Evidence: [level geometry](../figures/historical/011_rlm_levels.png), [isolated SER](../figures/historical/012_rlm_ser.png), [full-link comparison](../figures/historical/015_rlm_full_link.png).

## 3. TX FIR workload sharing

Reuse the Project 02 swing-constrained TX FIR concept. Compare `[1,0]` with `[0.82,-0.18]` using a two-tap FIR. The absolute tap sum stays at one, while DC gain decreases to 0.64. This is a normalized swing bound, not a driver current/power model.

$$u[n]=0.82v[n]-0.18v[n-1].$$

![TX FIR cursor comparison](../figures/historical/017_tx_fir_cursors.png)
![Eye quality](../figures/historical/018_tx_fir_eye_quality.png)

| Historical metric | FIR off | FIR on |
|---|---:|---:|
| Main cursor | 0.467079 | 0.377426 |
| Normalized ISI magnitude sum (this test's window) | 0.926164 | 0.535452 |
| FFE post tap | -0.266833 | -0.267378 |
| DFE absolute tap sum | 0.327831 | 0.079427 |
| Worst adjacent-cluster eye proxy | 4.925628 | 4.998145 |
| Observed errors | 0 | 0 |

The main cursor decreases approximately 19%, but the DFE tap sum falls approximately 76%. The improvement is not free: transmit amplitude budget is reallocated to pre-emphasis. This establishes a rationale for distributing equalization across TX and RX rather than asking the DFE to cancel every postcursor.

[Original comparison](../figures/historical/019_tx_fir_comparison.png).
