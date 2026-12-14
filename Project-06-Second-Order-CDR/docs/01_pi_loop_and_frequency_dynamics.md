# 01 — PI loop design and frequency-state dynamics

[Project home](../README.md) · [Next: acquisition and channel diagnostics](02_acquisition_and_channel_diagnostics.md)

## Design objective

Project 05 used a first-order phase loop. This project adds an integral frequency state so a persistent frequency mismatch can be absorbed by the recovered clock rate, instead of relying on a persistent phase correction. This is a behavioral receiver study, not an RTL or silicon implementation.

The receiver processes oversampled PAM4 symbols through a synthetic channel, an interpolated sampler and a decision-directed early–late timing error detector (TED). For each symbol, the detector is `e = (x_late - x_early) * decision`. The controller accumulates `E = sum(e)` over 32 UI. At the scheduled application index it adds `Kp*E` to the sampling time and `Ki*E` to the frequency state; the clock then advances by `8 + freq_state` samples per UI. A positive imposed clock drift requires a negative recovered correction. The actual source uses a sum, not an average, so the gains cannot be compared independently of block size.

| Parameter | Final value |
|---|---:|
| Symbol rate | 56 GBd |
| Raw bit rate | 112 Gbps |
| Waveform samples/UI | 8 |
| Early/late spacing | ±1 sample (±0.125 UI) |
| Kp | 0.02 |
| Ki | 2.5e-5 |
| Block processing | 32 UI |
| Feedback latency | 8 UI after next-symbol scheduling |
| Sampling phase grid | 0.25 sample (1/32 UI) |
| Generic runner thresholds | -1.8, 0.1, 2.2 |
| Initial phase | 0.8 sample |

The phase grid quantizes the actual sampling position, not the internal frequency state. `apply_index = i + feedback_latency + 1` applies a block correction at the next-symbol index plus eight UI. This models scheduled updates, not hardware timing closure.

## Historical gain exploration (report pp. 2–8)

The first 100k-UI run with `Ki=2e-4` had a terminal estimate of approximately 22.58 ppm magnitude for 50 ppm input. A 300k-UI run ended around 77.79 ppm magnitude. Neither endpoint alone establishes steady frequency accuracy. The historical steady-state statistics reveal the distinction:

| Ki | Mean correction (ppm) | Frequency-state std (ppm) | Historical phase lock (ns) | Historical frequency lock (ns) |
|---:|---:|---:|---:|---:|
| 2e-4 | -51.43 | 55.50 | 0.714 | Not detected |
| 5e-5 | -51.59 | 15.70 | 0.714 | 157.125 |

The reported phase-lock metric can be reached even if a tight frequency lock criterion fails. A high integral gain integrates detector fluctuations as well as the desired frequency error. The observed startup overshoot and increased frequency noise motivate damping investigation; these runs do not independently identify a linearized damping ratio.

![Historical frequency acquisition](../figures/historical/09_frequency_acquisition_comparison.png)

![Historical raw state](../figures/historical/11_raw_frequency_comparison.png)

![Historical steady-state noise](../figures/historical/12_steady_frequency_noise.png)

Original evidence: [gain trade-off table](../figures/historical/13_ki_tradeoff.png), [initial baseline](../figures/historical/02_initial_pi_baseline.png). The lock timing definition is not available in the uploaded final source for this earlier test.

## Historical frequency reversal (pp. 8–11)

An earlier +100 to -100 ppm step at Ki=5e-5 reported frequency reacquisition in 5,839 UI (104.27 ns), 33.13 ppm overshoot, no post-step symbol errors, and before/after correction means of approximately -99.37/+98.42 ppm. First-order control also sustained that test, motivating a more demanding +500 to -500 ppm reversal.

| Historical +500 to -500 ppm comparison | First order | Second order (earlier gain) |
|---|---:|---:|
| Phase lock time (ns) | 0.714 | 0.714 |
| Pre-step timing RMS (UI) | 0.05227 | 0.01262 |
| Post-step timing RMS (UI) | 0.05185 | 0.01260 |
| Peak post-step phase error (UI) | 0.11497 | 0.12050 |
| Frequency reacquisition (ns) | N/A | 96.268 |
| Post-step errors | 0 | 0 |
| Reported post-step UI slip | 0 | 0 |

![Historical RMS comparison](../figures/historical/17_order_comparison_rms.png)

![Historical phase response](../figures/historical/18_order_comparison_timing_response.png)

First-order timing control can compensate finite frequency offset by recurring proportional updates. The integrator's advantage here is a smaller persistent phase bias, not an unconditional guarantee of lower SER or faster step response.

## Final integral gain selection (pp. 25–27)

Earlier measurements at 200 MHz gave the following residual transfer and frequency-state noise (not recovered-clock JTF):

| Ki | Residual transfer (dB) | Frequency-state std (ppm) |
|---:|---:|---:|
| 2.5e-5 | +1.048 | 12.95 |
| 5e-5 | +1.353 | 26.87 |
| 1e-4 | +1.890 | 56.58 |

The historical tuning selected `Ki=2.5e-5`. Earlier residual -3 dB estimates were about 66 MHz at 5e-5 and 73.48 MHz at 2.5e-5. The final showcase uses a different sampled frequency grid and returns 74.44 MHz and +1.155 dB at 200 MHz. These values are kept separate, not averaged into one result. See [tuning evidence](../figures/historical/38_ki_peaking_comparison.png) and [final tuning table](../figures/historical/39_tuned_bandwidth_table.png).

## Supplemental matched-model experiments

The historical step and gain-sweep implementations were not provided. The added scripts use the supplied final generic runner without changing its loop logic, selecting gains and constructing a continuous frequency reversal in the environment. See [verification scope](04_verification_scope.md) for definitions and [frequency step results](../results/supplemental_frequency_step.csv).

![Supplemental integral gain noise](../figures/reproduced/supplemental_gain_noise.png)

![Supplemental frequency reversal](../figures/reproduced/supplemental_frequency_step.png)

![Matched model RMS](../figures/reproduced/supplemental_matched_order_rms.png)

The first-order control is defined by Ki=0 in the same runner, with the same Kp, channel, seeds and scheduling; it is not a claim of byte-for-byte reproduction of Project 05. The added confirmation criterion is causal and distinct from the historical lock metric.

The supplemental gain test uses 300k UI, evaluates the last 50k UI on the baseline disturbance, and uses a separate 80k UI / 0.05 UIpp SJ run for the 200 MHz point. The measured frequency-state std across Ki=2e-4, 1e-4, 5e-5, 2.5e-5 is 54.00, 27.66, 16.09 and 10.46 ppm; sampled 200 MHz residual transfer is +3.192, +1.972, +1.425 and +1.155 dB. This confirms the direction of the historical tuning trade-off, not exact equality to all earlier results. [Full gain data](../results/supplemental_gain_sweep.csv).

For the matched-model reversal, the Ki=0 loop has mean wrapped phase bias of +0.04991/-0.05000 UI before/after the step; the PI loop has +0.000079/-0.000088 UI. Post-step std is 0.01469 versus 0.01249 UI. Including phase bias, the corresponding total steady RMS is approximately 0.0521 versus 0.0125 UI. Both have 0/280,000 errors in the full evaluation interval after the first 20k UI and no post-step nearest-UI transitions. The PI loop's first frequency confirmation index is 9,520; after reversal it is 154,873 (87.02 ns from the step). This is not the original lock-time metric. Its peak absolute wrapped phase error over the first 20k UI after the step is 0.13937 UI, compared with 0.10293 UI for Ki=0; the integral path is not universally better on every transient metric.
