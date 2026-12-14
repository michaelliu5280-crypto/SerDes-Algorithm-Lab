# 01 — Channel modeling and feed-forward equalization

[Project overview](../README.md) · [Figure index](../figures/README.md)

## Phase 0 — Establish a reference

56 GBd PAM4, 8 samples/UI, levels ±1 and ±3, 100,000 symbols, AWGN sigma 0.02, no clock offset, RJ or SJ. Ideal sampling at 3.5 samples interpolates between two independent noise samples, explaining the measured cluster sigma of about 0.0141 rather than 0.02. Zero observed errors in 100k is not a proof of zero true SER. Evidence: [clean baseline](../figures/historical/001_clean_baseline.png).

## Phase 1 — Physics-informed channel

Use a synthetic loss law with frequency in GHz:

$$IL(f)=1.1\sqrt{|f_{GHz}|}+0.22|f_{GHz}|,\qquad |H(f)|=10^{-IL(f)/20}.$$

At Nyquist (28 GHz), insertion loss is 11.981 dB and amplitude ratio 0.25175. A minimum-phase approximation is derived from the Hilbert transform of log magnitude, then a 1 ns propagation delay is added. The final code takes the real IFFT, crops around the impulse peak (4 UI before and 28 UI after) and normalizes DC gain. The 1-UI rectangular pulse convolution produces a pulse response. This is synthetic, not a measured S-parameter, and the cropped finite impulse response only approximates the frequency law.

![channel insertion loss](../figures/historical/004_channel_insertion_loss.png)

![pulse and cursors](../figures/historical/007_pulse_and_cursors.png)

Historical normalized cursors: c[-1]=0.034138, c[0]=1, c[+1]=0.371444, c[+2]=0.155046, c[+3]=0.085682, c[+4]=0.055119, c[+5]=0.038870. Significant cursor range −1 to +11 UI (threshold 0.01 of main); precursor and postcursor energy 0.001165 and 0.176224. Long tail exceeds the finite tap budget; postcursor terms dominate. Evidence: [insertion loss values](../figures/historical/005_insertion_loss_values.png) · [channel cursor energy](../figures/historical/008_channel_cursor_energy.png).

## Phase 1C–2 — No EQ versus oracle FFE

Even with ideal timing the historical no-EQ case had 22,422/98,000 errors, worst normalized eye quality 1.084, cluster sigma ~0.467. The first fixed 3-tap FFE used a channel-informed reference [0.03329, 0.97509, -0.36735]. Cursor analysis reported 0.17710 → 0.002586 normalized ISI energy (68.48× reduction) at 0.362 dB noise penalty. In the paired waveform experiment:

| Stage | Errors / symbols | SER | Worst eye quality | Mean cluster sigma |
|---|---:|---:|---:|---:|
| No EQ | 22422/97998 | 0.2288006 | 1.0842 | 0.4665 |
| Fixed 3-tap FFE | 43/97998 | 0.0004388 | 2.3030 | 0.2065 |

![no eq comparison clusters](../figures/historical/016_no_eq_comparison_clusters.png)

![fixed ffe clusters](../figures/historical/017_fixed_ffe_clusters.png)

The observed SER improvement is ~521×; this is a historical finite-record result, not a guaranteed margin. Noise gain and cursor-energy results use their original normalization; do not directly equate them to the later main-fixed shape-noise budget. Evidence: [no eq clusters](../figures/historical/009_no_eq_clusters.png) · [no eq samples](../figures/historical/010_no_eq_samples.png) · [no eq results](../figures/historical/011_no_eq_results.png) · [baseline no eq comparison](../figures/historical/012_baseline_no_eq_comparison.png) · [fixed ffe taps](../figures/historical/013_fixed_ffe_taps.png) · [fixed ffe isi noise](../figures/historical/014_fixed_ffe_isi_noise.png) · [fixed ffe cursors](../figures/historical/015_fixed_ffe_cursors.png) · [no eq fixed comparison](../figures/historical/018_no_eq_fixed_comparison.png) · [fixed ffe results](../figures/historical/019_fixed_ffe_results.png) · [fixed ffe improvement](../figures/historical/020_fixed_ffe_improvement.png) · [phase2 summary](../figures/historical/021_phase2_summary.png).

## Phase 3 — Tap placement and supervised LMS

LMS adjusts coefficients but not tap locations. Historical candidate placements were [-1,0,+1], [0,+1,+2], [+1,+2,+3]; the main plus two postcursor placement was selected after observing the dominant positive-delay cursors. The comparison screenshot includes a pathological high-gain/poor-quality placement; it is not a useful operating point. Evidence: [tap placement comparison](../figures/historical/025_tap_placement_comparison.png).

With vector x[n] = [x[n], x[n-1], x[n-2]], y[n]=wᵀx[n], e[n]=d[n]-y[n], update w[n+1]=w[n]+μe[n]x[n]. A precursor topology would require a corresponding decision delay; it is not the final architecture. Supervised training targets nominal transmitted levels, so raw coefficient magnitude can differ from a cursor-normalized oracle solution. Historical 20k-symbol LMS gave [2.006879,-0.635506,-0.060662], or approximately [1,-0.317,-0.030] when main-normalized; oracle reference [1.012823,-0.375608,-0.017516]. Early/late training MSE ~0.1985/0.1148; 0/97,890 observed validation errors.

![lms tap convergence](../figures/historical/026_lms_tap_convergence.png)

### Step-size trade-off

| μ | Early MSE | Late MSE | Worst eye quality | Observed errors |
|---:|---:|---:|---:|---:|
| 0.002 | 0.298314 | 0.114398 | 2.9047 | 0 |
| 0.0044 | 0.198656 | 0.114771 | 2.8791 | 0 |
| 0.01 | 0.153230 | 0.115623 | 2.8427 | 0 |

Larger μ accelerates initial convergence but increases coefficient variation/misadjustment. The historical development chose 0.002 for training and 0.0005 for decision-directed tracking. The final main-fixed 2-tap architecture uses different rates (see next chapter); do not confuse these experiments.

![lms step size](../figures/historical/032_lms_step_size.png)

### Training to decision-directed tracking

Replace d[n] with slicer decision d̂[n] after supervised acquisition. This enables background adaptation, but the reference may be wrong. In the early static-channel run, 0/40,000 DD errors and 0/77,890 subsequent errors were observed; no channel-drift experiment is established by these figures. The smaller DD step size was chosen to reduce coefficient fluctuation. Evidence: [lms settings and taps](../figures/historical/027_lms_settings_and_taps.png) · [lms validation](../figures/historical/028_lms_validation.png) · [lms step size results](../figures/historical/033_lms_step_size_results.png) · [training dd results](../figures/historical/037_training_dd_results.png).

![training to dd error power](../figures/historical/036_training_to_dd_error_power.png)

All Phase 0–3 experiments above are historical evidence from the source report. The supplied Python file implements the later final receiver, not all intermediate variants.
