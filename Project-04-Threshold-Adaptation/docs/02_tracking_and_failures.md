# 02 — Background tracking and rejected alternatives

[Back to project](../README.md)

Source: original notes pp. 6–22 and supplied `block_adaptive_alpha.py`. Historical figures are preserved; the first-version block characterization is rerun.

## 1. From batch calibration to blocks

A gradual offset ramp from 0 to +0.8 motivates ongoing updates. Historical final thresholds [-1.200753,0.810501,2.837135] were close to expected [-1.2,0.8,2.8]. Average fixed SER was 0.05797 versus adaptive 0.00305.

![Ramp tracking](../figures/historical/10_ramp_tracking.png)
![Ramp SER](../figures/historical/11_ramp_ser.png)

For step changes, use offset 0 for n<40,000; +0.6 for 40,000≤n<70,000; -0.3 afterward. Each block estimates four centers and three midpoint thresholds. The controller uses

$$T[b]=(1-\alpha)T[b-1]+\alpha\widehat{T}[b].$$

Small alpha reduces noise in the estimate but increases response time; large alpha reduces lag but can increase fluctuations. Alpha, not the noise standard deviation sigma, is the smoothing coefficient.

![Step tracking](../figures/historical/13_step_tracking.png)
![Fixed alpha comparison](../figures/historical/15_fixed_alpha_comparison.png)

## 2. First adaptive-alpha controller

Define $e_b=\max_k|\widehat T_k[b]-T_k[b-1]|$. Set alpha to 0.8 if e>0.20, 0.2 if 0.05<e≤0.20, otherwise 0.05. Historical results showed fast transitions and occasional unnecessary switching near the target (blocks 75–90).

![Adaptive tracking](../figures/historical/17_adaptive_alpha_tracking.png)
![Alpha history](../figures/historical/18_adaptive_alpha_history.png)
![Adaptive versus fixed SER](../figures/historical/19_adaptive_alpha_ser.png)

## 3. Rejected smoothing and hysteresis controller

The next experiment replaced the maximum error with RMS over three threshold errors, applied an EWMA with beta=0.2, and explored separate upward/downward switching thresholds (example 0.08 / 0.03). It was intended to suppress switching due to isolated noise, but the historical error trace shows lag after abrupt offset changes and the SER trace shows larger spikes. The original simpler controller was retained at this stage. This negative result is important: smoothing can suppress noise at the cost of late detection.

![Rejected controller SER](../figures/historical/22_controller_failure_ser.png)
![Raw and filtered error](../figures/historical/23_controller_failure_error.png)

## 4. Reproduced block-controller characterization

The supplied `goal` script (renamed `block_adaptive_alpha.py`) uses seed 20, N=100,000, block size 1,000, uniform PAM4, sigma=0.35, and up to 20 clustering iterations per block. The current block's samples determine the thresholds applied to that same block; this is a block/offline-style comparison, not a causal streaming slicer.

| Metric | Reproduced result |
|---|---:|
| Peak SER across first five blocks after first step | 0.007 |
| Peak SER across first five blocks after second step | 0.014 |
| Mean steady-block SER | 0.00320 |
| Alpha switching count | 14 |
| Steady blocks with alpha=0.05 | 68 |
| Steady blocks with alpha=0.20 | 2 |

The original `std_T2=0.340767` pools steady regions with different true offsets, so it is not a jitter measurement. The wrapper also calculates a pooled residual standard deviation after subtracting the true offset: 0.008539. Alpha-specific SER values from 68 versus 2 blocks are not directly comparable as statistically balanced groups.

![Reproduced block SER](../figures/reproduced/block_ser.png)

## 5. Decision-directed estimation

To avoid clustering entire blocks, slice each current sample using existing thresholds, then update the selected level mean only:

$$\hat\mu_d[n+1]=(1-\mu)\hat\mu_d[n]+\mu r[n].$$

Other level means remain unchanged. Midpoints follow the estimated means. Historical fixed +0.4 offset test gave SER 0.00339; estimated thresholds [-1.57116457,0.41979231,2.38692762] were close to the expected [-1.6,0.4,2.4]. Incorrect slicer labels can corrupt the estimates.

![DD levels](../figures/historical/27_dd_center_tracking.png)
![DD thresholds](../figures/historical/28_dd_threshold_tracking.png)

## 6. Rejected guard band

The tested gate skips updates near a decision boundary. In the historical 100,000-sample example it skipped 1,615 samples (1.615%): baseline SER 0.00337 versus guard-band SER 0.00338. The noise sweep showed worse center RMSE for the tested guard band at higher sigma. A far-from-boundary sample is not guaranteed correct, and rejecting samples can bias the class estimate; this does not establish that all possible confidence gates are ineffective.

![Guard-band noise sweep](../figures/historical/31_guard_band_noise_sweep.png)

## 7. DD step and unequal-level stress

Historical midpoint DD with learning rate 0.01 tracked the two common offsets; overall SER 0.0037, first-1,000-sample SER 0.023 / 0.061. An unequal-level drift case with learning rate 0.0175 changed levels to [-2.8,-0.7,1.3,2.6]. Steady SER increased from 0.0035 to 0.018425; overall SER 0.01266. Threshold tracking cannot recreate lost spacing. See [step evidence](../figures/historical/32_dd_step_summary.png) and [unequal-level evidence](../figures/historical/33_dd_unequal_levels.png).

These experiments motivate the final sample-wise DD statistics estimator and common-mode detector described in [Chapter 03](03_dd_map_benchmark.md). Earlier variants without source code were not rerun.
