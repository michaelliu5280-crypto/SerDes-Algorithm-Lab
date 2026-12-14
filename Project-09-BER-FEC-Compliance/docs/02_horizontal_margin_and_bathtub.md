# 2. Horizontal margin and bathtub modeling

## Phase 9.2B — reference alignment and geometric opening

The historical teaching model is a 56 GBd waveform, 32 samples/UI, causal 20 GHz first-order low-pass channel, AWGN sigma=.08. The nominal sampling reference was initially set to the middle of the UI. The scan found its best Q at +0.4625 UI relative to that arbitrary reference. Recenter the scan on the training optimum, not an assumed geometric center. This is an offline phase search, not measured CDR acquisition.

![Historical recentered horizontal Q](../figures/historical/030_horizontal_q.png)

Historical Q=0 edges: −0.50390 UI and +0.13707 UI, opening 0.64098 UI (11.446 ps). Q=0 means a cluster mean touches its decision threshold, not a specified BER opening. The causal channel's pulse settling produces an asymmetric eye.

Historical evidence: [028](../figures/historical/028_absolute_phase_scan.png), [031](../figures/historical/031_relative_phase_opening.png).

## Phase 9.2C — BER-qualified margin

Using equal symbol priors, six relevant decision tails, Gaussian marginal distributions and nearest-neighbor approximation, a worst-Q proxy is $BER\approx0.75Q_f(Q_{worst})$. This is not a general bound on actual BER. Target BER=1e-3 requires Q≈3.0038 under this proxy; historical best Q≈2.98975 gave estimated BER≈1.047e-3 and no qualifying opening. At 1e-2 and 3e-3, historical proxy openings were 0.1175 and 0.0601 UI. An open geometric eye need not qualify at a specified error target.

Historical evidence: [033](../figures/historical/033_ber_qualified_q_opening.png).

## Phase 9.3A/B — rejecting an inadequate statistical model

A bathtub is BER versus sampling phase. The original aggregate Gaussian curve collapsed all samples of each current PAM4 symbol into a single mean and standard deviation. It then evaluated a worst-Q tail proxy. In the historical direct simulation, the nominal center had zero observed bit errors among about one million bits; the displayed 95% IID upper value was 3.001e-6 while the aggregate proxy predicted about 1.03e-3. This gap is more than 300 times the upper display value, not a measured BER ratio at the center. The mismatch indicates that the model assumptions are inappropriate for this example.

![Historical aggregate Gaussian extrapolation](../figures/historical/035_aggregate_bathtub.png)

![Historical direct counts versus aggregate approximation](../figures/historical/038_measured_vs_extrapolated.png)

An aggregate spread can mix deterministic ISI from past symbols and random noise. By the law of total variance, $\mathrm{Var}(Y|S)=E[\mathrm{Var}(Y|S,P)|S]+\mathrm{Var}(E[Y|S,P]|S)$. The second term is variation of conditional means, not independent Gaussian noise.

## Phase 9.3C — conditional Gaussian statistics

Split current-symbol clusters into 16 previous/current transition groups. Model $P(y|s)=\sum_p P(p|s)P(y|p,s)$; for each group estimate conditional mean and standard deviation, evaluate threshold tails, then weight by empirical group priors. This preserves transition-dependent variation rather than treating it as random noise. A further next-symbol split can help when late sampling sees the following transition. Neither technique establishes Gaussian tail validity at unobservably low BER.

![Historical conditional Gaussian bathtub](../figures/historical/044_conditional_bathtub.png)

Historical evidence: [039](../figures/historical/039_measured_extrapolated_ratio.png), [040](../figures/historical/040_measured_bathtub_table.png), [042](../figures/historical/042_transition_subclusters.png).

### Independent supplemental validation

A fresh 500,000-symbol low-pass waveform uses a fixed seed, 32 samples/UI, 56 GBd, 20 GHz pole, white noise sigma=.08 added before interpolation, and fixed thresholds −2,0,2. A 20,000-symbol training prefix selects best phase; the remaining 480,000 symbols are evaluated at 41 offsets from −.25 to +.15 UI. A first-order discrete pole `exp(-2*pi*fc/fs)` is used. The exact historical waveform, seed and early-stage scripts are unavailable, so these are new simulations, not identical reproduction.

The selected reference is +0.4625 UI. At relative phase −.10 UI, observed BER=8.333e-6, aggregate worst-Q proxy≈1.1784e-2, 16-group conditional BER≈8.242e-6. At relative phase +.04 UI, observed BER≈8.051e-3, aggregate≈2.550e-2, 16-group≈7.699e-3 and 64-group≈8.024e-3. At zero relative phase, there are 0 errors in 960,000 bits; the IID bit-count upper display is 3.121e-6, whereas the 16-group extrapolation is ~7.74e-10. The extrapolated value is not validated by the zero count. Group statistics and direct counts use the same evaluation samples (no independent holdout for tail fitting), so agreement is a diagnostic, not proof of generalization.

![Supplemental conditional bathtub](../figures/reproduced/supplemental_conditional_bathtub.png)

[Phase sweep CSV](../results/supplemental_bathtub.csv) · [Conditional group statistics](../results/supplemental_subclusters.csv)

## Final closure: direct-count-based opening

The final closure uses 41 stored Phase 9.3B points (not the supplemental sweep). For eight zero-error phase points, 3.001e-6 is a display value, not an observed BER. Interpolate in log10(BER) across adjacent points bracketing 1e-3, selecting the closest crossings on each side of zero. Results: left −0.144435205 UI, right +0.032075835 UI, opening 0.176511040 UI or 3.151983 ps. This passes the project requirement ≥0.150 UI. The points include finite-count noise and the crossings are estimates; no industry compliance or uncertainty interval on opening is claimed. The curve is asymmetric; using only total width would hide the smaller late margin.

![Recomputed original closure bathtub](../figures/reproduced/closure_bathtub.png)

[Historical bathtub arrays with point types](../results/historical_bathtub.csv). The horizontal sweep is from a simplified low-pass channel, NOT the same complete AFE receiver that supplied the vertical statistics.
