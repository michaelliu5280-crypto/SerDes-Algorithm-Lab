# 01 — Statistical PAM4 detection

[Back to project](../README.md)

Source: original 29-page project notes, pp. 1–6 and 22–24. All measurements in this chapter are historical unless explicitly marked. The source ZIP contains the later block and final DD-MAP scripts, not the individual early experiments.

## 1. Fixed thresholds and receiver offset

Nominal levels are [-3,-1,1,3] with midpoint thresholds [-2,0,2]. A common receiver shift of +0.4 moves the ideal thresholds to [-1.6,0.4,2.4] for equal variance and priors. Batch nearest-center clustering starts with the nominal centers, assigns each sample to its nearest center, recomputes cluster means, and repeats. Thresholds are midpoints of the estimated ordered centers. This is a Lloyd-style one-dimensional K-means procedure; convergence to a local solution does not guarantee accurate labels when clusters overlap.

Historical estimate: [-1.59797823, 0.40185273, 2.40046709]. Fixed SER 0.03293; adapted SER 0.00332. This is approximately 89.9% relative reduction for that experiment.

![Offset histogram](../figures/historical/02_offset_histogram.png)

## 2. Unequal spacing

A second case uses levels [-3,-0.8,1,2.6], with gaps [2.2,1.8,1.6]. Midpoints [-1.9,0.1,1.8] differ from nominal. The historical experiment estimated thresholds near these values and reduced SER from 0.01567 to 0.00872. It corrects decision placement, not the reduced upper-eye spacing.

![Unequal spacing](../figures/historical/04_unequal_spacing_histogram.png)

## 3. Unequal noise variance and ML

For Gaussian class k, the likelihood density is

$$p(r|k)=\frac{1}{\sqrt{2\pi}\sigma_k}\exp[-(r-\mu_k)^2/(2\sigma_k^2)].$$

Under equal priors, an adjacent ML boundary is obtained by equating the two densities. Unequal standard deviations generally move the boundary away from the midpoint; in the observed cases it shifts toward the narrower distribution. With means [-3,-1,1,3] and sigmas [0.2,0.45,0.3,0.5], historical ML thresholds were approximately [-2.3487,0.1728,1.7879], lowering SER from 0.01194 to 0.00514.

![Unequal noise](../figures/historical/06_unequal_variance_histogram.png)

## 4. MAP and priors

For minimum symbol-error probability under equal error cost, compare posterior scores proportional to $p(r|k)P_k$. The adjacent boundary condition becomes $p(T|k)P_k=p(T|k+1)P_{k+1}$. The full unconstrained MAP rule selects the maximum score over all four levels; the project's three-boundary approximation is more restrictive. Gaussian distributions with unequal variance can have multiple crossings, so a single ordered boundary is not universally optimal.

| Historical priors | ML SER | MAP SER |
|---|---:|---:|
| [0.1,0.2,0.3,0.4] | 0.00654 | 0.00652 |
| [0.05,0.1,0.15,0.7] | 0.00683 | 0.00536 |

The first observed difference is tiny; no statistical significance or universal improvement is claimed. The skewed-prior test exhibits a larger observed gain.

## 5. DD midpoint vs oracle and DD-MAP

When class variances differ, updating means alone is not enough. Historical DD midpoint SER = 0.01237; oracle ML SER = 0.00511 (gap 0.00726). The oracle uses known class statistics and is a reference, not a practical estimator.

![DD midpoint versus oracle ML](../figures/historical/34_dd_midpoint_vs_oracle_ml.png)

A separate historical unequal-variance, unequal-prior experiment used the same nominal means, sigmas [0.2,0.45,0.3,0.5] and priors [0.1,0.2,0.3,0.4]. It estimated means, variances and priors through decisions, yielding:

| Detector | SER |
|---|---:|
| DD midpoint | 0.01575 |
| DD-MAP | 0.00668 |
| Oracle MAP | 0.00631 |

The absolute gap to oracle fell from 0.00944 to 0.00037. This is not the final time-varying common-mode benchmark, and its exact source script was not supplied. The [original numerical evidence](../figures/historical/36_dd_map_unequal_statistics.png) is retained.
