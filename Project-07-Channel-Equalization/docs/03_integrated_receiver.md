# 03 — CDR and equalizer integration

[Project overview](../README.md)

## Phase 6 — Why a zero-phase lock test failed

The inherited second-order CDR tracks frequency and phase, but an asymmetric channel can shift the TED equilibrium away from a chosen reference. An early integrated case reported NaN lock time despite −50.013 ppm mean correction and zero errors over 72,000 validation symbols. Timing bias was about −0.13762 UI, outside the former ±0.05 UI absolute lock window. This is evidence that the lock metric required reconsideration, not proof that any biased phase is safe. A later historical diagnostic separated bias (~−0.138 UI) from centered fluctuation (~0.012 UI). FFE/DFE were then retrained on recovered samples and joint DD tracking tested. Evidence: [integrated frequency tracking](../figures/historical/056_integrated_frequency_tracking.png) · [initial cdr integration](../figures/historical/057_initial_cdr_integration.png) · [corrected lock reference](../figures/historical/058_corrected_lock_reference.png) · [retraining on cdr samples](../figures/historical/060_retraining_on_cdr_samples.png) · [joint cdr eq tracking](../figures/historical/061_joint_cdr_eq_tracking.png).

## Final timing model (source sections 18–22)

8 samples/UI at 56 GBd. Linear interpolation; early/late spacing ±1 sample. Raw channel-normalized slicer generates TED error e=d̂(x_E−x_L). Sum E over M=32 UI; queue it for D=8 UI before applying:

$$f\leftarrow f-K_i E,\qquad \phi\leftarrow\phi-K_p E,\qquad \phi\leftarrow\phi+f\ \text{each UI}.$$

Kp=0.02, Ki=2.5e−5. The applied phase is quantized to 0.25 samples=1/32 UI; the internal integrator is floating point. Positive injected ppm requires negative mean correction. The sampler position includes k×sps, channel pulse peak index and a fixed 1-sample reference; normalization uses the known channel main cursor value. Unlike Project 06's earlier joint acquisition study, the final Project 07 does not independently search UI alignment or learn the channel cursor; this is a simulation-aided timing reference. The TED is upstream of equalization. CDR history is computed first, and the EQ stages operate on the recovered samples; there is no reverse EQ→TED path or fully coupled real-time co-simulation.

### Offline lock diagnostic

A 30k-sample tail estimates final timing and frequency references. Timing within ±0.05 UI and frequency within ±10 ppm (baseline) or ±15 ppm (combined), continuously for 256 UI, triggers a retrospectively reported **start** index. Centered moving-average smoothing is ~one SJ period (at least 256 UI) if SJ is present, 256 UI for RJ alone, or no smoothing for baseline. This uses future information, not a deployable lock detector. A longer low-frequency SJ period increases the observation window and can inflate diagnostic acquisition time. Baseline and combined lock times cannot be interpreted as matched physical acquisition speeds.

## Sequential training and validation

| Stage | Policy |
|---|---|
| CDR | Precompute 314,000 recovered symbol samples from 320k TX, 3k guards on each side |
| EQ settle | 2,000 UI after offline lock start |
| FFE | 20k supervised symbols; μ=5e−4; w₁ clipped to ±0.2674309 |
| Gain | G=(mean outer high−mean outer low)/6 from labeled FFE training only |
| DFE | 20k supervised symbols with true previous symbols; μ=1e−3 for first 5k, then 2e−4 |
| Joint DD | 50k symbols; both μ=5e−5; own decisions drive updates and DFE feedback; initial history seeded by known training symbols |
| Frozen validation | Skip 100 symbols after DD, keep coefficients and gain fixed, end 100 symbols before recovered stream end |

The frozen validator seeds its feedback from the last DD decisions even though it skips 100 UI; these are not the immediately preceding three symbols. The original behavior is retained, not corrected silently. A continuous implementation should advance decisions through the gap. Source validation checks actual slicer decisions against TX labels; these labels do not drive the frozen updates. No ADC, CTLE or separate TX FFE is modeled here.

## Original scenarios, rerun with supplied source

| Metric | Baseline | Combined |
|---|---:|---:|
| Input ppm | +50 | +500 |
| AWGN sigma | 0.02 | 0.05 |
| RJ UI RMS | 0 | 0.020 |
| SJ | none | 73.5 MHz / 0.15 UIpp |
| Offline lock start (ns) | 65.839 | 30.571 |
| Frequency mean (ppm) | −49.994 | −500.007 |
| Frequency std (ppm) | 8.692 | 59.997 |
| Timing bias (UI) | −0.138228 | −0.139311 |
| Centered timing std (UI) | 0.012179 | 0.049775 |
| Total timing RMS vs original reference (UI) | 0.138763 | 0.147937 |
| FFE final w₁ | −0.267363 | −0.267121 |
| Shape penalty (dB) | 0.299853 | 0.299329 |
| FFE clip-hit fraction (DD) | 0.08200 | 0.08364 |
| DFE L1 | 0.215013 | 0.220349 |
| DD errors | 0/50,000 | 0/50,000 |
| Frozen errors | 0/218,113 | 0/220,088 |
| Worst normalized eye quality | 6.831878 | 5.287615 |

Final baseline matches the source report's final console screenshots [final cdr summary](../figures/historical/105_final_cdr_summary.png) · [final eq summary](../figures/historical/106_final_eq_summary.png). Combined prior Phase 6 screenshot reported lock 29.875 ns, centered timing 0.04984 UI and Hres −1.706 dB; final source gives 30.571 ns, 0.049775 UI and −1.720 dB. Different development versions are retained without inventing a reconciliation. [combined cdr](../figures/historical/073_combined_cdr.png) · [combined eq](../figures/historical/074_combined_eq.png).

![Baseline acquisition](../figures/reproduced/baseline/acquisition_zoom.png)

![Combined residual timing](../figures/reproduced/combined/cdr_timing_full_run.png)

![FFE DD history](../figures/reproduced/combined/joint_dd_ffe.png)

![DFE DD history](../figures/reproduced/combined/joint_dd_dfe.png)

![Baseline recovered PAM4](../figures/reproduced/baseline/final_pam4_clusters.png)

![Combined recovered PAM4](../figures/reproduced/combined/final_pam4_clusters.png)

The plots show symbol-conditioned amplitude distributions, not time-folded eye diagrams. Q is adjacent cluster mean separation divided by sum of their standard deviations, using TX labels for measurement. Even with zero observed errors in these two finite records, combined disturbances reduce Q and increase timing fluctuation; no zero true SER claim is made.
