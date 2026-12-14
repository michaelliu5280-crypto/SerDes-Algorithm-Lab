# 1. Error statistics, Gray PAM4 and vertical margin

## Phase 9.1A — finite observation length

For independent Bernoulli symbol errors with probability $p$, the probability of zero observed errors in $N$ symbols is $(1-p)^N$. For small $p$, this is approximately $e^{-Np}$. At $p=10^{-5}$ and $N=10^5$, the probability is approximately 36.8%. Zero observed errors are not a zero true SER.

The exact one-sided 95% binomial upper bound after zero errors is $1-0.05^{1/N}$, approximately $3/N$. The numerically stable implementation uses `-expm1(log(.05)/N)`. For a target probability $p_0$, the required length is $\lceil\log(0.05)/\log(1-p_0)\rceil$. Example: 100,000 symbols yield $2.9956874\times10^{-5}$; a target SER of $10^{-12}$ requires about $2.996\times10^{12}$ error-free symbols under this model. See [test length CSV](../results/required_test_length.csv).

![Historical zero-error probability](../figures/historical/003_zero_error_probability.png)

For nonzero counts, report $\hat p=k/N$ with the Wilson interval (normal quantile 1.959964, not the exact Clopper–Pearson interval). The relative interval width falls as more errors are accumulated. The original narrative used a rounded 117,000-symbol example based on Project 08, but a callout inadvertently copied the interval for 35 errors in 100,000 symbols. The corrected values are:

| N | k | SER | Wilson 95% interval |
|---:|---:|---:|---|
| 100,000 | 35 | 3.500e-4 | [2.51685e-4, 4.86702e-4] |
| 117,000 | 35 | 2.99145e-4 | [2.15114e-4, 4.15989e-4] |
| 117,052 (Project 08 actual) | 35 | 2.99012e-4 | [2.15018e-4, 4.15804e-4] |

![Historical confidence versus error count](../figures/historical/007_ser_confidence.png)

Historical evidence: [004](../figures/historical/004_zero_error_bounds.png), [005](../figures/historical/005_test_length.png), [008](../figures/historical/008_wilson_intervals.png).

The bounds are conditional on the IID trial model. PAM4 bit errors within one symbol and errors caused by ISI/CDR/DFE may be correlated. An IID bit-count bound is not automatically a guarantee for a bursty link. For independent symbol errors one can conservatively use the SER upper bound for BER since BER ≤ SER. See [Wilson table](../results/wilson_intervals.csv).

## Phase 9.1B — Gray mapping and error topology

Levels −3, −1, +1, +3 map to 00, 01, 11, 10. For a 4×4 transition-count matrix $C_{ij}$ and Hamming distances $h_{ij}$,

$$SER=\frac{\sum_{i\ne j}C_{ij}}{N},\qquad BER=\frac{\sum_{ij}h_{ij}C_{ij}}{2N}.$$

Adjacent errors have one erroneous bit; two-level jumps have two; an outer-to-outer three-level jump has one for this mapping. Thus $SER/2\le BER\le SER$; BER≈SER/2 is an approximation for mainly one-bit symbol errors, not a universal conversion.

| Historical AWGN sigma | Symbol errors | Bit errors | SER | BER |
|---:|---:|---:|---:|---:|
| .35 | 1,573 | 1,573 | .003146 | .001573 |
| .65 | 46,318 | 46,319 | .092636 | .046319 |
| 1.00 | 119,213 | 119,899 | .238426 | .119899 |

A separate sigma=1 transition-matrix run had 118,422 symbol errors and 119,065 bit errors (643 two-level jumps). Keep the runs separate.

![Historical transition probability matrix](../figures/historical/015_transition_probability.png)

Historical evidence: [010](../figures/historical/010_gray_ber_comparison.png), [011](../figures/historical/011_gray_low_noise.png), [012](../figures/historical/012_gray_high_noise.png), [013](../figures/historical/013_gray_approximation.png), [014](../figures/historical/014_transition_counts.png), [016](../figures/historical/016_transition_summary.png).

For uniform real PAM4, $E_s=5$ in the normalized sample model and real Gaussian variance $\sigma^2=N_0/2$. Hence sample SNR = $5/\sigma^2$, $E_s/N_0=5/(2\sigma^2)$ and $E_b/N_0=5/(4\sigma^2)$. Their dB offsets are 3.01 dB and 6.02 dB. These conversions assume uncoded two bits per symbol and the stated real AWGN normalization, not arbitrary sampled receiver waveforms. The original Eb/N0 sweep is archived.

Historical evidence: [018](../figures/historical/018_snr_conventions.png), [019](../figures/historical/019_eb_n0_sweep.png).

A supplemental seeded 500,000-symbol AWGN experiment counts exact Gray bit errors and transition probabilities at sigma=.35,.65,1,1.5. The additional stronger-noise case shows BER/SER=0.52944. [AWGN CSV](../results/supplemental_awgn.csv) and [transition matrix](../results/supplemental_transition_matrix.csv) are directly reproducible.

## Phase 9.2A — vertical decision margin

For an adjacent pair of clusters and threshold $T$, define $Q_L=(T-\mu_L)/\sigma_L$ and $Q_H=(\mu_H-T)/\sigma_H$; the pair's worst Q is the minimum. The weakest of the three eyes limits the threshold-aware metric. Under Gaussian marginal assumptions, each relevant tail is $Q_f(q)=\tfrac12\operatorname{erfc}(q/\sqrt2)$. For equal priors and symmetric AWGN at equal spacing, SER=$1.5Q_f(1/\sigma)$; BER≈SER/2 for predominantly adjacent errors. The historical sigma=.35 run observed 1,590 symbol errors, worst Q≈2.843 and predicted SER≈0.003217; this supports the Gaussian model in that simple AWGN case.

Historical evidence: [023](../figures/historical/023_vertical_awgn_margin.png).

Project 08 final slicer statistics were imported as rounded constants, not regenerated by the closure script. Recomputed results:

| Eye | Level spacing | Lower-side Q | Upper-side Q | Worst Q |
|---|---:|---:|---:|---:|
| Lower | 2.14725 | 7.8101 | 7.7550 | 7.7550 |
| Middle | 1.70310 | 6.1693 | 6.2154 | 6.1693 |
| Upper | 2.15142 | 7.8849 | 7.8701 | 7.8701 |

The compressed middle eye reflects RLM-style level geometry. The historical Gaussian extrapolation predicts SER≈1.50e-10 and BER≈7.49e-11; these are model estimates, not observed ultra-low error rates. Data-dependent ISI, non-Gaussian tails and correlated errors can invalidate the extrapolation. [Recomputed vertical margin](../results/vertical_margin.csv).

Historical evidence: [025](../figures/historical/025_project8_cluster_statistics.png), [026](../figures/historical/026_project8_vertical_margin.png), [063](../figures/historical/063_final_vertical.png).
