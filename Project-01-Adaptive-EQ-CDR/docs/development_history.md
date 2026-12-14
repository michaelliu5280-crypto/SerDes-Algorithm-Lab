# Historical development and experiment figures

All 19 historical figures are retained in presentation/report order. The captions distinguish observed behavior from hypotheses. These are earlier selected simulations, not fresh measurements of the packaged final receiver. Values read from plots are approximate; sample indices and amplitudes are kept in their original normalized units.

## 1. Equalization

![Baseline: before/after LMS; the after-EQ plot is symbol-derived.](../figures/01_baseline_lms.png)

*Baseline: before/after LMS; the after-EQ plot is symbol-derived.*

![Fixed EQ in a short channel; MSE approximately -16 to -18 dB.](../figures/02_fixed_eq_short.png)

*Fixed EQ in a short channel; MSE approximately -16 to -18 dB.*

![Same setting under reflection; MSE approximately -4 to -5 dB.](../figures/03_fixed_eq_reflection.png)

*Same setting under reflection; MSE approximately -4 to -5 dB.*

![Adaptive LMS in a short channel; approximately -18 to -20 dB.](../figures/04_adaptive_short.png)

*Adaptive LMS in a short channel; approximately -18 to -20 dB.*

![Adaptive LMS in a long channel; approximately -18 dB.](../figures/05_adaptive_long.png)

*Adaptive LMS in a long channel; approximately -18 dB.*

![Adaptive LMS in a reflective channel; approximately -19 dB.](../figures/06_adaptive_reflection.png)

*Adaptive LMS in a reflective channel; approximately -19 dB.*

The earliest tests assume known sampling timing and relatively generous tap resources. A channel-dependent equalizer is necessary; DFE handles postcursor ISI rather than removing arbitrary noise.

## 2. Timing recovery and staged acquisition

![Offset and jitter with fixed sampling; phase does not reach the nominal reference.](../figures/07_fixed_sampling_offset_jitter.png)

*Offset and jitter with fixed sampling; phase does not reach the nominal reference.*

![Concurrent EQ/CDR adaptation: poor convergence; loop interaction is a hypothesis, not separately proven.](../figures/08_concurrent_eq_cdr.png)

*Concurrent EQ/CDR adaptation: poor convergence; loop interaction is a hypothesis, not separately proven.*

![Staged adaptation in a short channel.](../figures/09_staged_short.png)

*Staged adaptation in a short channel.*

![Staged adaptation in a short channel with SJ.](../figures/10_staged_short_jitter.png)

*Staged adaptation in a short channel with SJ.*

![Staged adaptation in a long channel.](../figures/11_staged_long.png)

*Staged adaptation in a long channel.*

![Staged adaptation in a long channel with jitter.](../figures/12_staged_long_jitter.png)

*Staged adaptation in a long channel with jitter.*

![Staged adaptation in a reflective channel.](../figures/13_staged_reflection.png)

*Staged adaptation in a reflective channel.*

![Staged adaptation in a reflective channel with SJ.](../figures/14_staged_reflection_jitter.png)

*Staged adaptation in a reflective channel with SJ.*

Early staged adaptation freezes CDR updates while EQ adapts, then activates timing recovery. The final ML implementation instead freezes both until feature inference.

## 3. Frequency offset and failure analysis

![200 ppm stress: the tested first-order configuration fails to track stably.](../figures/15_first_order_200ppm.png)

*200 ppm stress: the tested first-order configuration fails to track stably.*

![False eye illusion: apparent eye opening does not establish timing lock.](../figures/16_false_eye_illusion.png)

*False eye illusion: apparent eye opening does not establish timing lock.*

![Reflection case with known-PPM precompensation: final tap distribution; causal interpretation is uncertain.](../figures/17_reflection_taps.png)

*Reflection case with known-PPM precompensation: final tap distribution; causal interpretation is uncertain.*

Limited tap resources and adaptive tap allocation were investigated, but dynamic allocation and leakage LMS were not completed. A first-order loop can tolerate some static offset; failure of this configuration is not a universal limit. Known-PPM precompensation is a diagnostic, not blind estimation.

## 4. ML-assisted frequency compensation

![Selected historical ML-assisted case: drift and compensation approach each other.](../figures/18_historical_ml_drift.png)

*Selected historical ML-assisted case: drift and compensation approach each other.*

![Historical phase trim, residual integral state and slicer MSE.](../figures/19_historical_ml_loop_states.png)

*Historical phase trim, residual integral state and slicer MSE.*

The selected historical result does not establish cross-channel ML generalization. See the [reproduced cases](../README.md#reproduced-results) for explicit counterexamples.

