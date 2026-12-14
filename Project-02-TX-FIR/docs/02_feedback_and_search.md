# 02 — RX Feedback and Robust Search

Source: historical development report, pp. 26–37; final controller checked against `src/goal.py`. Historical comparison plots are retained independently of the reproduced final sweep.

## 1. RX-directed link training

The controller compares quality for three candidate commands (DEC, HOLD, INC) and sends a command to the transmitter to adjust the raw coefficient code. The TX applies the code and swing-normalizes the FIR. The final simulation evaluates all three trial candidates using the same known training sequence. The RX MSE tap is conceptually before RX EQ; actual training signaling, channel latency and concurrent adaptation loops are not modeled. The historical no-noise feedback example reaches code 20 from code 32 after 12 moves and a HOLD.

![feedback commands](../figures/historical/40_feedback_commands.png)

![feedback search path](../figures/historical/41_feedback_search_path.png)

![feedback convergence](../figures/historical/42_feedback_convergence.png)

![no measurement noise](../figures/historical/43_no_measurement_noise.png)

## 2. Noisy feedback and early HOLD

The final model adds independent Gaussian uncertainty to the scalar true MSE then clips negative measurements to zero. The standard deviation is in MSE units, not an electrical noise amplitude. Single-measurement decisions can select the wrong direction or stop early. A historical sigma = 0.01 run ends at code 27 instead of grid code 20; the MSE ratio is about 1.65.

![noisy feedback](../figures/historical/44_noisy_feedback.png)

## 3. Averaging and threshold selection

The controller averages eight measurements per candidate and compares improvements against a fixed threshold of 0.001. If neither DEC nor INC improves on HOLD by more than the threshold, the phase ends. Otherwise, the direction with the larger improvement is applied (INC wins a tie). Commands saturate at the codebook boundaries. Averaging reduces the variance of independent, unclipped noise measurements; zero clipping can bias the estimate. A threshold can avoid small noise-driven moves but can also prevent convergence to the exact optimum, even with no noise.

Historical examples at sigma = 0.01 and threshold 0.001:

| Averaging count | Final code | Grid code | Code error | Approx. MSE ratio | Rounds |
|---:|---:|---:|---:|---:|---:|
| 1 | 31 | 20 | 11 | 2.89 | 2 |
| 8 | 23 | 20 | 3 | 1.094 | 10 |
| 16 | 21 | 20 | 1 | 1.007 | 12 |

These are illustrative individual runs, not the final seven-channel statistics. Historical sweeps compare 1, 4, 8 and 16 measurements. More averaging improves reliability in the reported tests but increases measurement cost. The report considers sigma-scaled and variance-aware thresholds; it ultimately retains a fixed threshold because of early HOLD and unstable small-sample variance estimates. No separate executable implementation for these alternatives was provided.

![average 1](../figures/historical/45_average_1.png)

![average 8](../figures/historical/46_average_8.png)

![average 16](../figures/historical/47_average_16.png)

![averaging convergence](../figures/historical/48_averaging_convergence.png)

![averaging search paths](../figures/historical/49_averaging_search_paths.png)

![averaging success](../figures/historical/50_averaging_success.png)

![averaging mse ratio](../figures/historical/51_averaging_mse_ratio.png)

![averaging measurement cost](../figures/historical/52_averaging_measurement_cost.png)

## 4. Coarse-to-fine search

The final algorithm starts at the raw code nearest zero. Coarse steps of four codes continue until HOLD or 20 rounds; fine steps of one code continue until HOLD or 100 rounds. Larger steps can increase candidate MSE differences relative to measurement uncertainty, while fine steps recover local resolution. The grid reference is not used to guide the search.

```text
code = closest_code_to_zero
for (step, max_rounds) in [(4, 20), (1, 100)]:
    repeat up to max_rounds:
        measure mean MSE for DEC, HOLD, INC (8 draws each)
        choose best improvement above 0.001, otherwise HOLD
        if HOLD: break
        code = clipped code after command
return code
```

The original comparison against a one-code baseline shows roughly 12 → 5 mean training rounds at zero metric noise and roughly 288 → 120 nominal measurements. At sigma 0.01, the plot shows success improving from about 12% to 91%; at sigma 0.02, cost is approximately equal and success still favors coarse-to-fine. These values are read approximately from historical plots rather than recomputed baseline values. The original comparison implementation is not included in the source ZIP. The final controller's seven-channel sweep is separately reproduced in the next document.

![coarse to fine path](../figures/historical/53_coarse_to_fine_path.png)

![coarse to fine cost](../figures/historical/54_coarse_to_fine_cost.png)

![coarse to fine rounds](../figures/historical/55_coarse_to_fine_rounds.png)

![coarse to fine mse ratio](../figures/historical/56_coarse_to_fine_mse_ratio.png)

![coarse to fine success](../figures/historical/57_coarse_to_fine_success.png)

## 5. What the metrics mean

Success means a final code within one of the exhaustive grid optimum. MSE ratio means final true MSE divided by grid-best true MSE, calculated per trial and then averaged. It is not the ratio of coefficient values. Nominal measurement cost is rounds × 8 × 3; it counts the three candidate measurements even when boundary clipping yields duplicate codes. The simulator additionally computes true MSE for history and reference scoring; those offline operations are not counted in the controller cost. A short run can mean premature HOLD rather than faster successful training.
