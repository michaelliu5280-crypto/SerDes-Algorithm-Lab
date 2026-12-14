# 02 — Receiver conditioning, calibration and CTLE

[Project overview](../README.md) · [Evidence index](../figures/README.md)

Historical development evidence, pages 17–42; isolated scripts are not supplied. The final program uses the selected operating points rather than replaying every historical sweep.

## 1. RX bandwidth changes the cursor topology

The 32 GHz RX pole follows the finite TX and lossy channel. In the historical comparison, the main cursor falls from 0.377426 to 0.335926, and the normalized ISI magnitude sum (within this phase's cursor window) rises from 0.577911 to 0.773242. The -1 UI cursor rises from 0.067346 to 0.174749. The problem is not simply an increase in postcursor energy: the precursor now needs a compensation path.

| Historical RX comparison | BW bypass | 32 GHz |
|---|---:|---:|
| FFE DD limit-hit fraction | 0.029740 | 0.041560 |
| DFE tap sum | 0.079427 | 0.142675 |
| Worst adjacent-cluster eye proxy | 4.998145 | 3.480713 |

![RX BW distribution](../figures/historical/022_rx_bandwidth_distribution.png)

The existing main/post FFE cannot explicitly cancel precursor ISI, and a causal DFE uses past decisions only. Introduce a precursor tap with appropriate decision delay. The main tap remains fixed at one, while the precursor and postcursor share the same shape-noise proxy budget:

$$w_{pre}^2+w_{post}^2\leq 10^{0.3/10}-1,\quad \sqrt{w_{pre}^2+w_{post}^2}\leq 0.267431.$$

| Historical topology | Main/post | Pre/main/post |
|---|---:|---:|
| Pre tap | 0 | -0.110009 |
| Post tap | -0.267310 | -0.243655 |
| Shape penalty (dB) | 0.299739 | 0.299800 |
| Worst adjacent-cluster eye proxy | 3.482098 | 7.728735 |
| Observed errors | 0 | 0 |

![Topology comparison](../figures/historical/024_ffe_topology_distribution.png)

The >2x eye proxy improvement is obtained with essentially the same coefficient-norm budget, not extra budget. This is a tap-placement and architecture result. The 0.3 dB quantity is `10 log10(1+w_pre^2+w_post^2)`, the white uncorrelated input-noise power gain before gain normalization. It is not the full receiver noise figure or a silicon area/power measurement.

Evidence: [cursor data](../figures/historical/021_rx_bandwidth_cursors.png), [RX link comparison](../figures/historical/023_rx_bandwidth_comparison.png), [topology results](../figures/historical/025_ffe_topology_comparison.png).

## 2. VGA / AGC: amplitude conditioning

Ideal gain alone scales both signal and existing noise. The isolated demonstration scales 60% PAM4 amplitude by 1.667; its SNR proxy remains 33.4176. Gain control matters because it positions the waveform within the next stage's dynamic range, and can change the effect of downstream noise and quantization.

A historical full-link experiment compared nominal amplitude, 0.7 amplitude without AGC, and 0.7 amplitude with AGC. It fixed the nominal CDR amplitude reference to avoid hiding the gain loss; the subsequent FFE gain calibration still partially compensates the low-amplitude case. Consequently it is not a clean isolation of AGC performance. The final code uses a case-specific pre-CTLE RMS target and a finite calibration window, not a closed-loop hardware VGA. It also recalculates its cursor normalization per case.

[AGC experiment and gain values](../figures/historical/028_agc_comparison.png).

## 3. RX offset: translation versus compression

$$y[n]=x[n]+V_{os}+\eta[n],\quad \widehat V_{os}=N^{-1}\sum_n y[n].$$

This estimator assumes the training data and noise are approximately zero mean. A finite window and nonzero waveform mean can bias the estimate. Unlike RLM compression, offset translates all clusters. It creates asymmetric decision margins with fixed thresholds.

![Offset distribution](../figures/historical/029_rx_offset_distribution.png)
![Per-level SER](../figures/historical/030_rx_offset_per_level_ser.png)

The isolated +0.35 offset with noise sigma 0.35 raises SER from 0.003206 to 0.023536. The +3 cluster moves away from its lower threshold and can exhibit fewer errors; the other clusters lose margin on one side.

In a later full-link stress test, +0.70 normalized offset causes nine observed errors; the mean-based estimator yields +0.780051 and the calibrated case shows zero observed errors. Cluster centers move from `[-2.498,-0.515,1.470,3.453]` to approximately `[-3.021,-1.044,0.934,2.912]` after correction. Residual offset remains. A DC cancellation block, rather than additional DFE taps, addresses the primary impairment. The final program's +0.35 offset is in its own AFE waveform domain, not necessarily the same normalized domain as earlier tests.

Evidence: [standalone offset](../figures/historical/031_rx_offset_standalone.png), [full link](../figures/historical/032_rx_offset_full_link.png), [larger offset](../figures/historical/034_rx_offset_stress.png), [calibration comparison](../figures/historical/038_rx_offset_calibration.png), [cluster centers](../figures/historical/039_rx_offset_calibration_clusters.png).

## 4. CTLE: balance ISI compensation and noise

The one-zero/one-pole behavioral CTLE is

$$H(s)=\frac{1+s/\omega_z}{1+s/\omega_p}.$$

The code uses a bilinear transform with unity DC gain and a finite asymptotic boost. The initial historical zero/pole pair was 8/28 GHz, giving 10.88 dB asymptotic boost and about 8.26 dB reported gain at 28 GHz. The historical effective link magnitude at Nyquist changes from -16.60 to -8.34 dB in that comparison (not the full TX FIR-inclusive transfer function). Cursor magnitude sum drops from 0.691105 to 0.177797 (~74%); -1 UI cursor from 0.174749 to 0.054741. A CTLE can compensate some high-frequency loss before ADC sampling, but also shapes upstream noise.

![Workload sharing](../figures/historical/045_ctle_digital_eq_workload.png)

Initial strong CTLE reduced precursor tap magnitude 53.22%, postcursor magnitude 95.59%, and DFE tap sum 48.64%. Its historical post-CTLE/AGC noise RMS rises from about 0.020 to 0.044; this motivated a strength sweep rather than choosing maximum boost.

| Historical CTLE asymptotic boost | Zero (GHz) | Gain at 28 GHz (dB) | Noise RMS after CTLE/AGC | Worst adjacent-cluster eye proxy | DFE tap sum |
|---|---:|---:|---:|---:|---:|
| Off | — | 0 | 0.020013 | 7.737543 | 0.155758 |
| 4 dB | 17.67 | 2.469 | 0.027994 | 8.306732 | 0.070769 |
| 8 dB | 11.15 | 5.669 | 0.037460 | 7.967253 | 0.059015 |
| 11 dB | 7.89 | 8.369 | 0.044050 | 7.768387 | 0.070630 |

![CTLE noise](../figures/historical/049_ctle_noise.png)
![CTLE eye optimum](../figures/historical/052_ctle_eye_quality.png)

4 dB maximizes the historical eye proxy among the tested points, despite 8 dB having a lower DFE tap sum. Final nominal choice: 4 dB asymptotic boost and 28 GHz pole, not 4 dB gain at Nyquist. The final link uses a different AFE configuration and threshold-aware metric, so the historical 8.306732 cannot be compared directly with final normalized margin 6.169544.

Evidence: [CTLE setup](../figures/historical/042_ctle_setup.png), [Nyquist comparison](../figures/historical/043_ctle_nyquist.png), [cursor results](../figures/historical/044_ctle_cursors.png), [workload reduction](../figures/historical/047_ctle_workload_reduction.png), [receiver comparison](../figures/historical/048_ctle_receiver_comparison.png), [FFE workload](../figures/historical/050_ctle_ffe_workload.png), [DFE workload](../figures/historical/051_ctle_dfe_workload.png), [sweep table](../figures/historical/053_ctle_sweep.png).
