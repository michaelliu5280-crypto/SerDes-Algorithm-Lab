# 04 — Integrated stress tests and channel-specific failure modes

[Project overview](../README.md)

## Historical single-factor stress tests (Phase 6D)

Each case in the report repeats receiver bring-up. Frequency offset sweep +50/250/500 ppm: recovered mean correction close to negative input and centered timing std ~0.0108–0.0122 UI. The three RJ settings 0.005/0.010/0.020 UI RMS increased centered timing variation and reduced Q. With SJ=0.15 UIpp, 4 MHz was strongly suppressed, 73.5 MHz had substantial residual, and 200 MHz showed residual gain above unity. The 4 MHz lock diagnostic starts at a longer averaging window (250 ns), not necessarily slower physical acquisition. These are historical sweeps, not independently rerun in this package. Evidence: [ppm sweep](../figures/historical/062_ppm_sweep.png) · [rj sweep](../figures/historical/065_rj_sweep.png) · [sj sweep](../figures/historical/070_sj_sweep.png) · [combined timing](../figures/historical/072_combined_timing.png) · [combined cdr](../figures/historical/073_combined_cdr.png) · [combined eq](../figures/historical/074_combined_eq.png).

![ppm timing stability](../figures/historical/063_ppm_timing_stability.png)

![ppm acquisition](../figures/historical/064_ppm_acquisition.png)

![rj eye quality](../figures/historical/066_rj_eye_quality.png)

![rj dfe workload](../figures/historical/067_rj_dfe_workload.png)

![sj transfer](../figures/historical/069_sj_transfer.png)

## Historical channel pairs — keep the original evidence

Each pair has its own baseline; versions differ. Numbers below are transcribed from the historical console screenshots, not a single common-baseline controlled ranking.

| Corner | Historical DFE L1 (base→corner) | Worst eye (base→corner) | Final observed SER | Max burst |
|---|---:|---:|---:|---:|
| Reflection | 0.21466→0.33953 | 6.8774→5.5808 | 0 | 0 |
| Deep notch | 0.21501→0.66849 | 6.8274→2.9101 | 5.655e−5 | 2 |
| Package | 0.21481→0.41350 | 6.8202→2.6069 | 2.773e−4 | 4 |
| Crosstalk | 0.21472→0.24543 | 6.8466→2.8516 | 2.452e−4 | 1 |

### Reflection: +3 UI delayed echo, amplitude 0.12

![reflection cursors](../figures/historical/076_reflection_cursors.png)

![reflection dfe workload](../figures/historical/077_reflection_dfe_workload.png)

The echo falls within the 3-tap DFE's nominal feedback span. Higher DFE L1 and lower Q expose the cost even when no error is observed. Evidence: [reflection eye quality](../figures/historical/078_reflection_eye_quality.png) · [reflection results](../figures/historical/079_reflection_results.png).

### Deep notch: 18 GHz, 12 dB extra loss, Gaussian sigma 2 GHz

![notch response](../figures/historical/081_notch_response.png)

![notch cursors](../figures/historical/082_notch_cursors.png)

![notch dfe workload](../figures/historical/083_notch_dfe_workload.png)

Large feedback burden indicates residual channel memory beyond smooth-loss compensation. Strong feedback can increase error propagation risk, but a burst by itself does not identify its cause. Historical case had nonzero SER and max burst 2. Evidence: [notch eye quality](../figures/historical/084_notch_eye_quality.png) · [notch definition](../figures/historical/085_notch_definition.png) · [notch results](../figures/historical/086_notch_results.png).

### Package proxy: extra 4 dB at 28 GHz plus 24 GHz resonance, depth 4 dB, sigma 1.5 GHz

![package response](../figures/historical/088_package_response.png)

![package dfe workload](../figures/historical/089_package_dfe_workload.png)

Roll-off and resonance broaden the compensation requirement. Historical DD errors=21, final SER≈2.77e−4 and longest burst 4. Evidence: [package results](../figures/historical/090_package_results.png). This is not measured package S-parameter data.

### Crosstalk: independent aggressor

![crosstalk waveform](../figures/historical/093_crosstalk_waveform.png)

![crosstalk dfe workload](../figures/historical/094_crosstalk_dfe_workload.png)

A separate PAM4 aggressor, transition weighting [1,−1], +0.5 UI delay and −20 dB RMS coupling were specified historically. This interference is not deterministic victim postcursor ISI. FFE and DFE cannot cancel independent unknown data by fixed victim feedback. Historical FFE w₁ became less negative, DFE L1 rose only modestly, DD errors=7 and final SER≈2.45e−4. Evidence: [crosstalk eye quality](../figures/historical/095_crosstalk_eye_quality.png) · [crosstalk results](../figures/historical/096_crosstalk_results.png).

## Supplemental reconstructed corners — new runs, not original historical replay

The supplied final program contains only smooth-channel baseline and timing combined scenarios. A separate runner applies the above corner concepts to the final source **in memory**; it leaves the original source unchanged. All four use original baseline ppm, AWGN and seeds; each retrains EQ from scratch. This is a new controlled comparison within the final model, not an exact reproduction of the missing historical scripts. See [05](05_reproducibility_and_scope.md) for implementation assumptions.

| Case | Frozen errors / symbols | SER | Q | DFE L1 | Shape dB | Max burst |
|---|---:|---:|---:|---:|---:|---:|
| baseline | 0/218113 | 0 | 6.8319 | 0.21501 | 0.29985 | 0 |
| reflection | 0/218209 | 0 | 5.5500 | 0.33829 | 0.29993 | 0 |
| deep_notch | 0/218241 | 0 | 3.1608 | 0.76043 | 0.29504 | 0 |
| package | 2/217601 | 9.19113e-06 | 3.3134 | 0.52041 | 0.29954 | 1 |
| crosstalk | 37/219201 | 0.000168795 | 2.8483 | 0.24650 | 0.25439 | 1 |

![Q comparison](../figures/reproduced/worst_eye_quality.png)

![DFE workload](../figures/reproduced/dfe_magnitude_sum.png)

These runs support the original *qualitative* trade-off: reflection increases DFE workload; notch and package impose larger feedback demand; independent aggressor causes severe Q loss without proportional DFE L1 increase. The reconstructed notch produced zero errors despite a large DFE L1—unlike the historical notch run. The reconstructed package produced 2 errors and max burst 1, rather than the historical max burst 4. Do not overwrite historical values or claim exact reproduction. The source does not isolate every mechanism, and the finite run cannot establish absolute failure ordering. All comparisons are model-specific.
