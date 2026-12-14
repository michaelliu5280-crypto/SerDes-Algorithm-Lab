# 4. FEC cliff and error correlation

## Phase 9.5A/B — bounded-correction model

The original teaching abstraction uses n=544 **bits** per codeword and t=15 **bit errors** of correction capacity. It is not an implementation of RS(544,514), which uses symbols, not bits. No encoder, parity, syndrome, miscorrection, interleaver or decoder datapath is simulated. For a word with K≤15 errors, the proxy removes them all; for K>15 it leaves all input errors unchanged. It assumes knowledge of the actual error count. The resulting residual bit-error fraction uses all n input bits per word, not a payload-only denominator.

Under independent errors, K~Binomial(n,p), E[K]=np. Word failure probability is $P(K>t)$. For this all-or-nothing rule, the expected residual bit-error probability is

$$p_{post}=\frac1n E[K\mathbf{1}_{K>t}]=p\,P(\mathrm{Binomial}(n-1,p)\ge t).$$

The second expression follows by conditioning on one particular bit being erroneous. It is NOT the same as word failure probability or $p P(K>t)$.

Historical initial experiment at near .01 input BER: 200,000 words, 35 failed words, maximum 20 errors in one word. A later sweep used 300,000 words per point; the stored data show .01001→4.332108e-6 and .02002→2.692488e-3. The report's prose used .10 and .20 in one sentence, but the table shows .01 and .02. The closure teaching cliff indicator is word-failure rate ≥1e-3, first crossing at pre-BER≈.01202 on the historical grid. It is not a universal FEC threshold.

![Historical FEC cliff](../figures/historical/061_final_fec_cliff.png)

Historical evidence: [052](../figures/historical/052_fec_iid_initial.png), [054](../figures/historical/054_fec_cliff_table.png).

### Supplemental IID validation

18 probabilities (.001 to .03), 300,000 independently generated binomial error counts per point: 5.4 million simulated codewords. Analytic binomial tails and seeded Monte Carlo estimates are compared. Examples:

| Target pre-BER | Observed post-BER | Analytic post-BER | Failed codewords |
|---:|---:|---:|---:|
| .009 | 1.8934e-6 | 1.4653e-6 | 19 |
| .010 | 5.6373e-6 | 4.8579e-6 | 56 |
| .011 | 1.3627e-5 | 1.3731e-5 | 135 |
| .012 | 3.4210e-5 | 3.4032e-5 | 336 |
| .020 | 2.6738e-3 | 2.6749e-3 | 25,267 |

Analytic values are exact under the stipulated probability model, not empirical low-BER validation. Zero observed post-errors at low p are not plotted as a measured BER=0 on a log axis. The original closure plot uses a 1e-8 plotting floor for zero entries; this is neither a measured value nor a confidence bound.

![Independent binomial FEC validation](../figures/reproduced/supplemental_fec_cliff.png)

[IID sweep and analytic expectations](../results/supplemental_fec_iid.csv) · [Stored historical sweep](../results/historical_fec_cliff.csv)

## Phase 9.5C — burst-error concentration

Historical near-1e-3 input BER: IID pre=1.001808e-3, zero observed residual errors; burst pre=1.002451e-3, residual=1.002451e-3. The historical burst length was 20 bits, exceeding the correction capacity when contained in a word. Preserve the original experiment results; its exact burst generation and framing code are unavailable.

![Historical IID error-count distribution](../figures/historical/055_iid_error_distribution.png)

![Historical burst error-count distribution](../figures/historical/056_burst_error_distribution.png)

Historical evidence: [057](../figures/historical/057_iid_vs_burst_table.png).

A supplemental controlled experiment fixes the **exact number of input errors** across two distributions at each target BER. Use 30,000 codewords (16,320,000 bits), uniformly select distinct bit locations for the dispersed fixed-count case, and select distinct non-overlapping 20-bit groups (27 possible groups per word, four remaining bits unused) for the intentionally contained-burst case. This is a deliberately stressful word-aligned construction, not an arbitrary burst process or a physical DFE error stream. Uniform sampling without replacement is not strictly IID; the separate binomial experiment above is IID.

| Target pre-BER | Input errors in both models | Dispersed post-BER | Contained-burst post-BER | Burst failed words |
|---:|---:|---:|---:|---:|
| .001 | 16,320 | 0 observed | .001 | 801 |
| .003 | 48,960 | 0 observed | .003 | 2,341 |
| .010 | 163,200 | 2.94118e-6 | .010 | 7,173 |

Identical input counts yield radically different residual error fractions. In the constructed burst model every affected word exceeds t, so every injected error remains. The dispersion/interleaving hypothesis is physically meaningful but no interleaver or actual FEC is verified here. In a real system one must characterize error clustering, codeword alignment, decoder behavior and the upstream error mechanism.

![Matched-count burst experiment](../figures/reproduced/supplemental_burst_distribution.png)

[Matched error-count results](../results/supplemental_matched_bursts.csv)
