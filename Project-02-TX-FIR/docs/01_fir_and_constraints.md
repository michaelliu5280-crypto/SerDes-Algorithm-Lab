# 01 — FIR Equalization and Hardware Constraints

Source: historical development report, pp. 1–25. Numerical examples in this document are archived experiments; only the final one-post controller in `src/goal.py` was supplied for reproduction. The first stage is intentionally idealized.

## 1. Pulse-response cancellation

For symbol sequence x, TX FIR c and channel h, the combined response is g = c * h and the received sequence is y = x * g. With the main cursor at index m, the original study uses the L1 ISI ratio `sum(abs(g[k]) for k != m) / abs(g[m])`. This is a relative cursor-amplitude metric, not an energy ratio or BER.

For h = [1, 0.35, 0.15], a manual FIR [−0.2, 1, −0.2] produces [−0.2, 0.93, 0.12, 0.08, −0.03]. The post-cursor is reduced, but the pre-cursor consumes margin. A sweep selects [0, 1, −0.35], giving [0, 1, 0, 0.0275, −0.0525] (rounding near-zero values). The no-EQ, manual and optimized ISI ratios are 0.50, 0.4624 and 0.08. The initial unconstrained result is not the final normalized TX setting.

![no eq response](../figures/historical/10_no_eq_response.png)

![manual response](../figures/historical/09_manual_response.png)

![optimized response](../figures/historical/08_optimized_response.png)

![isi ratio sweep](../figures/historical/11_isi_ratio_sweep.png)

## 2. NRZ samples and waveform noise

The historical 50-symbol test reports aligned sample MSE 0.145 without EQ and 0.00364375 with optimized TX FIR (39.79× reduction factor). A separate 190-valid-symbol no-noise slicer check records no decision errors for either case. This is not a zero-BER guarantee. In the historical voltage/sample-domain Gaussian-noise experiment (sigma 0.35, 9,990 valid symbols), no EQ records 259 errors (2.59%), optimized TX FIR records 30 (0.30%). This compares slicer decisions, not scalar MSE-measurement uncertainty used in the final experiment.

![nrz sample comparison](../figures/historical/13_nrz_sample_comparison.png)

![nrz mse](../figures/historical/12_nrz_mse.png)

![no noise decisions](../figures/historical/14_no_noise_decisions.png)

![waveform noise decisions](../figures/historical/15_waveform_noise_decisions.png)

## 3. Link training and quantization

Rather than scoring a known channel response directly, a receiver can compare aligned received samples against a known training sequence: `MSE = mean((rx_samples - training)**2)`. The historical search jointly illustrates tap value and integer sampling delay. Delay 1 is used in the final implementation; the historical delay search is not an implemented continuous-time CDR. With 1,000 training symbols, the early unconstrained grid selects raw post ≈ −0.35.

The early quantized codebook spans [−0.6, +0.2] with 64 uniform codes. The best quantized raw post ≈ −0.34603 rather than −0.35. The final codebook later expands to [−0.6, +0.6] to cover both signs. These are abstract codebooks, not actual transmitter DAC transfer characteristics.

![training grid](../figures/historical/17_training_grid.png)

![sampling delay sweep](../figures/historical/18_sampling_delay_sweep.png)

![quantization numeric](../figures/historical/19_quantization_numeric.png)

![quantization sweep](../figures/historical/20_quantization_sweep.png)

## 4. Swing budget and amplitude/ISI trade-off

With the raw vector `[0, 1, p]`, normalize by the L1 norm `1 + abs(p)`. This bounds the magnitude of the FIR output for unit-amplitude symbols. The early unconstrained optimum p = −0.35 becomes [0, 0.74074, −0.25926] if merely normalized. Re-optimizing under the swing budget instead gives p ≈ −0.21905 and actual taps [0, 0.8203125, −0.1796875]. Historical fixed-target MSE trades residual ISI against amplitude loss: stronger cancellation can reduce the main cursor and worsen the metric when RX gain compensation is absent. The best setting is conditional on the metric, channel and constraint.

![swing constraint sweep](../figures/historical/22_swing_constraint_sweep.png)

## 5. Local code search and channel dependence

The early unconstrained adaptive run steps from code 47 to 20 and matches the grid optimum. Subsequent swing-constrained search compares long-tail, second-post-dominant, negative-post and medium positive channels; selected historical numeric outputs are retained. A negative first post-cursor can require positive TX post compensation. Long-tail and second-post-dominant profiles leave substantial residual ISI with only one active post tap; reaching the optimum of a restricted architecture is not evidence that all channel distortion is removed.

![adaptive search path](../figures/historical/24_adaptive_search_path.png)

![adaptive convergence](../figures/historical/25_adaptive_convergence.png)

![adaptive steps](../figures/historical/23_adaptive_steps.png)

![long tail search](../figures/historical/26_long_tail_search.png)

![long tail numeric](../figures/historical/27_long_tail_numeric.png)

![post2 dominant search](../figures/historical/28_post2_dominant_search.png)

![post2 numeric](../figures/historical/29_post2_numeric.png)

![negative post search](../figures/historical/30_negative_post_search.png)

![negative post numeric](../figures/historical/31_negative_post_numeric.png)

![medium positive search](../figures/historical/32_medium_positive_search.png)

![medium positive numeric](../figures/historical/33_medium_positive_numeric.png)

## 6. Tap-count trade-off

A historical post2-dominant experiment adds a second adjustable post tap. Single-post MSE is 0.2257943, two-post MSE 0.1174384 (1.92× reduction factor); the two-post adaptive result matches its grid reference in that experiment. Its convergence takes 18 iterations versus 13 for single-post. The historical sample-domain noise sweep shows lower slicer-error rates for the two-post design over the tested range. The final choice retains main + post1 to avoid adding a TX degree of freedom under the shared swing budget; residual ISI can motivate RX equalization or a future second TX post tap. This is a design preference, not a measured hardware cost or a universal optimality claim.

![two post numeric](../figures/historical/34_two_post_numeric.png)

![two post improvement](../figures/historical/35_two_post_improvement.png)

![two post tap evolution](../figures/historical/36_two_post_tap_evolution.png)

![one vs two post mse](../figures/historical/37_one_vs_two_post_mse.png)

![one vs two post errors](../figures/historical/38_one_vs_two_post_errors.png)

![one vs two post error rate](../figures/historical/39_one_vs_two_post_error_rate.png)
