# 05 — Reproducibility and verification scope

[Project overview](../README.md)

## Source and execution

The original ZIP contained one extensionless Python file, `immortal`. It is preserved byte-for-byte as `src/channel_equalization.py`; SHA-256 `cb54c8b5dc5be7fd28d6bb6a6fec207af094844b9995d39a49f71d9657b66ce6`. The supplied file is a sequential script; run it directly for its baseline (edit SCENARIO locally to combined if desired). The separate `reproduce.py` runner selects scenario without editing the source and saves figures and structured diagnostics.

```bash
python -m pip install -r requirements.txt
python src/reproduce.py --case original --output reproduced_original
python src/reproduce.py --case all --output reproduced_all
```

`original` runs the two shipped scenarios. `all` adds four new channel reconstructions. A single `--case reflection`, `deep_notch`, `package`, `crosstalk`, `baseline` or `combined` is also supported. The output folder receives a scenario CSV and each case's run log, JSON and PNGs. The packaged results were produced by independent per-case executions and a common summary. Python 3.13.5, NumPy 2.3.5, Matplotlib 3.10.8, CPU, fixed seeds 1 (victim), 2 (AWGN), 3 (RJ), and 41 (new aggressor). Original baseline/combined each executed twice; shared numerical fields match exactly, except inactive SJ values represented as null in the runner (source prints zero). Four supplemental corners each executed once. No cross-platform verification.

## Explicit reconstructed channel assumptions

- Reflection: after DC-normalizing the original truncated channel, convolve with [1, 0…0, 0.12] at 24-sample delay and renormalize DC gain. The original frequency plot is not updated for this case, so it is deliberately not exported in supplemental plots.
- Deep notch: add 12 exp(−0.5((f_GHz−18)/2)²) dB to the original loss law, recompute minimum-phase response and crop as in source.
- Package: add 4 f_GHz/28 dB (assumed linear extrapolation) plus 4 exp(−0.5((f_GHz−24)/1.5)²) dB. The exact historical roll-off law was not provided.
- Crosstalk: independent equal-probability PAM4 seed 41, same channel, sample-spaced [1,−1] transition filter (spacing is an explicit reconstruction choice), delay 4 samples, scale to 0.1 times victim waveform RMS, then add before AWGN. Historical aggressor seed and exact processing unavailable. JSON reports measured RMS ratio. This is not a measured multiport crosstalk channel.

The original program still prints the internal scenario as baseline for supplemental cases; the runner prepends the actual case label. `nyquist_loss_db` records the synthesized loss law before any time-domain echo or added interference, not a measured end-to-end loss. No parameters of CDR/FFE/DFE were retuned. The wrapper asserts matching decision count and shape constraint. It exports source plots for original runs and timing/frequency/cluster plots for reconstructed corners. Historical single-factor stress tests and earlier algorithm versions have no supplied executable source, so they are shown as historical evidence only.

## Metric definitions and limitations

| Metric | Interpretation / limitation |
|---|---|
| SER | Count of wrong symbols / evaluated symbols; not BER or post-FEC compliance |
| Q | min adjacent mean separation / sum of adjacent standard deviations; TX-conditioned diagnostic, not physical eye height or COM |
| FFE shape penalty | 10log10(1+w₁²), unscaled white-noise gain proxy, not system noise budget |
| DFE L1 | sum(abs(b)); workload/feedback strength proxy, not gate count or proof of error propagation |
| Centered timing RMS | np.std(residual timing); separate signed bias and total RMS |
| SJ residual | least-squares sine/cosine amplitude ratio at injected frequency, not recovered-clock transfer or JTOL mask |
| Slip proxy | Count of validation timing samples at least 0.5 UI away from validation mean; can miss persistent wrong-UI lock and does not certify no cycle slips |
| Lock time | Retrospective start of a 256-UI interval, estimated against future steady reference; smoothing and thresholds differ by scenario |
| Timing reference | Known symbol index, pulse-peak location and main-cursor amplitude; not blind acquisition |
| Validation | Fixed coefficients after joint DD; gap seed uses last DD decisions, not immediately preceding symbols; no separate seed/multi-corner sign-off |

For zero observed errors, a one-sided 95% binomial upper limit is 1−0.05^(1/N), ~1.37e−5 baseline and ~1.36e−5 combined. This is a conditional IID-symbol illustration only; DFE error correlations and fixed seeds limit the interpretation. No claim of zero true SER, ultra-low BER, real hardware lock time or industry compliance. No measured S-parameters, ADC quantization, CTLE, TX bandwidth, real FEC or independent multi-lane validation in this source. The project establishes a behavioral receiver architecture under explicit assumptions; Project 08 and 10 investigate additional impairments.

## Historical evidence preservation

The source Word report has 73 pages and 106 embedded image occurrences. 38 plots and 46 numerical screenshots/tables are retained, indexed by original document image ordinal. Formula/prose-only images are translated into the English technical narrative instead of duplicating raw notes. Screenshots 079 and 086 were cropped at the bottom to remove terminal prompt fragments; 086 contained a visible local shell path. The full original Word file is not included. Historical and rerun CSVs are separate; no historical number was overwritten by new results.
