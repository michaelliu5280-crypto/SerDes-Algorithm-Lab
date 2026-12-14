# 02 — DFE, error propagation and architecture allocation

[Project overview](../README.md)

## Phase 4 — Standalone DFE and error propagation

With normalized cursor c[0]=1 and correct past decisions, use

$$y[n]=x[n]-\sum_{j=1}^3 b_j\hat d[n-j],\qquad b_j\approx c[+j].$$

Historical oracle coefficients [0.37144,0.15505,0.08568] canceled dominant postcursor terms. Residual normalized ISI energy 0.008038 versus 0.177389 (22.07× reduction). DFE subtraction does not linearly filter input noise when past decisions are correct; decision errors instead cause nonlinear disturbances. Actual decision feedback (with oracle taps) yielded 152/117,900 errors, with a **maximum** observed natural consecutive burst of 2, not a typical burst length. Evidence: [oracle dfe taps](../figures/historical/039_oracle_dfe_taps.png) · [oracle dfe energy](../figures/historical/040_oracle_dfe_energy.png) · [standalone dfe results](../figures/historical/041_standalone_dfe_results.png).

### Distinguish direct contamination from recursive propagation

Force a decision perturbation Δd=+2 at one symbol. Direct effects on the next three output samples are −2b₁, −2b₂, −2b₃ = −0.74289, −0.31009, −0.17136. If none crosses a slicer boundary, there are no secondary errors. In a separate deliberately selected vulnerable sequence, one secondary decision differed at +1 UI and the disturbance lasted through +4 UI: this demonstrates recursive propagation, not merely finite feedback memory.

![forced feedback disturbance](../figures/historical/042_forced_feedback_disturbance.png)

![recursive propagation](../figures/historical/043_recursive_propagation.png)

For supervised adaptation, y=x−bᵀd_past and e=d−y, so b←b−μe d_past. The historical training switched μ=0.001 to 0.0002 at 5k UI, trained to 20k, then used DD with small updates. The standalone adaptive DD experiment observed 12/50k errors, max burst 1. Evidence: [adaptive dfe training](../figures/historical/045_adaptive_dfe_training.png) · [adaptive dfe dd](../figures/historical/046_adaptive_dfe_dd.png).

## Phase 5 — FFE-to-DFE handoff

After FFE, effective cursor response g[k]=Σwᵢc[k−i]. DFE must learn **residual** postcursors of g, not reuse standalone c. Historical main-normalized aggressive FFE changed the first three feedback targets to [0.03949,−0.02076,0.01499]. ISI energy changed 0.177389→0.004605; postcursor cancellation workload was reduced. Evidence: [ffe dfe handoff](../figures/historical/047_ffe_dfe_handoff.png).

| Historical architecture | Shape penalty dB | Residual ISI | DFE L1 | Observed SER | Worst eye |
|---|---:|---:|---:|---:|---:|
| Aggressive 3-tap FFE | 0.461 | 0.004605 | 0.075236 | 2.5446e-5 | 2.8467 |
| Mild 2-tap FFE | 0.200 | 0.037059 | 0.282881 | 1.8660e-4 | 2.7734 |

The more aggressive configuration gave 3 vs 22 observed errors, at greater FFE cost. This does not isolate DFE propagation as the sole cause: residual ISI and output scaling also differ. A 2-tap shape budget sweep (0.2, 0.3, 0.46 dB) explored intermediate trade-offs. The chosen 0.3 dB point was a project-defined compromise, not a measured silicon power/area optimum. Evidence: [ffe architecture detail](../figures/historical/048_ffe_architecture_detail.png) · [ffe architecture comparison](../figures/historical/049_ffe_architecture_comparison.png) · [noise budget sweep](../figures/historical/050_noise_budget_sweep.png).

## Final architecture — main fixed, one post tap

$$y_{FFE}[n]=x[n]+w_1x[n-1],\qquad P_{shape}=10\log_{10}(1+w_1^2).$$

$$|w_1|\le\sqrt{10^{0.3/10}-1}=0.2674309355.$$

For uncorrelated white input noise and a main-fixed FIR this is the unscaled noise-power ratio in dB. It does **not** account for interpolation-induced correlation, channel normalization, output gain division by G, DFE decision errors or analog noise. For white independent input and output gain division alone the equivalent linear factor becomes (1+w₁²)/G². No fixed-point RTL or silicon noise budget is validated.

Historical ideal-timing staged adaptation: after supervised 2-tap FFE and 3-tap DFE training, learned w₁ ≈−0.26659, penalty 0.29818 dB; 0/117,890 observed frozen validation errors. Following joint DD, w₁≈−0.26637, DFE L1≈0.17605, zero DD errors over 50k; 4.18% of DD FFE updates were clipped. These are earlier ideal-timing experiments, not the final recovered-timing run. Evidence: [bounded adaptive ffe dfe](../figures/historical/051_bounded_adaptive_ffe_dfe.png) · [joint dd decisions](../figures/historical/054_joint_dd_decisions.png) · [joint dd stability](../figures/historical/055_joint_dd_stability.png).

![joint ffe tracking](../figures/historical/052_joint_ffe_tracking.png)

![joint dfe tracking](../figures/historical/053_joint_dfe_tracking.png)

Use the final receiver workflow: acquire timing → train FFE → calibrate gain → train DFE → joint low-rate DD → freeze coefficients and validate. Acquisition and integration details are in [03](03_integrated_receiver.md). Historical results are preserved; only the final source and its explicit scenario variants are executable here.
