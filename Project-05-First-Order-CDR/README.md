# Project 05 — First-Order Digital PAM4 CDR

**56 GBd PAM4 | Early–Late TED | Block-based phase recovery | Jitter characterization**

## Overview

Develop a first-order digital clock and data recovery (CDR) behavioral model from a shaped PAM4 waveform, progressively remove ideal timing assumptions, and quantify the resulting acquisition, jitter rejection and failure modes. The final implementation uses an independently advanced receiver time state, 32-UI TED accumulation, 8-UI feedback latency and 1/32-UI phase quantization. The emphasis is timing recovery and architectural trade-offs, not hardware or standard compliance.

## Key results (reproduced from the supplied final source)

| Metric | Result |
|---|---|
| Rate | 56 GBd / 112 Gb/s raw PAM4 |
| SJ points | 1.333 MHz / 0.15 UIpp; 4 and 40 MHz / 0.05 UIpp |
| Other impairments | 50 ppm, 0.01 UI RMS RJ, normalized AWGN sigma 0.05 |
| Acquisition | First qualifying window begins at 40 UI (0.714 ns); confirmed retrospectively through index 239 |
| Errors | 4 / 100,000 per case, all at indices 13, 28, 32, 35 |
| Post-window-start SER | 0 observed / 99,960 per case; not proof of zero true SER |
| Wrapped post-lock timing RMS | 0.01519–0.01674 UI |
| Residual SJ transfer | 0.7030 (−3.06 dB) at 83 MHz; near −3 dB crossing |
| Project-defined validation | 3 / 3 selected points PASS (not a full JTOL mask) |

![Acquisition errors](figures/reproduced/acquisition_error_events.png)

![Residual jitter transfer](figures/reproduced/residual_transfer_db.png)

## Architecture

```mermaid
flowchart LR
    A[PAM4 symbols] --> B[8 samples/UI and shaping FIR]
    B --> C[AWGN and timing-warp sampler]
    C --> D[Early / center / late samples]
    D --> E[PAM4 slicer]
    D --> F[Early-Late TED]
    E --> F
    F --> G[32-UI sum and gain]
    G --> H[8-UI feedback delay]
    H --> I[Receiver time state and phase quantizer]
    I --> D
    E --> J[Truth-based offline SER evaluation]
```

The detector uses the slicer decision, not the transmitted symbol. The simulation uses transmitted truth only to synthesize the environment and compute diagnostic errors/lock; the final loop does not reset to a known symbol center at every UI.

## Why this project matters

- **Tracking is not always helpful:** historical high-SJ-frequency cases show closed-loop SER worse than open-loop SER.
- **Acquisition is local:** the historical initial-phase sweep exposes neighboring-symbol alignment with SER near 0.75, motivating proper lock and alignment verification.
- **Hardware timing matters:** finite resolution, feedback delay and block-rate updates are explicitly modeled.
- **Residual transfer is not recovered-clock JTF:** the measured response is the injected SJ component left in sampling error, not the amplitude of the recovered clock or a JTOL limit.

## Technical documentation

| Document | Coverage |
|---|---|
| [01 — Baseline and jitter](docs/01_baseline_and_jitter.md) | PAM4 shaping, sampling sweep, early-late loop, SJ/RJ/AWGN stress and failure |
| [02 — Architecture and acquisition](docs/02_architecture_and_acquisition.md) | Removing ideal timing, adjacent-UI ambiguity, quantization, latency, block update |
| [03 — Final characterization](docs/03_final_characterization.md) | Final settings, lock/SER definitions, residual transfer, limitations |
| [Figure index](figures/README.md) | Historical evidence and reproduced plots |

## Reproduce

From the Project 05 directory:

```bash
python -m pip install -r requirements.txt
python src/first_order_cdr.py
python src/reproduce.py
```

The first command script is the supplied final code, renamed from `tre` without byte changes. It displays the original plots. `reproduce.py` imports it unchanged and runs the same experiments, saves six figures and exports detailed CSV diagnostics. It can be run headlessly. See [validation](results/validation.csv), [transfer sweep](results/residual_transfer.csv), [original run log](results/original_run.log), [reproduction log](results/reproduce.log), and [environment](results/environment.json).

## Scope and limitations

The earlier development experiments survive as historical report evidence only; their independent scripts were not included in the upload. The final source uses deterministic shared random seeds, a simple symmetric FIR waveform shaper, interpolated timing disturbances and a normalized amplitude-noise proxy. Three finite-length SJ points are not IEEE/OIF compliance or complete jitter tolerance. The lock criterion and slip metrics use diagnostic truth; the original slip metric is a rounded mean and can miss intermittent slips. The exported nearest-UI diagnostic provides a separate post-lock check. No actual analog PLL, RTL, physical channel, BER sign-off or independent seed sweep is demonstrated. The original summary is hard-coded; results in this README come from the actual rerun and CSV, not the summary text alone.

[Back to Algorithm Lab](../README.md)
