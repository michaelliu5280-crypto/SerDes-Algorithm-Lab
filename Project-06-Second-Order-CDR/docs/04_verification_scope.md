# 04 — Verification scope, metric definitions and reproducibility

[Project home](../README.md)

## Provenance and experimental coverage

| Result family | Evidence status |
|---|---|
| Early Ki study, historical +100 and +500 ppm steps, uncalibrated TED investigation | Historical screenshots and analysis; original intermediate scripts unavailable |
| Windowed coarse acquisition and frequency-fit initializer | Historical only; absent from the supplied final source |
| Final residual transfer, 3-channel, 3-SJ, 3-RJ, 3-static-ppm cases | Executed from unchanged original showcase (18 cases) |
| Full historical 3×3 SJ matrix | Historical, not all nine cells rerun |
| Showcase tests 6 and 7 | Printed historical constants, not simulations in original code |
| Continuous +500→-500 ppm reversal, matched Ki=0 control | New supplemental experiment on original generic runner |
| Combined 0.15 and 0.30 UIpp stress | New execution of existing channel runner at explicit conditions; original combined script unavailable |
| Four integral gains, baseline and 200 MHz | New supplemental parameter sweep on original generic runner |
| First-order 83 MHz | Project 05 measured reference, not remeasured in this package |

The original source is copied without algorithm edits from the supplied extensionless `risen` file, renamed `src/second_order_cdr.py`. `reproduce.py` captures the five original plots and exports CSVs for live tests. The plot-export wrapper relabels the RJ standard-deviation metric and identifies the historical first-order reference; it does not change the simulation. `extend_validation.py` loads the original definitions without executing the showcase, adds a piecewise-continuous phase drift to the existing environment, and calls the original channel runner. `gain_sweep.py` sets Ki in those original definitions. Added scripts are separate and their output is labeled supplemental. The historical log captures and plots remain separate under `figures/historical/`.

## Important metric distinctions

- The generic runner's `timing_rms` is **standard deviation** of timing error wrapped to [-0.5, 0.5) UI, not root mean square about zero. For bias `b` and std `s`, total RMS is sqrt(b^2+s^2). The added matched-model RMS plot includes the bias; the CSV reports bias and std independently.
- Generic `ui_slip` is the most frequent nearest integer UI offset in the evaluated window. It can miss brief wrong alignments. The exported static/SJ/RJ CSVs additionally record the number of nonzero nearest-UI offsets and transitions. These are diagnostics against known simulator timing, not an implemented receiver slip detector.
- A frequency-state mean near -input ppm is not proof of phase lock or data integrity. In this time-warp model the exact effective correction also depends on the time-coordinate convention.
- `H_res` measures the sinusoidal component of wrapped residual timing, not recovered-clock JTF. The −3 dB crossing is interpolated; the measured maximum is limited to sampled frequencies and amplitudes. For the combined historical wrong-alignment case the residual-transfer metric is not a clean small-signal loop response.
- Channel validation uses training-label alignment and separate tracking, but does not return timing trajectories or independently certify the true absolute UI alignment. The reported error rate is relative to the selected label offset. Historical slip/RMS values are not reproduced by that function.
- Static and SJ/RJ live results use fixed pseudorandom seeds (data 1, AWGN 200, RJ 100) and synthetic channels. These are deterministic scenario comparisons, not Monte Carlo yield or hardware sign-off. Zero observed errors in 130,000 symbols gives a one-sided 95% binomial upper bound about 2.30e-5 only under an independent stationary-error assumption; errors in CDR systems may be correlated. No claim of true zero SER or compliance.

## Supplemental reversal definition

The step script uses 300k UI, +500 ppm until UI 150000, then -500 ppm with continuous accumulated phase, healthy channel and original baseline SJ/RJ/AWGN. Both loop variants use the same environment and Kp. The integral gain is either 0 or 2.5e-5. Frequency confirmation is the first endpoint of 1024 consecutive causal trailing-mean windows (each 1024 UI) within ±5 ppm of the target; post-step windows contain only post-step samples. This is an offline evaluation of a causal criterion, not a hardware lock flag. Reacquisition time is measured from the step to the confirmation endpoint. Before/after steady metrics exclude the first 20k UI of each region. The CSV error count excludes only the initial 20k UI and therefore includes the frequency reversal and its transient. The historical 62.55 ns and supplemental confirmation time use different definitions and cannot be equated.

## Running

From the project directory, with Python 3 and the pinned NumPy/Matplotlib dependencies:

```bash
python -m pip install -r requirements.txt
python src/reproduce.py --output reproduced
python src/extend_validation.py --output extended
python src/gain_sweep.py --output gain_sweep
```

Each script runs a finite sweep; the training search can be relatively slow because it loops over 160 phase/offset combinations and 5,000 symbols. The original showcase is also directly runnable with `python src/second_order_cdr.py`, but displays figures interactively and prints historical constants for tests 6–7. The wrapper captures plots headlessly. See [environment](../results/environment.json) and [original log](../results/original_showcase.log) for the executed environment. No RTL, measured S-parameters, real link training protocol, actual hardware phase detector, BER compliance or production JTOL mask is provided.
