# 01 — Least-squares RX FIR and hardware constraints

[Project overview](../README.md) · [Figure index](../figures/README.md)

## 1. Baseline and inverse-filter design (notebook pp. 1–2)

The initial symbol-spaced channel is `h = [1, 0.35, 0.15]`. Without EQ the residual-to-main cursor ratio is 0.5. A three-coefficient linear RX equalizer is obtained by solving `min_w ||H w - d||²`, where the columns of H are shifted copies of h and the desired response is `[0, 1, 0, 0, 0]`. The main cursor is at index 1 (zero-based); the equalizer introduces this symbol delay. The metric is `ISI ratio = sum(abs(c[k]), k != main) / abs(c[main])` for `c = h * w`. It is an L1 cursor ratio, not an energy ratio.

Historical floating-point coefficients are approximately `[0.001448, 0.995998, -0.350311]`. The ISI ratio falls from 0.5 to about 0.0826. With additive noise the notebook reports input noise power 0.1222 and output 0.1376, about 1.126x, while error rate drops from 0.0238 to 0.0041. These are early historical runs, not results from the two supplied scripts.

![Baseline channel and no-EQ metrics](../figures/historical/01_baseline_numeric.png)

*Historical notebook, p. 1: Baseline channel and no-EQ metrics.*

![Least-squares coefficients and residual ISI](../figures/historical/02_least_squares_numeric.png)

*Historical notebook, p. 1: Least-squares coefficients and residual ISI.*

![Pulse response before and after ideal RX FIR](../figures/historical/03_ideal_pulse_response.png)

*Historical notebook, p. 2: Pulse response before and after ideal RX FIR.*

![Measured noise power and decision error rate](../figures/historical/04_noise_numeric.png)

*Historical notebook, p. 2: Measured noise power and decision error rate.*

## 2. Strength scaling (pp. 3–5)

`w(alpha) = w_identity + alpha * (w_LS - w_identity)`, with `w_identity = [0, 1, 0]`. Alpha 0 bypasses EQ except for delay; 1 gives the LS solution; values above 1 may overcompensate. ISI decreases towards alpha 1 and grows again for stronger EQ. Error rate and residual ISI need not have identical optima. For white independent noise at the FIR input, the linear noise power gain is `sum(w²)`; the historical measured ratio includes finite-sample variation. The ADC distortion ratio is not necessarily equal to this white-noise gain.

![Combined response versus alpha](../figures/historical/05_strength_pulse_response.png)

*Historical notebook, p. 3: Combined response versus alpha.*

![Error rate versus alpha](../figures/historical/06_strength_error_rate.png)

*Historical notebook, p. 4: Error rate versus alpha.*

![Noise enhancement versus alpha](../figures/historical/07_strength_noise_gain.png)

*Historical notebook, p. 4: Noise enhancement versus alpha.*

![ISI ratio versus alpha](../figures/historical/08_strength_isi_ratio.png)

*Historical notebook, p. 5: ISI ratio versus alpha.*

## 3. Coefficient precision, range, and tap count (pp. 5–7)

Clip coefficients to `[tap_min, tap_max]`, then round onto `2**bits` uniformly spaced codes. Step is `(tap_max-tap_min)/(2**bits-1)`. The early study chooses a 3-tap RX FIR, 6-bit coefficients and range `[-0.5, 1.0]`. A narrow negative bound prevents enough post-cursor cancellation; coarse precision distorts the desired response. The tap-count plot shows noise gain only, not sufficient evidence to claim more taps never help. Unlike the TX model in Project 02, there is no enforced sum-of-absolute-taps swing constraint at this digital RX FIR; real hardware would still need word-length, overflow, power and latency budgets.

![ISI ratio versus tap precision](../figures/historical/09_precision_isi_ratio.png)

*Historical notebook, p. 5: ISI ratio versus tap precision.*

![Noise enhancement versus tap precision](../figures/historical/10_precision_noise_gain.png)

*Historical notebook, p. 6: Noise enhancement versus tap precision.*

![Noise enhancement versus tap count](../figures/historical/11_tap_count_noise_gain.png)

*Historical notebook, p. 6: Noise enhancement versus tap count.*

![ISI ratio versus tap range](../figures/historical/12_tap_range_isi_ratio.png)

*Historical notebook, p. 7: ISI ratio versus tap range.*

## 4. ADC resolution and absolute distortion (pp. 7–10)

Digital equalization works on ADC codes, not the original analog waveform. The early sweep shows more severe errors at 4-bit and especially 3-bit ADC resolution in its test setup. The distortion enhancement ratio can remain almost unchanged even as absolute input/output distortion power rises. Report both, rather than choosing resolution by gain ratio alone. The historical plots use earlier configurations; the precise source for these sweeps was not archived.

![Distortion gain versus ADC resolution](../figures/historical/13_adc_resolution_distortion_gain.png)

*Historical notebook, p. 8: Distortion gain versus ADC resolution.*

![Error rate versus ADC resolution](../figures/historical/14_adc_resolution_error_rate.png)

*Historical notebook, p. 8: Error rate versus ADC resolution.*

![Absolute input/output distortion power](../figures/historical/15_adc_resolution_distortion_power.png)

*Historical notebook, p. 9: Absolute input/output distortion power.*

![Additional distortion enhancement ratio sweep](../figures/historical/16_adc_resolution_distortion_ratio.png)

*Historical notebook, p. 10: Additional distortion enhancement ratio sweep.*

![Quantization error power versus ADC resolution](../figures/historical/17_adc_resolution_quant_error.png)

*Historical notebook, p. 10: Quantization error power versus ADC resolution.*

## 5. PAM4 transition (pp. 10–11)

The receiver is extended from binary decisions to PAM4 levels `[-3,-1,+1,+3]`, with fixed thresholds `[-2,0,+2]` and Gray labels `00,01,11,10`. The historical baseline uses 5-bit ADC, full-scale 4.5 and 6-bit FIR coefficients; the histogram verifies four clusters, but is a sample histogram, not a time-domain eye diagram. The notebook records SER 0.00068 and BER 0.00034 for this earlier run; different seeds/stages can give different rates.

![PAM4 output sample histogram](../figures/historical/18_pam4_histogram.png)

*Historical notebook, p. 10: PAM4 output sample histogram.*

![PAM4 baseline configuration and cluster statistics](../figures/historical/19_pam4_numeric.png)

*Historical notebook, p. 11: PAM4 baseline configuration and cluster statistics.*

Continue: [ADC operating point and composite score](02_adc_and_robust_score.md).
