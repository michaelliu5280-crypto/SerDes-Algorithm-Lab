# 02 — ADC operating point and composite robustness score

[Project overview](../README.md) · [Figure index](../figures/README.md)

## 1. Full-scale trade-off (notebook pp. 11–16)

A symmetric B-bit ADC clips to `[-FS,+FS]` and quantizes with step `2*FS/(2**B-1)`. Narrow FS reduces quantization step but increases irreversible clipping; wide FS preserves amplitude range at the expense of coarser code spacing. Clipping can compress outer PAM4 clusters. A short BER run alone is insufficient to choose a robust setting.

![ADC clipping rate versus full-scale](../figures/historical/20_full_scale_clipping.png)

*Historical notebook, p. 12: ADC clipping rate versus full-scale.*

![Mean level spread versus full-scale](../figures/historical/21_full_scale_level_std.png)

*Historical notebook, p. 13: Mean level spread versus full-scale.*

![PAM4 SER and BER versus full-scale](../figures/historical/22_full_scale_error_rate.png)

*Historical notebook, p. 13: PAM4 SER and BER versus full-scale.*

![ADC quantization error power versus full-scale](../figures/historical/23_full_scale_quant_error.png)

*Historical notebook, p. 14: ADC quantization error power versus full-scale.*

![ADC code step versus full-scale](../figures/historical/24_full_scale_step.png)

*Historical notebook, p. 14: ADC code step versus full-scale.*

![Early BER-only full-scale selection](../figures/historical/25_ber_only_selection.png)

*Historical notebook, p. 15: Early BER-only full-scale selection.*

## 2. Normalized margin selection (reproduced Level 6C)

For each transmitted level, calculate its output mean and standard deviation, then the signed distance to the closest applicable decision threshold. The robustness metric is `min_i(margin_i / std_i)`. This is an empirical vertical margin indicator, not a Gaussian BER prediction or horizontal eye measurement.

The archived `adc_full_scale.py` uses 50,000 PAM4 symbols (100,000 bits), seed 10, noise sigma 0.25, channel `[1,0.35,0.15]`, a fixed 6-bit 3-tap FIR `[0,1,-0.35714286]` and 5-bit ADC. Every FS point reuses the same symbols and analog noise. Quantization error power in this script is the squared difference between the quantized **clean channel output** and clean channel output, including clipping, not an isolated quantization-noise estimate on the noisy signal.

| FS | BER | SER | ADC clipping | Min. margin/std |
|---:|---:|---:|---:|---:|
| 3.5 | 0.00049 | 0.00098 | 16.159% | 2.37462 |
| 4.0 | 0.00053 | 0.00106 | 7.500% | 3.14921 |
| 4.5 | 0.00056 | 0.00112 | 2.010% | 3.22075 |
| 5.0 | 0.00057 | 0.00114 | 0.072% | 3.19217 |
| 5.5 | 0.00066 | 0.00132 | 0% observed | 3.16110 |
| 6.0 | 0.00072 | 0.00144 | 0% observed | 3.12045 |

FS 3.5 minimizes observed BER, but FS 4.5 maximizes the minimum normalized margin, increasing it by 35.6% and reducing observed clipping by 87.6% relative to FS 3.5. This is a design preference, not proof of lower true BER: the observed difference is only 7 bit errors in 100,000 bits, and this is one seed.

![BER-best versus margin-best selection](../figures/historical/26_margin_selection.png)

*Historical notebook, p. 16: BER-best versus margin-best selection.*
![Reproduced normalized margins](../figures/reproduced/pam4_normalized_margin_vs_adc_full_scale.png)
![Reproduced clipping](../figures/reproduced/clipping_rate_vs_adc_full_scale.png)
![Reproduced BER](../figures/reproduced/ber_vs_adc_full_scale.png)
![Reproduced clean ADC distortion power](../figures/reproduced/quantization_error_power_vs_adc_full_scale.png)
![Reproduced ADC step size](../figures/reproduced/adc_step_size_vs_adc_full_scale.png)

Full-precision numbers: [sweep CSV](../results/adc_full_scale.csv), [per-level statistics](../results/adc_level_statistics.csv), [run log](../results/adc_full_scale.log).

## 3. Historical composite score (pp. 17–21)

The design objective changes from LS alone to sharing the equalization workload with a downstream DFE. The notebook defines four penalties:

- DFE burden: residual weighted post-cursors (proxy for the compensation load, not measured DFE performance).
- Noise penalty: output/input noise power ratio.
- Margin penalty: reciprocal of the minimum normalized PAM4 margin.
- ADC penalty: clipping rate plus normalized quantization error power.

The score is a weighted sum of normalized component penalties. The exact normalization implementation and full historical sweep are not supplied, so no new score values are claimed. Three weight sets in the notebook select alpha 1.0 and FS 5.0 with the 6-bit FIR. The historical BER-only optimum in this separate sweep is FS 4.0, not the Level 6C result of 3.5; the two are different recorded experiments.

| Historical weights (DFE, margin, noise, ADC) | Selected alpha | Selected FS |
|---|---:|---:|
| Balanced (2.5, 2.0, 1.5, 1.5) | 1.0 | 5.0 |
| DFE priority (3.0, 2.0, 1.2, 1.2) | 1.0 | 5.0 |
| Margin priority (2.0, 3.0, 1.2, 1.2) | 1.0 | 5.0 |

The historical balanced selection reports BER 0.00048 and clipping about 0.070%; the BER-only selection reports BER 0.00034 and clipping about 7.53%. The composite-score selection is distinct from the margin-only FS 4.5 choice, which is used in later characterization. The available evidence does not establish a global optimum over all possible filters and ADC settings.

![Balanced composite score heatmap](../figures/historical/27_robust_score_heatmap.png)

*Historical notebook, p. 19: Balanced composite score heatmap.*

![Balanced score weight result](../figures/historical/28_balanced_weights.png)

*Historical notebook, p. 20: Balanced score weight result.*

![DFE-priority score weight result](../figures/historical/29_dfe_priority_weights.png)

*Historical notebook, p. 20: DFE-priority score weight result.*

![Margin-priority and BER-only results](../figures/historical/30_margin_priority_weights.png)

*Historical notebook, p. 21: Margin-priority and BER-only results.*

Continue: [Channel stress and architecture decisions](03_characterization_and_stress.md).
