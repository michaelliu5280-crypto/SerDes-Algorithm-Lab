# 03 — Final Channel Sweep and Engineering Conclusions

## Experiment configuration

The supplied `goal.py` contains the final experiment, not all intermediate scripts. It generates random NRZ training sequences (3,000 symbols) using NumPy seeds 0–99, applies symbol-spaced convolution and compares to the known sequence with fixed delay = 1. Seven deterministic channels are evaluated at eight scalar metric-noise levels: 0, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05 and 0.08. The full run contains 5,600 trials and 56 condition summaries. Each trial compares the controller result against exhaustive search of the 64 raw codes using the same training data. The codebook, controller and random-seed scheme are unchanged.

| Channel | Impulse response |
|---|---|
| weak_isi | [1, 0.08, 0.03] |
| mild_isi | [1, 0.20, 0.08] |
| medium_isi | [1, 0.35, 0.15] |
| strong_isi | [1, 0.55, 0.25] |
| long_tail | [1, 0.30, 0.20, 0.12, 0.08] |
| post2_dominant | [1, 0.10, 0.55, 0.15] |
| mixed_sign | [1, 0.30, −0.20, 0.10] |

## Reproduced final results

At sigma = 0.01:

| Channel | Success (±1 code) | Mean MSE ratio | Mean true MSE | Mean grid MSE | Mean measurements |
|---|---:|---:|---:|---:|---:|
| weak_isi | 73% | 1.3902 | 0.005062 | 0.003642 | 95.04 |
| mild_isi | 76% | 1.0581 | 0.020313 | 0.019195 | 120.72 |
| medium_isi | 91% | 1.0080 | 0.048483 | 0.048099 | 148.08 |
| strong_isi | 53% | 1.0136 | 0.096378 | 0.095088 | 192.24 |
| long_tail | 91% | 1.0068 | 0.055166 | 0.054793 | 149.28 |
| post2_dominant | 93% | 1.0017 | 0.230555 | 0.230160 | 149.76 |
| mixed_sign | 98% | 1.0024 | 0.093167 | 0.092941 | 124.56 |

![success by channel](../figures/reproduced/success_by_channel.png)

![mse ratio by channel](../figures/reproduced/mse_ratio_by_channel.png)

![measurement cost by channel](../figures/reproduced/measurement_cost_by_channel.png)

![post tap by channel](../figures/reproduced/post_tap_by_channel.png)

![success vs noise](../figures/reproduced/success_vs_noise.png)

![mse ratio vs noise](../figures/reproduced/mse_ratio_vs_noise.png)

All values above are from a fresh execution, and the [full CSV](../results/channel_sweep.csv) stores unrounded condition aggregates. The final source emits rounded console values in the [run log](../results/run.log). 

## Interpretations and stress boundaries

- At zero measurement noise six channels meet the ±1 code criterion in all 100 trials, while strong_isi succeeds in 85/100. This reveals the effect of the local stopping rule and fixed threshold, not only noise.
- Weak_isi has grid MSE ≈ 0.003642; at sigma 0.01, mean final MSE ≈ 0.005062 and mean per-trial ratio 1.3902. A small denominator makes ratio sensitive to small absolute differences. Both metrics should be reported.
- Post2_dominant has mean grid MSE ≈ 0.230160. Its 93% code success and ratio 1.0017 at sigma 0.01 do not eliminate its large residual MSE. The first-post-only architecture is the limiting factor in this case.
- Strong_isi gives 53% success at sigma 0.01 even though its mean MSE ratio is only 1.0136. Code-space accuracy and metric-space quality need not agree. The result alone does not establish a link failure or a physical noise margin.
- At sigma 0.08 the weakest code success is 16% (strong_isi), the highest 34% (mixed_sign); weak_isi's mean ratio reaches 2.7744. High measurement uncertainty is a genuine limitation.

## Historical final evaluation

The original report first sweeps through sigma 0.02 (pp. 38–43) and then extends to 0.08 (pp. 44–45). Original plots and tables are retained for traceability. Reproduced plots above are preferred for numerical claims from the supplied final program.

![channel success sigma001](../figures/historical/58_channel_success_sigma001.png)

![channel ratio sigma001](../figures/historical/59_channel_ratio_sigma001.png)

![channel cost sigma001](../figures/historical/60_channel_cost_sigma001.png)

![channel post sigma001](../figures/historical/61_channel_post_sigma001.png)

![moderate noise ratio](../figures/historical/62_moderate_noise_ratio.png)

![moderate noise success](../figures/historical/63_moderate_noise_success.png)

![moderate noise table a](../figures/historical/64_moderate_noise_table_a.png)

![moderate noise table b](../figures/historical/65_moderate_noise_table_b.png)

![extended noise ratio](../figures/historical/67_extended_noise_ratio.png)

![extended noise success](../figures/historical/68_extended_noise_success.png)

## Final architecture decision and next steps

Retain a two-active-coefficient TX FIR, a discrete codebook, unit L1 swing allocation and a receiver-side MSE controller. Use eight averages, fixed threshold 0.001 and 4 → 1 search as the selected design in this study. For severe multi-cursor ISI, consider a second post tap or RX equalization rather than indefinitely strengthening a single post tap. For high metric noise or time-varying channels, adaptive measurement budgets and background tracking are potential future directions, not implemented features.

## Verification boundary

This is not an independent test-set study or a real TX/RX protocol. The final MSE uses the same training symbols as the search; training boundary samples are included in the original code. The model has no waveform timing/jitter recovery or CDR, no analog frontend, no physical voltage-noise sweep in the final source, no BER evaluation in that final sweep, and no measured hardware overhead. Historical early-stage NRZ noise and tap-count studies remain separate from the reproduced metric-noise experiment. See the [project README](../README.md) for execution instructions.
