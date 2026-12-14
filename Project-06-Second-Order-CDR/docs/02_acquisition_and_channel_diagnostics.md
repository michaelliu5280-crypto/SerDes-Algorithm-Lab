# 02 — Coarse acquisition, symbol alignment and channel diagnostics

[Project home](../README.md) · [Next: stress testing](03_characterization_and_stress.md)

## Why a stronger channel changes the problem

The original development used an asymmetric 25-sample impulse response (3.125 UI at 8 samples/UI). The initial second-order result in the challenging channel had a higher timing RMS than first order but a lower observed SER. Both loops failed the historical phase lock criterion. The integral correction nevertheless remained near the imposed frequency offset.

| Historical challenging-channel reversal | First order | Second order |
|---|---:|---:|
| Post-step timing RMS (UI) | 0.35111 | 0.47256 |
| Post-step SER | 0.2730 | 0.1715 |
| Reported post-step UI slip | -1 | 0 |
| Frequency reacquisition (ns) | N/A | 137.982 |

These timing metrics initially referenced an uncorrected nominal eye center; they are not a fair intrinsic ranking of loop noise. The second-order estimate was approximately -499.13/+498.36 ppm before/after the step.

![Historical TED scatter](../figures/historical/23_ted_scatter_uncalibrated_channel.png)

The historical TED diagnostics showed a mean timing offset of about -3.78 samples, a TED/timing correlation of about -0.3735 and substantial scatter. Investigation identified an indexing issue: `np.convolve(..., mode='same')` centers the 25-sample array near index 12, while the largest tap is index 8. The four-sample displacement is a diagnostic, not a universal eye-center estimate. The original assumption that ISI alone caused the TED failure was therefore insufficient.

Evidence: [challenging-channel comparison](../figures/historical/20_challenging_channel_order_comparison.png) · [TED diagnostic results](../figures/historical/22_ted_diagnostics.png).

## Phase-only versus joint UI/phase acquisition (pp. 17–22)

A known training sequence is used to assess sample distributions. The first phase-only sweep selected phase 0 with a very poor minimum cluster-separation metric (~0.309). The cursor-based modulo-UI reference was 7.5 samples. Selecting the phase without checking label alignment can group samples against the wrong symbol.

![Historical phase-only acquisition](../figures/historical/27_phase_only_acquisition.png)

The improved approach searches an integer symbol offset and a fractional phase together:

- Offset `m` in {-2,-1,0,+1,+2} UI, 32 phase candidates from 0 to 7.75 samples in 0.25 steps.
- For each candidate, label samples by known training symbols and compute the four conditional means and standard deviations.
- Score with `min(abs(mu[j+1]-mu[j])/(sigma[j]+sigma[j+1]))` over the three adjacent pairs. The final implementation requires at least 20 samples per cluster.
- Select the highest-quality pair and use adjacent estimated means to set three slicer thresholds.

![Historical 2D search](../figures/historical/31_two_dimensional_acquisition.png)

The earlier joint search selected offset +1 UI, phase 6.75 samples, metric 1.7803. In the historical 128-UI windowed acquisition, 39 windows produced 94.87% dominant-offset consistency, an initial phase extrapolation around 7.976 samples, estimated frequency offset 61.08 ppm versus 50 ppm injected, and phase fit RMS 0.0958 sample. Windowing reduces phase drift *within each estimation interval*; it does not remove the physical drift. A simple 50 ppm over 5,000 UI calculation gives 0.25 UI, not the 0.75 UI written in the original notes. Other jitter and indexing terms may affect observed phase displacement.

The subsequent historical fine tracking run had SER 0.02947, steady SER 0.02963 and steady correction -49.23 ppm (std 16.35 ppm). Worst adjacent normalized cluster quality was about 1.8877. Residual ISI was implicated, but this experiment is not an isolation proof of ISI as the only cause. See [windowed results](../figures/historical/32_windowed_acquisition.png), [fine CDR](../figures/historical/34_fine_cdr_result.png) and [cluster diagnosis](../figures/historical/35_cluster_diagnostics.png).

## What the final uploaded source actually implements

The final `run_channel_validation` implements the non-windowed 2D search over 5,000 known symbols, then uses a disjoint 100k-symbol tracking interval, with the first 5k tracking symbols excluded from steady metrics. It initializes frequency state to zero, not from the historical windowed frequency fit. The generic healthy-channel runner instead uses a fixed initial phase and thresholds and does not run this acquisition search. The two paths are not interchangeable.

The final channel runner aligns evaluation labels with its selected symbol offset. It returns offset, phase, training quality, error count, SER and frequency statistics, but does not export a per-symbol timing history. A selected offset is not itself proof of a cycle slip. Ground-truth timing, including a measured slip trajectory, would be required for that diagnosis.

## Receiver design implications

Coarse acquisition locates a usable symbol/phase reference and calibrates slicer boundaries; the fine PI loop follows the local timing and rate. Equalization is not present in this project. A low-noise frequency-state estimate is therefore necessary but not sufficient for a low-error receiver. A real receiver also needs a reliable training protocol, timing reference, alignment mechanism and channel equalization.
