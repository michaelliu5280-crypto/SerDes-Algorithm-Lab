# 05 — Verification scope, assumptions and reproducibility

[Project overview](../README.md)

## Evidence provenance

- Historical evidence: original 68-page development report, 93 embedded images. All 22 identified experiment charts and 42 numeric/comparison screenshots are retained, with source image sequence numbers. The remaining 29 images contain conceptual explanations, equations, architecture summaries or repeated conclusions; their substantive content is represented in the English documents rather than publishing conversational screenshots. The terminal command line in image 004 is cropped to remove a local path. The raw Word report is not included.
- Reference program: `src/afe_link.py` is the original ZIP member `side 8/keep` renamed to a Python extension, with identical bytes. It implements the final seven cases, not all earlier phase scripts.
- Reproduced evidence: original seven cases executed directly with a headless backend; wrapper executed the same source again, exported full returned metrics, saved the four original plots, and produced additional diagnostic plots. The original console text matched the wrapper's original portion after removal of headless display warnings.
- Supplemental evidence: one matched combined-stress run (zero middle-threshold residual) uses the existing `run_link` function and same random arrays. It is labeled separately and does not replace historical results.

## Measurement definitions and limitations

| Metric / block | Actual scope |
|---|---|
| Channel | Synthetic magnitude law, approximate minimum phase, finite impulse crop and normalization. No measured S-parameters, return loss or package extraction. |
| TX/RX AFE | First-order pole approximations; static PAM4 level mapping. No transistor-level design, nonlinear dynamic driver model, supply/temperature/process corners, or power/area measurement. |
| CTLE | Bilinear-transform one-zero/one-pole filter with unity DC gain, asymptotic boost, Gaussian noise added upstream. Not a complete analog noise model. |
| Offset / AGC | Batch estimates over a finite early window, applied to the whole waveform; case-specific pre-CTLE RMS target. Not a causal servo or gain loop. |
| ADC range | Uses peak of the complete case waveform, before added ADC internal noise. Not fixed across cases, not hardware causal. |
| ADC resolution | 6-bit uniform mid-rise; ENOB is an internal-noise proxy, not measured SINAD. Quantization occurs at oversampled grid points followed by linear interpolation; not a hardware ADC clock/interleaver design. |
| Clipping | Fraction of oversampled waveform inputs outside the range; not symbol-center clipping rate. |
| CDR | Uses known model-derived main cursor plus one sample, per-case normalization, precomputed full-history timing before EQ. No blind acquisition, SJ/RJ injection, phase slip diagnostic or recovered-clock feedback from equalized data. |
| Lock time | Uses final 20k samples for timing/frequency reference; detects first window of 256 consecutive points within ±0.05 UI and ±10 ppm of those references. Reports window start, not causal confirmation. Nominal confirmation endpoint is 255 UI later (~4.554 ns). |
| `timing_rms` | Standard deviation of the last 20k timing values, centered around their own mean, not total RMS or phase bias. |
| FFE | Side-tap norm projection, main fixed 1. The 0.3 dB proxy excludes subsequent gain calibration and real noise correlation. Precursor uses a future sample in offline notation, equivalent to a decision delay in hardware. |
| DFE | 3 taps, training uses known TX symbols, DD uses decisions. Calibration and validation start with known feedback history; validation then uses recursive actual decisions. No explicit error-burst or cycle-slip metric is returned in final code. |
| Slicer | Residual middle-threshold displacement is applied after training/calibration, only in final frozen validation. Does not model a residual offset corrupting acquisition or DD adaptation. |
| Minimum normalized margin | Minimum threshold-aware distance divided by corresponding TX-labelled cluster standard deviation. Not a standardized Q/COM measurement, not a physical eye height. |
| Single-factor results | Per-case recalibration/retraining, case-dependent ADC range and validation length; controlled design sensitivity, not fixed-coefficient hardware corner verification. |
| Observed SER | Direct error count divided by evaluated symbols. Fixed seed, finite sample size, possible correlated errors. Zero observed errors is not zero true SER. Under an IID Bernoulli assumption only, 0/117148 has one-sided 95% upper bound about 2.56e-5; this assumption is not established for DFE error sequences. |

## Architecture responsibility map

| Impairment | Primary design response | Limit |
|---|---|---|
| TX/RX finite bandwidth / smooth loss | TX FIR, CTLE, FFE/DFE | Swing and noise costs, finite memory |
| Precursor ISI | CTLE and precursor FFE tap | Causal DFE cannot directly cancel future-symbol terms |
| Postcursor ISI | TX FIR, CTLE, FFE, DFE | Noise and error propagation trade-off |
| PAM4 level compression | TX linearity / level calibration, appropriate slicer thresholds | Threshold calibration cannot recreate spacing |
| Gain / DC translation | AGC / offset calibration | Existing noise scales too; finite-window estimation bias |
| Quantization and ENOB uncertainty | ADC resolution / noise architecture, gain and range | Random error is not deterministic ISI |
| Saturation | AGC / ADC full-scale design | Clipping discards amplitude information |
| Residual slicer offset | Threshold calibration | Final experiment only applies offset after training |
| Frequency offset | PI CDR | Frequency tracking does not imply correct symbol decisions |

## Reproduce

From the project directory (Python environment with NumPy and Matplotlib):

```bash
python -m pip install -r requirements.txt
python src/afe_link.py
python src/reproduce.py --supplemental
```

The original script displays four figures and prints the seven-case table. In headless environments run the wrapper instead; it saves figures under `figures/reproduced/` and CSV/JSON under `results/`. To avoid overwriting the committed data, use `python src/reproduce.py --output rerun --supplemental`. The wrapper does not modify the core algorithm. Environment versions are in [environment.json](../results/environment.json); cross-platform exact equality is not asserted.

No real hardware, full JTOL, BER/FEC, or standards compliance is claimed. Project 09 and Project 10 address other verification questions separately.
