# 03 — Robustness characterization and architecture decisions

[Project overview](../README.md) · [Figure index](../figures/README.md)

## 1. Fixed-setting historical stress (p. 22)

With the nominal 6-bit RX FIR and FS 4.5, the notebook varies noise, threshold offset and channel response. As noise increases, BER/SER rise and normalized margin drops. A common threshold offset of ±0.2 increases error rate despite FIR equalization; this motivates Project 04 threshold calibration. Fixed coefficients under channel variation leave residual ISI. These earlier stress scripts were not supplied.

![Fixed-setting noise, threshold and channel stress](../figures/historical/31_noise_threshold_channel_stress.png)

*Historical notebook, p. 22: Fixed-setting noise, threshold and channel stress.*

## 2. Alpha, precision and range (pp. 23–25)

The historical four-channel characterization uses nominal-design coefficients and evaluates fixed settings across weak, nominal, strong and very strong channels. Alpha 1.0 has the best reported mean/worst BER and worst margin among the sampled alpha values. Alpha 1.25 improves some severe cases but hurts the weaker case. This is a configuration-specific decision.

| Alpha | Average BER | Worst BER | Worst margin/std | Worst DFE burden |
|---:|---:|---:|---:|---:|
| 0 | 0.124768 | 0.165550 | 0.88187 | 1.10000 |
| 0.25 | 0.072580 | 0.113840 | 1.09591 | 0.87619 |
| 0.50 | 0.036895 | 0.074810 | 1.33226 | 0.70833 |
| 0.75 | 0.008408 | 0.022490 | 1.80882 | 0.48452 |
| 1.00 | 0.001533 | 0.003880 | 2.49340 | 0.26071 |
| 1.25 | 0.002257 | 0.004650 | 2.34507 | 0.29143 |

![Alpha sweep across four channel conditions](../figures/historical/32_alpha_characterization.png)

*Historical notebook, p. 23: Alpha sweep across four channel conditions.*

The coefficient precision sweep identifies 4-bit as sufficient among the tested choices. In fact the particular 4-bit grid produces `[0,1,-0.4]`, which performs well over these channels; it is not generally more accurate than floating-point LS. The historical 4-bit case has average BER 0.0013225, worst BER 0.00227, worst normalized margin 2.64847. Do not confuse coefficient precision with the 5-bit ADC resolution.

| Coefficient bits | Average BER | Worst BER | Worst margin/std |
|---|---:|---:|---:|
| 3 | 0.008018 | 0.019960 | 1.84701 |
| 4 | 0.001322 | 0.002270 | 2.64847 |
| 5 | 0.001453 | 0.003460 | 2.49932 |
| 6 | 0.001373 | 0.003360 | 2.51517 |
| 8 | 0.001390 | 0.003440 | 2.52346 |
| Float | 0.001545 | 0.004160 | 2.48433 |

![Coefficient precision sweep summary](../figures/historical/33_precision_characterization.png)

*Historical notebook, p. 24: Coefficient precision sweep summary.*

At 4-bit, the range sweep finds `[-0.5,1.0]` preferable to `[-0.25,1.0]` and `[-1.0,1.0]` in the recorded setup. The narrower range lacks negative compensation headroom, while the wider range changes grid spacing and coefficients. The final channel stress script therefore uses 3 taps, alpha 1, 4-bit coefficients, range `[-0.5,1]`, 5-bit ADC and FS 4.5. Any hardware savings are qualitative; no RTL, synthesis, area or power results are available.

![Coefficient range sweep summary](../figures/historical/34_range_characterization.png)

*Historical notebook, p. 25: Coefficient range sweep summary.*

## 3. Reproduced final five-channel characterization (Level 12)

The supplied `channel_stress.py` uses seed 61, 50,000 PAM4 symbols, sigma 0.25 and the same symbol sequence for every case. Noise is generated separately for each channel. Unlike the earlier fixed-setting stress, LS coefficients are **redesigned per channel**, then scaled and quantized under the same constraints. This is an oracle/known-channel design experiment, not a demonstrated online adaptation loop.

| Channel | BER | Min margin/std | ADC clip | DFE burden | White noise gain |
|---|---:|---:|---:|---:|---:|
| Mild | 0.00036 | 3.21372 | 0.142% | 0.1400 | 1.09 |
| Nominal | 0.00079 | 2.99662 | 1.908% | 0.1400 | 1.16 |
| Strong | 0.00314 | 2.26017 | 6.826% | 0.0625 | 1.25 |
| Severe | 0.03705 | 1.49691 | 10.994% | 0.4125 | 1.25 |
| Very severe | 0.14541 | 0.57752 | 16.095% | 0.6150 | 1.06 |

DFE burden = sum of weighted absolute post-cursors, weights `[2,1,0.5,0.25,0.125,...]` truncated to available post-cursors. No DFE is simulated. White noise gain is `sum(w**2)` rather than measured total post-ADC distortion. The strong channel has lower burden than nominal but worse clipping and BER, demonstrating that a single metric cannot characterize performance. Severe and very severe channels hit the negative tap bound of -0.5; the very severe main tap also falls to 0.9. The noise gain decreases in the worst channel while margin collapses: increasing linear noise gain alone does not explain the degradation. Clipping, residual ISI and main cursor reduction are consistent with the observations, but their independent causal contributions were not isolated by this sweep.

![ADC clipping versus channel severity](../figures/historical/35_channel_clipping.png)

*Historical notebook, p. 25: ADC clipping versus channel severity.*

![Residual post-cursor burden versus severity](../figures/historical/36_channel_dfe_burden.png)

*Historical notebook, p. 26: Residual post-cursor burden versus severity.*

![Minimum margin versus severity](../figures/historical/37_channel_margin.png)

*Historical notebook, p. 26: Minimum margin versus severity.*

![BER/SER versus severity](../figures/historical/38_channel_error_rate.png)

*Historical notebook, p. 27: BER/SER versus severity.*
![Reproduced clipping by channel](../figures/reproduced/noise_enhancement_test_adc_clipping_rate.png)
![Reproduced DFE burden](../figures/reproduced/noise_enhancement_test_dfe_burden.png)
![Reproduced margin](../figures/reproduced/noise_enhancement_test_minimum_normalized_margin.png)
![Reproduced BER/SER](../figures/reproduced/noise_enhancement_test_error_rate.png)
![Reproduced white-noise gain](../figures/reproduced/noise_enhancement_test_rx_fir_noise_enhancement.png)

Full data: [channel CSV](../results/channel_stress.csv) and [run log](../results/channel_stress.log).

## 4. Engineering conclusion and limitations

Select sufficient coefficient precision and compensation strength rather than maximizing filter complexity. Balance ADC input range and cluster margin; preserve manageable residual ISI for subsequent DFE and calibrate thresholds. Under severe channel conditions the chosen FIR/ADC model is inadequate: review channel loss, front-end range and equalizer resources rather than interpreting the low white-noise gain as a pass. These are symbol-spaced synthetic channels with known timing and ideal Gray mapping, no physical S-parameters, CDR, actual DFE, analog bandwidth, ENOB model, FEC, or silicon measurements. Both archived sweeps are single-seed finite-sample results, and the historical composite optimization was not rerun. No standards compliance is claimed.
