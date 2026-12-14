# 03 — Final adaptive decision-directed MAP tracker

[Back to project](../README.md)

Source: original report pp. 24–29 and original `goal 2` script (renamed `adaptive_dd_map.py`). The benchmark is reproduced directly from that script.

## 1. Causal estimation and decision boundaries

At each sample n, the slicer uses the previously stored thresholds to determine label d. Let the innovation be $e_d[n]=r[n]-\hat\mu_d[n]$ using the pre-update mean. For the selected class:

$$\hat\mu_d[n+1]=(1-\mu_n)\hat\mu_d[n]+\mu_n r[n]$$
$$\hat v_d[n+1]=(1-\beta_v)\hat v_d[n]+\beta_v e_d[n]^2.$$

Other class means and variances stay unchanged. All priors are updated by EWMA toward a one-hot vector for d, clipped to at least 1e-6 and normalized. At n divisible by 100, the code searches 3,000 equally spaced points between each adjacent pair of estimated means and selects the minimum absolute difference of the two prior-weighted Gaussian densities. Variance is floored at 1e-6 before taking square roots. The threshold update affects subsequent decisions, not the current decision. This is an approximate ordered adjacent MAP rule, not a full unconstrained classifier.

## 2. Common-mode shift detector

Maintain one innovation EWMA per level; update only the selected level with gamma=0.01. Average all four innovation estimates to form the common-mode value C. Coherence is the number of level innovations with the same sign as C (at least three required).

- NORMAL → FAST: |C|>0.03 and sign coherence for 20 consecutive samples.
- FAST → NORMAL: |C|<0.02 for 200 consecutive samples.
- Mean update rate is 0.0175 in NORMAL and 0.10 in FAST. Variance and prior rates remain 0.01.

Unlike the rejected block-level smoothed-RMS controller, this detector seeks coherent directional movement across levels. It targets common-mode shifts, not arbitrary independent level movement. The confirmation counters count samples, not blocks or separate updates of all four levels.

![Innovation trace](../figures/reproduced/dd_map_common_mode.png)

## 3. Benchmark and metric definitions

| Parameter | Value |
|---|---|
| Samples / random seed | 100,000 / 170 |
| True PAM4 levels | [-3,-1,1,3] |
| True priors | [0.25,0.25,0.25,0.25] |
| Gaussian sigma | 0.35 |
| Offset schedule | 0 for [0,40000), +0.6 for [40000,70000), -0.3 for [70000,100000) |
| Initialization | nominal centers and thresholds; uniform priors; variances initialized to known sigma squared |

SER is the fraction of sample decisions unequal to transmitted class indices. The steady regions intentionally exclude startup and the first 10,000 samples following each step. Transient SER covers the first 1,000 samples after each step. Detection delay is the sample difference from each known step to the first subsequent NORMAL-to-FAST transition (the first step search is bounded by the second step). Settling is measured only for T2: find the first run of 300 samples within ±0.05 of target and report its start relative to the step. This is not guaranteed permanent lock or simultaneous three-threshold settling. The original search runs to the end of the trace; for these runs the qualifying intervals occur before the next step/end.

## 4. Reproduced results

| Region (zero-based samples, end excluded) | Errors / symbols | SER | T2 residual std |
|---|---:|---:|---:|
| [10000,40000) | 105 / 30000 | 0.00350 | 0.03544 |
| [40000,41000) | 24 / 1000 | 0.02400 | 0.23958 |
| [50000,70000) | 68 / 20000 | 0.00340 | 0.04087 |
| [70000,71000) | 54 / 1000 | 0.05400 | 0.32636 |
| [80000,100000) | 59 / 20000 | 0.00295 | 0.04157 |

Full run SER = 407/100,000 = 0.00407; FAST count 2,453/100,000 = 2.453%. Detection delays 62 and 88 samples; T2 settling times 600 and 1,200 samples. The FAST intervals (start inclusive, end exclusive) are [40062,40941), [41078,41537), [70088,71203). The first transition includes a FAST re-entry, so detection delay should not be interpreted as a single uninterrupted acquisition episode. The larger second step (-0.9) results in slower observed settling and more errors in this test. Final T1/T2/T3 = [-2.25397831,-0.29417134,1.69232428], errors relative to ideal = [0.04602169,0.00582866,-0.00767572]. Final means, variance-derived sigmas and priors are retained in the raw log. The final estimated priors fluctuate around their true values; they are not exact.

![Threshold tracking](../figures/reproduced/dd_map_threshold_tracking.png)
![First step zoom](../figures/reproduced/dd_map_step_40000.png)
![Second step zoom](../figures/reproduced/dd_map_step_70000.png)

## 5. Engineering interpretation and next steps

The final sample-wise loop can track the tested offsets with no transmitted labels in adaptation and avoids running K-means for every block. MAP boundaries account for estimated variance and priors, although the reproduced dynamic test itself has equal true priors/variances. Earlier static unequal-statistics results support the motivation; their individual source scripts were not provided. Neither the final benchmark nor the historical comparisons establish performance under arbitrary noise, ISI, ADC resolution, or rare-class occupancy.

DD is vulnerable to misclassification bias and error feedback; the grid search does not handle all possible Gaussian crossings or verify ordered centers for pathological cases. The final controller was tuned for a specific common-mode benchmark. Robustness extensions would require independent seeds, unequal time-varying priors and variances, differential level changes, false-trigger statistics and finite-precision/complexity analysis. No such new experiments are claimed here. There is no hardware speed/area/power or physical eye-opening claim.

The block controller and final DD loop use different seeds, decisions and metric definitions. A lower block-controller transient metric cannot be interpreted as superior causal tracking. Its pooled raw T2 standard deviation also includes actual offset changes (see Chapter 02). Both original scripts and their results remain available for inspection.

[Final log](../results/adaptive_dd_map.txt) · [Region CSV](../results/dd_map_regions.csv) · [Sample trace](../results/dd_map_trace.csv) · [Environment](../results/environment.txt)
