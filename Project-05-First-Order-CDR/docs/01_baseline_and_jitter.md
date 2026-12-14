# 01 — Baseline waveform and jitter tracking

Source: historical report, pp. 1–19 (original development evidence; not rerun by the final script).

## PAM4 waveform and sampling phase

Generate iid symbols from {−3, −1, +1, +3} and repeat each symbol eight times. A shaping filter changes abrupt ideal transitions into finite-slope waveforms. A longer impulse response reduces the flat sampling region. In the original phase sweep, phases 3 and 4 give the smallest mean absolute error; the eventual nominal center is 3.5 samples.

![oversampled waveform](../figures/historical/02_oversampled_waveform.png)
![shaped waveform](../figures/historical/03_shaped_waveform.png)
![sampling phase four](../figures/historical/04_sampling_phase_four.png)
![longer channel](../figures/historical/05_longer_channel.png)
![sampling phase sweep](../figures/historical/06_sampling_phase_sweep.png)

## Sinusoidal jitter (SJ)

Model the timing perturbation as `phi[k] = phi0 + A*sin(2*pi*f_j*k)`, with frequency in cycles/symbol and peak amplitude in samples. At 8 samples/UI, 3 samples peak means 0.375 UI peak, or 0.75 UIpp. With amplitude 2 samples, one historical case had zero observed SER but MAE 0.12164; a sampling amplitude error does not automatically imply a symbol decision error. The amplitude sweep shows errors emerging near 3 samples in the tested setup.

![sinusoidal sampling jitter](../figures/historical/08_sinusoidal_sampling_jitter.png)
![samples with sj](../figures/historical/09_samples_with_sj.png)
![sj amplitude sweep](../figures/historical/11_sj_amplitude_sweep.png)

## Early–Late timing error and first-order loop

The simplified detector uses `e[k] = (x_late - x_early) * d[k]`, where d is the slicer decision. The first-order phase update is proportional to the detector output; sign follows the simulator's sampling-time convention. The correction can oppose a periodic timing disturbance without access to its true phase.

![early late ted](../figures/historical/13_early_late_ted.png)
![cdr phase tracking](../figures/historical/14_cdr_phase_tracking.png)

Historical representative result: open-loop 404 errors / 10,000 symbols (SER 0.0404), CDR 9 / 10,000 (SER 0.0009); input jitter RMS 2.1213 samples, residual RMS 1.5865 samples. The result belongs to the early model and not the final hardware-constrained loop.

## Frequency sweep and harmful tracking

![residual rms vs frequency](../figures/historical/16_residual_rms_vs_frequency.png)
![ser vs jitter frequency](../figures/historical/17_ser_vs_jitter_frequency.png)

| SJ cycles/symbol | Open SER | CDR SER | Residual RMS (samples) |
|---:|---:|---:|---:|
| 0.0010 | 0.04050 | 0 | 1.1113 |
| 0.0015 | 0.04010 | 0 | 1.3861 |
| 0.0020 | 0.04040 | 0.00090 | 1.5865 |
| 0.0025 | 0.03980 | 0.00650 | 1.7156 |
| 0.0030 | 0.04180 | 0.01780 | 1.8397 |
| 0.0040 | 0.03980 | 0.03190 | 1.9429 |
| 0.0050 | 0.04140 | 0.05520 | 2.0542 |
| 0.0060 | 0.03780 | 0.05170 | 2.0532 |

At 0.005 cycles/symbol the loop worsens SER relative to open loop. Delayed/out-of-phase correction can worsen residual timing. The historical rough bandwidth estimate interpolates residual RMS = 1.5 samples (3/2) between 0.0015 and 0.0020, yielding roughly 0.0018 cycles/symbol. This is not the final 83-MHz result, and RMS includes noncoherent components; the later experiment isolates the SJ component.

## Random jitter and amplitude noise

![sj and rj sweep](../figures/historical/21_sj_and_rj_sweep.png)
![rj only sweep](../figures/historical/25_rj_only_sweep.png)
![sj awgn sweep](../figures/historical/27_sj_awgn_sweep.png)

The SJ+RJ sweep shows benefits from tracking the correlated SJ component even while uncorrelated RJ remains. In the RJ-only sweep, closed/open SER are similar, with occasional degradation from the feedback loop. Example RJ-only RMS input 1.5 samples: open SER 0.02690, CDR SER 0.02900, residual RMS 1.5081 samples. AWGN distorts amplitudes (not the fixed thresholds themselves) and can also corrupt the timing detector. In the combined historical case, SER drops from 0.1089 to 0.0131, and timing RMS from 2.2554 to 1.3582 samples.

![combined ted error](../figures/historical/29_combined_ted_error.png)
![combined tracking](../figures/historical/30_combined_tracking.png)
![rj awgn robustness map](../figures/historical/31_rj_awgn_robustness_map.png)

The robustness map holds SJ at 3 samples peak, 0.001 cycles/symbol while varying RJ and AWGN; it is a sensitivity study rather than a standards mask. The early stress amplitudes are deliberately large. Subsequent work adopts smaller normalized disturbances for the final architecture.
