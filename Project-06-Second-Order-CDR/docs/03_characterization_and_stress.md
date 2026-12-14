# 03 — Residual transfer, jitter and channel stress

[Project home](../README.md) · [Verification definitions and provenance](04_verification_scope.md)

## Residual jitter transfer

For the generic runner, the simulation creates SJ using `A = SJ_UIpp * sps / 2`, `f_normalized = f_Hz / 56e9`. It removes the mean from wrapped timing error and projects the residual onto sine/cosine at the injected frequency. `H_res = hypot(a_sin,a_cos)/A`, then `20 log10(H_res)`. This is an error transfer function, not recovered-clock jitter transfer or a JTOL mask. At 4 MHz only a few cycles are observed, so projection bias and finite-window effects are possible. The -3 dB estimate is linear interpolation in dB versus frequency, not a fitted loop pole. The highest sampled point is not a global maximum over frequency.

![Reproduced transfer](../figures/reproduced/residual_transfer.png)

| Frequency (MHz) | Residual ratio | dB |
|---:|---:|---:|
| 4 | 0.01804 | -34.877 |
| 40 | 0.42748 | -7.382 |
| 60 | 0.60530 | -4.361 |
| 73.5 | 0.70367 | -3.053 |
| 120 | 0.94903 | -0.454 |
| 200 | 1.14216 | +1.155 |

Final source: 80k UI per point, 10k excluded, SJ=0.05 UIpp, RJ=0.01 UI RMS, AWGN sigma=0.05, +50 ppm. The interpolated -3 dB crossing is 74.44075 MHz. The earlier tuning sweep reported 73.482 MHz / +1.048 dB at 200 MHz, while the earlier high-Ki setting reported about 66 MHz / +1.353 dB. Do not silently substitute one for another.

## Channel stress (2D training then fine CDR)

| Channel | Span (UI) | Acquired offset (UI) | Phase (samples) | Training Q proxy | Observed steady SER | Frequency mean (ppm) |
|---|---:|---:|---:|---:|---:|---:|
| A: baseline | 0.875 | 0 | 2.25 | 16.854 | 0/95,000 | -49.25 |
| B: medium | 3.125 | +1 | 6.75 | 1.907 | 902/95,000 (0.9495%) | -49.25 |
| C: challenging | 3.125 | +1 | 6.75 | 1.780 | 2868/95,000 (3.0189%) | -49.25 |

![Reproduced channel stress](../figures/reproduced/channel_stress.png)

The mean frequency correction is almost unchanged while errors and cluster quality degrade. Frequency estimation and correct symbol decisions are distinct observables. See [channel data](../results/channel_stress.csv) and the [historical summary](../figures/historical/45_channel_summary.png).

## Sinusoidal jitter stress

The final live runner tests 0.30 UIpp at 4, 73.5 and 200 MHz with 90,000 evaluated symbols per point. The original report also contains a 3×3 matrix (0.05, 0.15, 0.30 UIpp); that matrix remains historical evidence, not a complete rerun.

| SJ MHz | H_res (dB) | Wrapped timing std (UI) | Observed errors |
|---:|---:|---:|---:|
| 4 | -36.446 | 0.01394 | 0 |
| 73.5 | -2.246 | 0.08380 | 0 |
| 200 | +1.542 | 0.12867 | 0 |

![Reproduced SJ stress](../figures/reproduced/sj_stress.png)

The increase above 0 dB at 200 MHz indicates residual SJ amplification at the tested operating point. This is compatible with limited tracking and phase lag; it is not a measurement of analog PLL jitter peaking or proof of a specific damping ratio. Amplitude matters: compare +1.155 dB at 0.05 UIpp with +1.542 dB at 0.30 UIpp (different record lengths). No observed errors at these three points does not establish a complete jitter-tolerance boundary.

## Random jitter

![Reproduced RJ stress](../figures/reproduced/rj_stress.png)

| Injected RJ (UI RMS) | Residual wrapped std (UI) | Frequency std (ppm) | Errors / symbols |
|---:|---:|---:|---:|
| 0.005 | 0.01174 | 10.11 | 0/90,000 |
| 0.010 | 0.01379 | 10.18 | 0/90,000 |
| 0.020 | 0.01993 | 10.49 | 0/90,000 |

The model injects symbol-rate independent Gaussian timing disturbances and linearly interpolates them. The loop tracks correlated low-frequency disturbances but cannot predict each independent random sample; the residual also contains quantization and detector effects.

## Static frequency offset

![Reproduced frequency tracking](../figures/reproduced/frequency_tracking.png)

| Input ppm | Mean correction (ppm) | Frequency std (ppm) | Wrapped timing std (UI) | Errors / symbols |
|---:|---:|---:|---:|---:|
| +50 | -49.6364 | 10.49 | 0.01380 | 0/130,000 |
| +250 | -249.6092 | 9.22 | 0.01261 | 0/130,000 |
| +500 | -499.4083 | 8.79 | 0.01255 | 0/130,000 |

Static timing variation did not grow with positive ppm in these fixed-seed simulations. That supports the frequency integrator's role in absorbing drift. It is not a guarantee for other channels, negative offsets or arbitrary phase starts.

## Frequency reversal and combined stress

The historical +500→-500 ppm result reported 62.55 ns frequency reacquisition, +13.74 ppm overshoot, +499.95 ppm steady correction, 8.81 ppm frequency-state std, zero post-step errors and a reported slip proxy of zero. The supplied showcase **prints those recorded values; it does not execute the original step simulation**. The new matched-model continuous-step experiment in [supplemental frequency step CSV](../results/supplemental_frequency_step.csv) uses an explicit different lock-confirmation rule.

![Historical reversal](../figures/historical/52_historical_frequency_reversal.png)

The severe combined case uses channel B, +500 ppm, RJ=0.02 UI RMS, SJ=73.5 MHz, AWGN sigma=0.05, with no EQ. The original report contains a 0.30 UIpp case (72.05% steady SER); the final showcase records a distinct 0.15 UIpp case (71.42%). The added script actually runs both amplitudes using the final channel function. Both select +2 UI, with poor training quality and a large error rate, even as mean correction remains close to -500 ppm. See [supplemental data](../results/supplemental_combined_stress.csv).

| SJ amplitude | Acquired phase (samples) | Training Q proxy | Errors / 110,000 | Mean correction (ppm) |
|---:|---:|---:|---:|---:|
| 0.15 UIpp | 5.5 | 0.28693 | 78,565 (71.4227%) | -499.95 |
| 0.30 UIpp | 6.0 | 0.28531 | 79,258 (72.0527%) | -500.10 |

The reproduced SER and frequency statistics agree with the respective recorded results. The final channel function does not return timing histories; the historical slip and timing RMS assertions remain historical only. A mean frequency near the target does not imply usable timing alignment or a functioning data link. Channel equalization, improved acquisition and a reliable alignment reference are needed to explore that failure boundary.
