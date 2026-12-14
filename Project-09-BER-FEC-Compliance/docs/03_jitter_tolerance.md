# 3. Jitter tolerance (JTOL)

## Phase 9.4A — response versus frequency

The original locked-loop model uses Kp=.02, Ki=2.5e-5. At fixed sinusoidal jitter amplitude .15 UIpp, frequency is swept. Track ratio is recovered phase modulation RMS divided by input RMS; residual ratio is residual sampling timing RMS divided by input RMS. Low frequency is easier to track; high frequency leaves a larger residual. The historical 4 MHz result was tracking ratio 1.0072, residual RMS .000402 UI. A single jitter amplitude is insufficient to characterize JTOL.

Historical evidence: [045](../figures/historical/045_fixed_sj_transfer.png).

## Phase 9.4B — timing excursion criterion

The first teaching criterion is max absolute residual timing error <0.5 UI. This is a severe excursion proxy, not a full cycle-slip detector or a BER test. A frequency-specific sweep brackets the last passing and first failing amplitudes. No failure within the search range is a right-censored lower bound, not an exact boundary.

![Historical 500 MHz severe-excursion boundary](../figures/historical/048_slip_proxy_boundary.png)

Historical evidence: [047](../figures/historical/047_slip_boundary_table.png).

## Phase 9.4C — BER-qualified lookup proxy

Use the historical direct-count bathtub as a lookup from residual phase to error probability, and average over the timing trajectory. The threshold is 1e-3. This combines a simplified CDR timing model with a static horizontal error curve; it does not simulate full-link data recovery under SJ. It neglects data/timing correlation, changing equalizer state, transient and burst behavior. The original search steps are .05 UIpp, and reported midpoint values are estimates, not tested PASS amplitudes.

| MHz | Last tested PASS | First FAIL | Reported midpoint / lower bound | 0.5 UI proxy boundary / lower bound | Teaching mask |
|---:|---:|---:|---:|---:|---:|
| 4 | 4.00 | not seen | ≥4.00 | ≥4.00 | 4.00 |
| 20 | .75 | .80 | .775 | ≥4.00 | .50 |
| 73.5 | .20 | .25 | .225 | 2.525 | .20 |
| 200 | .10 | .15 | .125 | 1.275 | .10 |
| 500 | .05 | .10 | .075 | 1.025 | .05 |
| 1000 | .05 | .10 | .075 | 1.025 | .05 |

All last tested PASS points meet or equal the six teaching mask values; several are exactly on the limit, so no additional validated guard-band is established. At 4 MHz, the original code prints >4, but the evidence establishes PASS at 4 only. The historical curve is retained unchanged. At 500 MHz, BER qualification fails well before the severe-excursion boundary: the .075 and 1.025 UIpp midpoint estimates differ by ~13.7×. CDR tracking without a large timing excursion does not guarantee acceptable data recovery.

![Historical slip proxy versus BER-qualified JTOL](../figures/historical/050_slip_vs_ber_jtol.png)

![Historical measured bathtub lookup](../figures/historical/051_bathtub_lookup.png)

Historical evidence: [049](../figures/historical/049_ber_jtol_brackets.png), [060](../figures/historical/060_final_jtol.png).

## Supplemental independent linear-loop check

Use a simple locked linear PI phase tracker, with normalized per-UI updates

$$v[n+1]=v[n]+K_i e[n],\qquad \hat\phi[n+1]=\hat\phi[n]+K_p e[n]+v[n+1],\quad e[n]=\phi[n]-\hat\phi[n].$$

Its residual transfer is

$$H_e(z)=\frac{(z-1)^2}{(z-1)^2+K_p(z-1)+K_i z}.$$

For each frequency and input amplitude, sample the steady sinusoidal residual over 4096 evenly spaced phases; interpolate log10 of the historical bathtub display values within its support. Out-of-range samples make the point unqualified, not an extrapolated PASS. The average is a lookup estimate, and the per-phase zero-error display values are not a simultaneous confidence bound. No real TED, latency, phase quantization, transient acquisition, ppm or nonlinear CDR is modeled.

| MHz | Residual amplitude ratio | Last contiguous PASS (UIpp) | First non-PASS |
|---:|---:|---:|---:|
| 4 | .007637 | 4.00 | not seen |
| 20 | .102472 | .75 | .80 |
| 73.5 | .399394 | .20 | .25 |
| 200 | .771850 | .10 | .15 |
| 500 | .957185 | .05 | .10 |
| 1000 | .996085 | .05 | .10 |

The independent linear calculation recovers all six historical last-pass values on the stated grid. This is a consistency check using the same historical bathtub lookup, not an independent full receiver JTOL experiment. The 0.5 UI analytical boundary is $1/|H_e|$ UIpp for a pure sinusoid, capped at 4 UIpp only in the visualization.

![Supplemental linear-loop JTOL](../figures/reproduced/supplemental_linear_jtol.png)

[Historical JTOL brackets](../results/historical_jtol.csv) · [Supplemental full sweep](../results/supplemental_linear_jtol_sweep.csv) · [Supplemental summary](../results/supplemental_linear_jtol_summary.csv)
