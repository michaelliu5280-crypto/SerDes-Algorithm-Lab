# 04 — Integrated AFE, margin sensitivity and combined stress

[Project overview](../README.md) · [Verification scope](05_verification_scope.md)

## 1. Final model and bring-up

The final reference executes seven cases with a shared PAM4 sequence (seed 1), front-end Gaussian noise (seed 2) and ADC noise (seed 3). Each case regenerates the waveform and retrains its receiver. N = 240,000 symbols, 8 samples/UI, 3,000-symbol guard at each end. The channel law is described in [01](01_tx_afe_and_preemphasis.md); its approximately minimum-phase impulse is cropped around the peak from -4 UI through +28 UI (exclusive end) and normalized to unity sum. This is a synthetic channel, not a measured S-parameter model.

| Final nominal parameter | Value |
|---|---|
| Raw bit rate / symbol rate | 112 Gbps / 56 GBd |
| TX levels | [-3, -0.85, +0.85, +3] |
| TX FIR / BW | [0.82, -0.18] / 35 GHz |
| RX bandwidth | 32 GHz |
| Front-end noise | sigma 0.02 before CTLE |
| CTLE | 4 dB asymptotic boost, pole 28 GHz |
| RX offset / calibration | +0.35 waveform units / finite-window mean subtraction |
| AGC | pre-CTLE RMS target over samples 10,000–59,999 |
| ADC | 6-bit uniform mid-rise, ENOB proxy 5, 0.85 x case waveform peak |
| Timing disturbance | +50 ppm, initial phase error 0.8 samples; no injected SJ/RJ |
| TED | decision-directed early-minus-late, ±1 sample |
| CDR | Kp=0.02, Ki=2.5e-5, block sum 32 UI, 8 UI feedback latency |
| Phase step | 0.25 grid sample = 1/32 UI |
| FFE | Pre/main/post, main fixed 1, side norm constrained |
| DFE | 3 feedback taps |

The CDR calculates the complete sampling history before downstream EQ. At each block, TED error is summed; delayed proportional and integral corrections are subtracted from the phase/frequency state. The frequency state is advanced each UI and phase correction is quantized. The reference position uses the model-derived main cursor index plus one sample, and normalization uses the case-specific main cursor amplitude; thus the CDR is assisted by known channel timing information.

Bring-up sequence after offline lock-window detection: 2,000 UI settle → 20k supervised FFE training → gain calibration using known outer levels → 20k supervised DFE training (first 5k fast, remaining 15k slow) → 50k joint decision-directed tracking → 100 UI guard → 20k threshold calibration with frozen taps and known past symbols → 100 UI guard → final recursive decision validation. Final validation ends 101 samples of the symbol history before its end. The per-case lock index changes the number of validation symbols. FFE training and DD step sizes are 5e-4 and 5e-5; DFE training fast/slow are 1e-3/2e-4, DD 5e-5.

## 2. Threshold-aware metric

Earlier phases typically use adjacent-cluster separation divided by the sum of adjacent standard deviations. Such a metric cannot fully detect a shifted threshold. The final model uses the nearest relevant decision boundary for each transmitted logical level:

$$d_0=T_0-\mu_0,\quad d_1=\min(\mu_1-T_0,T_1-\mu_1),$$
$$d_2=\min(\mu_2-T_1,T_2-\mu_2),\quad d_3=\mu_3-T_2.$$
$$M=\min_i\frac{d_i}{\max(\sigma_i,10^{-12})}.$$

The final score is dimensionless; it is neither physical eye height nor a standardized Q-factor or BER extrapolation. It uses known TX labels on validation data. A negative margin would indicate a mean beyond its proper boundary. It is not sufficient by itself to describe asymmetric tails or correlated DFE errors.

## 3. Reproduced nominal

The original code and wrapper reproduce the historical final table, including 0 / 117,148 observed errors. Nominal calibration: estimated RX offset 0.375858 vs +0.35 injected; AGC gain 0.929868; ADC half-range 1.482947 and step 0.046342; configured ADC internal noise sigma 0.023171. Clipping rate 1.48699% over the oversampled ADC input. Final FFE `[-0.09215133,1,-0.25105266]`, shape penalty 0.300000 dB; DFE `[-0.02753049,0.00775398,0.03595608]`, absolute sum 0.071241. Final thresholds `[-1.97135605,-0.04452293,1.88242403]`. Offline lock-window start 81.268 ns, final-20k timing standard deviation 0.013138 UI, mean compensation -50.063 ppm. Minimum normalized margin 6.169544. Nominal result is a finite-run observation, not sign-off.

![Final margin results](../figures/reproduced/margin_summary.png)

## 4. Seven reference cases

| Case | Worst normalized margin | Clip fraction | Centered timing std (UI) | Validation errors / symbols | Observed SER |
|---|---:|---:|---:|---:|---:|
| Nominal | 6.1695 | 0.014870 | 0.013138 | 0 / 117148 | 0 |
| RLM inner 0.75 | 5.4572 | 0.014749 | 0.013250 | 0 / 117532 | 0 |
| RX BW 26 GHz | 5.5125 | 0.013115 | 0.014329 | 0 / 116540 | 0 |
| ENOB 4 | 4.6749 | 0.017064 | 0.015421 | 0 / 117820 | 0 |
| ADC FS 0.75 x peak | 5.8059 | 0.079549 | 0.013653 | 0 / 118268 | 0 |
| Middle threshold +0.70 | 1.1010 | 0.014870 | 0.013138 | 3980 / 117148 | 0.03397412 |
| Combined | 3.0807 | 0.040222 | 0.014490 | 35 / 117052 | 0.0002990124 |

![Margin loss](../figures/reproduced/margin_loss.png)
![EQ workload](../figures/reproduced/eq_workload.png)
![Error counts](../figures/reproduced/observed_errors.png)

Ranking by absolute loss from nominal: residual threshold (+0.70) 5.0685; ENOB 4 1.4947; RLM inner 0.75 0.7124; RX BW 26 GHz 0.6571; ADC FS 0.75 0.3637. These are chosen perturbations of different magnitude, not normalized derivatives or an intrinsic technology ranking. Lower ADC resolution, narrower bandwidth and level compression are not interchangeable. The threshold stress keeps CDR and EQ metrics identical to nominal because the shift is introduced only at final validation.

![Timing variation](../figures/reproduced/timing_variation.png)
![FFE budget](../figures/reproduced/ffe_budget.png)
![Per-level margins](../figures/reproduced/per_level_margin.png)
![Per-level SER](../figures/reproduced/per_level_ser.png)

## 5. Moderate combined stress and additional matched diagnostic

The final combined reference sets inner level 0.80, RX BW 29 GHz, ENOB 4.5, range multiplier 0.80 and middle residual +0.30. Other parameters are unchanged. Minimum margin falls ~50.1% to 3.080651; 35 errors in 117,052 symbols all come from the +1 transmitted class. The FFE remains near its coefficient budget. The source reports a stable mean frequency estimate and modest timing variation; it does not contain a complete slip detector, so do not infer zero cycle slips from the mean alone.

**Supplemental experiment (new, not historical):** repeat this exact combined configuration, changing only `threshold_residual` to zero. The original `run_link` is called without modifying the source, using the same pre-generated data/noise. Upstream metrics and validation count are identical. The zero-residual case uses the existing training-based midpoint calibration; it is not an ideal receiver or a new adaptive calibration algorithm.

| Metric | Combined +0.30 | Combined residual 0 |
|---|---:|---:|
| Worst normalized margin | 3.080651 | 4.877231 |
| Observed errors | 35 / 117052 | 0 / 117052 |
| Observed SER | 2.990124e-4 | 0 |
| Middle threshold | 0.254144 | -0.045856 |
| FFE penalty | 0.299957 dB | 0.299957 dB |
| Timing std | 0.014490 UI | 0.014490 UI |

![Matched threshold ablation](../figures/reproduced/supplemental_threshold_margin.png)

Removing the residual increases the stressed margin by ~58.3% (recovers about 58.2% of the lost nominal margin), and removes all observed errors in this specific run. The remaining margin is still ~21% below nominal. Threshold correction addresses decision-boundary mismatch, not the underlying bandwidth, RLM, ENOB or clipping degradation. The result is conditional on the fixed simulation seed and training policy.

Raw exports: [reference summary](../results/scenario_summary.csv), [full per-case details](../results/scenario_details.json), [per-level metrics](../results/per_level_metrics.csv), [supplemental summary](../results/supplemental_threshold.csv), [supplemental details](../results/supplemental_threshold_details.json).

Historical final evidence: [nominal AFE](../figures/historical/080_nominal_afe.png), [nominal EQ](../figures/historical/081_nominal_eq.png), [sensitivity](../figures/historical/083_sensitivity_table.png), [ranking](../figures/historical/084_sensitivity_ranking.png), [combined](../figures/historical/086_combined_details.png), [combined table](../figures/historical/087_combined_comparison.png), [final table](../figures/historical/091_final_case_table.png).
