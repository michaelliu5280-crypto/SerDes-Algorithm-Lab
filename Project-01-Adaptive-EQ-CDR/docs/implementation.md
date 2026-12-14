# Final implementation and reproduction notes

## Model and dataset

The final MLP is handwritten in NumPy using forward propagation and backpropagation: 6 inputs, 32 ReLU hidden units, one linear output. Parameter count is 6×32 + 32 + 32×1 + 1 = 257. Both features and labels are Z-score normalized. Training uses full-batch gradient descent, MSE, He initialization (seed 888), 4,000 epochs, initial learning rate 0.06 and halving every 800 epochs. No independent test partition is used.

The CSV generator uses seed 777, 1,500 examples, a randomized L1-normalized five-sample channel, Gaussian noise sigma 0.01–0.03 and uniform PPM labels between -100 and +100. Each feature vector uses 1,999 symbol-rate observations from a fixed starting phase of five samples plus cumulative drift (10 samples/UI). The training generator does not inject SJ.

| CSV feature | Calculation |
|---|---|
| Feat_Std | Standard deviation of sampled amplitude |
| Feat_ZeroCross | Fraction of adjacent samples whose sign changes |
| Feat_MeanSlope | Mean absolute adjacent-sample difference |
| Feat_MaxSlope | Maximum absolute adjacent-sample difference |
| Feat_Autocorr | Pearson correlation of adjacent samples |
| Feat_PeakToPeak | Maximum minus minimum |

## Receiver equations

At symbol index `i`, the physical drift is `i * ppm * 1e-6 * sps`. Data sampling index is `i*sps + 5 + phase_trim + SJ + drift - freq_correction_acc`; edge sampling is half a UI earlier. Linear interpolation evaluates the waveform at these instants.

The MLP prior supplies `ml_gain * predicted_ppm * 1e-6 * sps` samples/symbol. The residual integral state accumulates `Ki * pd_vote` (limited to ±0.0005 samples/symbol); frequency compensation accumulates the sum of the prior and the residual state. The phase trim accumulates `Kp * pd_vote` and is limited to ±1.5 samples.

The phase detector is transition-gated using the sign of the equalized output. It uses raw edge amplitude with a dead zone of 0.15 and clipping to ±1. It is not a strictly binary bang-bang detector. The FFE/DFE output is `dot(w_ffe, ffe_reg) - dot(w_dfe, dfe_reg)`. The nearest PAM4 level is the LMS target. FFE step size is 0.002, DFE step size 0.001, FFE main tap at index 1 is anchored to unity, and DFE taps are clipped to ±0.5. Reported MSE is a 1,000-point moving average of squared slicer error.

## Source map and commands

| Original file | Packaged file | Purpose |
|---|---|---|
| p1 | [baseline_lms.py](../src/baseline_lms.py) | Basic PAM4, channel and 5-tap decision-directed LMS |
| P2 | [early_mlp.py](../src/early_mlp.py) | Early 4–12–1 MLP exploration, 250 training / 30 test examples |
| train dataset | [generate_dataset.py](../src/generate_dataset.py) | Synthetic labeled database |
| model | [train_mlp.py](../src/train_mlp.py) | Final 6–32–1 MLP training |
| final | [receiver.py](../src/receiver.py) | Integrated ML / EQ / residual CDR and parameter sweep |
| — | [verify.py](../src/verify.py) | Added verification and CSV export |

After installing dependencies, the optional commands below are run from the project directory. Dataset generation and training overwrite the included data and model files; use a separate copy if preserving original weights. The original sweep uses 5 ML gains × 4 Kp values × 4 Ki values for a single +20 ppm condition and seed 9487. It ranks cases using a custom score based on residual drift, slicer MSE and loop states; this is not a multi-channel validation.

```bash
python src/baseline_lms.py
python src/early_mlp.py
python src/generate_dataset.py
python src/train_mlp.py
python src/receiver.py
```

## Packaging changes and provenance

The five original scripts were renamed to `.py`. Paths were adapted to the project folders. The original object-array normalization NPY was **not loaded or redistributed**; numeric normalization parameters were recalculated from the supplied CSV using the original training formula and stored as a non-pickle NPZ. Original four numeric weight/bias files and CSV were retained byte-for-byte. The early MLP plot color was changed from invalid `darkteal` to `teal`. Receiver plot labels were made more precise. No change was made to the receiver update equations or trained weights.

The historical figures come from the original 23-slide presentation and its 14-page revised report; they are not all reproducible with the remaining five source files. The new verification script was run on the packaged version for four representative cases and training-set fit. No full 80-case sweep, retraining or independent dataset validation was performed in this packaging pass. No claim of industry compliance or physical link sign-off is made.
