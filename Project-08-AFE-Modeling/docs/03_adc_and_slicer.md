# 03 — ADC resolution, ENOB proxy, full scale and decision thresholds

[Project overview](../README.md) · [Evidence index](../figures/README.md)

Historical evidence: pages 43–59. The final reference code implements the selected uniform ADC and threshold calibration. The earlier bit-resolution, CTLE and full-scale sweeps are retained as historical evidence, not re-executed from missing scripts.

## 1. Quantization is not clipping

A B-bit uniform mid-rise quantizer over `[-V_FS,+V_FS)` has `2^B` codes and step `Δ=2V_FS/2^B`. Under a uniform, uncorrelated quantization-error approximation, the error standard deviation is `Δ/sqrt(12)`. That approximation is conditional; a discrete PAM4 distribution near code boundaries need not satisfy it. The final implementation saturates the input before assigning a code and reconstructs the bin midpoint.

![Quantization study](../figures/historical/057_quantization_noise.png)

In the isolated ±4 full-scale study, 4-bit levels happen to align near decision boundaries of the ADC codes. Historical measured error RMS is approximately 0.1924, above the uniform approximation 0.1443. The 6- and 8-bit results approach the ideal model. In the historical full-link sweep (a different scale), quantization error RMS is approximately 0.194, 0.0485 and 0.0121 for 4, 6 and 8 bits. Centered CDR timing variation is approximately 0.01248 UI bypass, 0.01596 UI at 4 bits, 0.01263 UI at 6 bits and 0.01256 UI at 8 bits. Coarse ADC quantization also changes early/center/late samples used by the TED. The oversampled ADC here models behavioral quantization; it does not establish a hardware sampling architecture.

Evidence: [isolated resolution](../figures/historical/055_adc_resolution.png), [level statistics](../figures/historical/056_adc_cluster_metrics.png), [full-link summary](../figures/historical/060_adc_link_summary.png), [4-/6-bit details](../figures/historical/061_adc_link_4_6bit.png), [8-bit details](../figures/historical/062_adc_link_8bit.png).

## 2. ENOB proxy

For an ideal full-scale sine wave, `SNR ≈ 6.02 B + 1.76 dB`; this is not a direct PAM4 SER relationship. The historical isolated test used PAM4 RMS in an ENOB-like conversion and reported 5.663 for a nominal target of 6, while targets 5 and 4 yielded approximately 5.001 and 4.002. The mismatch for an ideal quantizer is a reminder that stimulus-dependent SNR and quantization-error distribution matter.

The final model retains 64 nominal codes, with independent Gaussian internal ADC noise selected by the target effective-resolution loss:

$$\sigma_{int}=\frac{\Delta}{\sqrt{12}}\sqrt{\max(2^{2(B-B_{eff})}-1,0)}.$$

This models added random amplitude uncertainty; it is not a measured sine-wave SINAD/ENOB test and does not model INL/DNL, interleaving mismatch, aperture jitter or reference drift explicitly. The source reports the **configured** ENOB proxy, not a measured ENOB. Clipping may invalidate the ideal independent-error approximation.

![ENOB eye quality](../figures/historical/066_enob_eye_quality.png)
![ENOB error](../figures/historical/067_enob_adc_error.png)

Historical full-link ADC error RMS changes from 0.017834 (ideal 6-bit) to 0.035637 (6-bit / ENOB 5), approximately double. Timing variation increases from 0.01248 UI bypass to 0.01380 UI with the degraded ADC. The FFE/DFE cannot cancel independent random amplitude uncertainty by learning deterministic channel taps.

Evidence: [ENOB proxy](../figures/historical/064_enob_proxy.png), [link study](../figures/historical/065_enob_link.png).

## 3. ADC full-scale / clipping trade-off

At fixed resolution, shrinking full scale improves code granularity but can introduce nonlinear clipping. An isolated 6-bit test comparing ±4.0, ±3.2 and ±2.8 illustrates the trade-off. At ±3.2, step is 0.1 versus 0.125 at ±4; 1,524/500,000 samples clipped (0.3048%), yet the reported total error was lower than at ±4.0. The optimum is waveform-dependent; the ADC sees transition overshoot, ISI, gain and noise, not simply four ideal levels.

The historical full-link sweep tested multipliers of waveform peak and selected 0.85. At 0.90 the original coarse sweep already showed improvement with a small amount of clipping. The finer sweep selected 0.85 within its tested range. This is a project-specific operating point, not an industry full-scale recommendation.

[Coarse sweep](../figures/historical/074_adc_range_coarse.png) · [Fine sweep](../figures/historical/075_adc_range_fine.png).

In the **final reproduced** experiment the 0.85 peak multiplier has 1.487% clipping; changing it to 0.75 raises clipping to 7.955%, yet still gives zero observed validation errors. That does not make clipping harmless: the minimum normalized margin falls from 6.1695 to 5.8059. Clipping fraction counts oversampled input points, not the recovered symbol-center samples. The final ADC range is derived using the whole case waveform before internal ADC noise; it is an offline range-setting policy, not a causal AGC/ADC controller. The internal noise also changes with step size, so this is a joint range/noise model comparison.

![Final clipping rates](../figures/reproduced/clipping_rate.png)

## 4. Threshold offset versus front-end offset

A common RX offset moves waveform clusters relative to boundaries; a slicer offset moves a boundary relative to clusters. A middle-boundary shift of +0.35 increases the historical isolated SER from 0.003206 to 0.01005 and disproportionately degrades +1 symbols. Training-based adjacent cluster midpoints provide a simple calibration target.

![Boundary displacement](../figures/historical/076_threshold_offset_distribution.png)
![Per-level asymmetry](../figures/historical/077_threshold_offset_per_level_ser.png)

In a separate historical calibration experiment, the calibrated thresholds are learned from known symbols. The final source similarly estimates all three midpoints using 20k known symbols after joint DD training. It deliberately adds any configured residual only to the middle threshold **after** calibration, for frozen validation. This is not an adaptive comparator-offset loop nor a stress applied to the CDR/DD adaptation. The DFE uses known prior symbols during calibration; subsequent validation uses recursive decisions after known-symbol history initialization.

Evidence: [isolated threshold offset](../figures/historical/078_threshold_offset_ser.png), [calibration comparison](../figures/historical/079_threshold_calibration.png).
