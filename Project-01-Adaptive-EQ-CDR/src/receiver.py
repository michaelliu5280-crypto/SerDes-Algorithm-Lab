import numpy as np
import matplotlib.pyplot as plt
import os

from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = PROJECT_ROOT / "models"
DATA_DIR = PROJECT_ROOT / "datasets"


# ============================================================
#  Deployed 32-Core Ironclad Brain
# ============================================================
class DeployedIroncladBrain:
    def __init__(self):
        required_files = [
            "ironclad_brain_W1.npy",
            "ironclad_brain_b1.npy",
            "ironclad_brain_W2.npy",
            "ironclad_brain_b2.npy",
            "normalization_params.npz",
        ]

        for f in required_files:
            if not (MODEL_DIR / f).is_file():
                raise FileNotFoundError(
                    f"找不到 {f}。請確認權重檔案和此程式放在同一個資料夾。"
                )

        self.W1 = np.load(MODEL_DIR / "ironclad_brain_W1.npy", allow_pickle=False)
        self.b1 = np.load(MODEL_DIR / "ironclad_brain_b1.npy", allow_pickle=False)
        self.W2 = np.load(MODEL_DIR / "ironclad_brain_W2.npy", allow_pickle=False)
        self.b2 = np.load(MODEL_DIR / "ironclad_brain_b2.npy", allow_pickle=False)

    def relu(self, x):
        return np.maximum(0, x)

    def predict_ppm(self, X_norm):
        hidden = self.relu(np.dot(X_norm, self.W1) + self.b1)
        out = np.dot(hidden, self.W2) + self.b2
        return out[0, 0]


# ============================================================
#  Safe interpolation
# ============================================================
def safe_interp(t, time_axis, signal):
    if t <= time_axis[0]:
        return signal[0]
    if t >= time_axis[-1]:
        return signal[-1]
    return np.interp(t, time_axis, signal)


# ============================================================
#  Blind feature extraction
# ============================================================
def extract_blind_features(y_f):
    y_f = np.array(y_f)

    f_std = np.std(y_f)
    f_zc = np.mean(np.diff(np.sign(y_f)) != 0)
    f_slope = np.mean(np.abs(np.diff(y_f)))
    f_max_slope = np.max(np.abs(np.diff(y_f)))
    f_p2p = np.max(y_f) - np.min(y_f)

    if len(y_f) > 2 and np.std(y_f[:-1]) > 1e-12 and np.std(y_f[1:]) > 1e-12:
        f_ac = np.corrcoef(y_f[:-1], y_f[1:])[0, 1]
    else:
        f_ac = 0.0

    return np.array([[f_std, f_zc, f_slope, f_max_slope, f_ac, f_p2p]])


# ============================================================
#  One simulation case
# ============================================================
def run_one_case(
    ml_gain=1.05,
    kp_bb=0.012,
    ki_bb=2e-7,
    target_ppm=20,
    N=75000,
    sps=10,
    seed=9487,
    plot=False,
):
    np.random.seed(seed)

    # ------------------------------------------------------------
    # Basic settings
    # ------------------------------------------------------------
    ml_inference_point = 2000

    # ------------------------------------------------------------
    # Channel model: ISI + noise
    # ------------------------------------------------------------
    h_base = np.array([1.0, 0.75, 0.45, 0.25, 0.1])
    h = h_base / np.sum(np.abs(h_base))

    tx_symbols = np.array([-3, -1, 1, 3])[np.random.randint(0, 4, N)]
    tx_upsampled = np.repeat(tx_symbols, sps)

    rx_signal_discrete = np.convolve(tx_upsampled, h, mode="same")
    rx_signal_discrete += 0.02 * np.random.randn(len(rx_signal_discrete))

    time_axis_discrete = np.arange(len(rx_signal_discrete))

    # ------------------------------------------------------------
    # FFE / DFE equalizer
    # ------------------------------------------------------------
    ffe_taps = 5
    dfe_taps = 3

    w_ffe = np.zeros(ffe_taps)
    w_ffe[1] = 1.0

    w_dfe = np.zeros(dfe_taps)

    ffe_reg = np.zeros(ffe_taps)
    dfe_reg = np.zeros(dfe_taps)

    mu_ffe = 0.002
    mu_dfe = 0.001

    target_levels = np.array([-3, -1, 1, 3])

    # ------------------------------------------------------------
    # CDR states
    # ------------------------------------------------------------
    active_kp = 0.0
    active_ki = 0.0

    phase_trim = 0.0
    freq_correction_acc = 0.0

    brain_freq_base = 0.0
    ki_accumulator = 0.0

    d_prev_sign = 0.0

    # ------------------------------------------------------------
    # ML normalization
    # ------------------------------------------------------------
    with np.load(MODEL_DIR / "normalization_params.npz", allow_pickle=False) as norm_params:
        X_mean = norm_params["X_mean"]
        X_std = norm_params["X_std"]
        Y_mean = float(norm_params["Y_mean"])
        Y_std = float(norm_params["Y_std"])

    brain = DeployedIroncladBrain()

    # ------------------------------------------------------------
    # Buffers
    # ------------------------------------------------------------
    y_features_collector = []

    out_signals = []
    mse_history = []

    effective_phase_history = []
    phase_trim_history = []
    drift_history = []
    freq_corr_history = []
    residual_phase_history = []
    pd_vote_history = []
    ki_history = []

    predicted_ppm_record = None
    brain_freq_base_record = None

    # ============================================================
    # Main loop
    # ============================================================
    for i in range(1, N):

        # --------------------------------------------------------
        # Physical impairments
        # --------------------------------------------------------
        ppm_drift = i * (target_ppm / 1e6) * sps
        large_sj = 1.2 * np.sin(i * 0.012)

        # --------------------------------------------------------
        # Core sampling phase model
        #
        # phase_trim          : short-term phase / jitter tracking
        # ppm_drift           : physical long-term frequency drift
        # freq_correction_acc : ML + residual CDR compensation
        # --------------------------------------------------------
        effective_phase = 5.0 + phase_trim + large_sj + ppm_drift - freq_correction_acc

        exact_data_t = i * sps + effective_phase
        exact_edge_t = exact_data_t - (sps / 2.0)

        # --------------------------------------------------------
        # Local interpolation
        # --------------------------------------------------------
        t_center = int(np.clip(exact_data_t, 0, len(rx_signal_discrete) - 1))
        t_start = max(0, t_center - 80)
        t_end = min(len(rx_signal_discrete), t_center + 80)

        local_time = time_axis_discrete[t_start:t_end]
        local_sig = rx_signal_discrete[t_start:t_end]

        if len(local_time) < 2:
            continue

        y_raw_data = safe_interp(exact_data_t, local_time, local_sig)
        y_raw_edge = safe_interp(exact_edge_t, local_time, local_sig)

        # --------------------------------------------------------
        # ML blind feature collection and inference
        # --------------------------------------------------------
        if i < ml_inference_point:
            y_features_collector.append(y_raw_data)

        elif i == ml_inference_point:
            raw_vector = extract_blind_features(y_features_collector)
            norm_vector = (raw_vector - X_mean) / (X_std + 1e-12)

            predicted_ppm = brain.predict_ppm(norm_vector) * Y_std + Y_mean
            predicted_ppm_record = predicted_ppm

            # ML provides the main frequency prior.
            brain_freq_base = ml_gain * (predicted_ppm / 1e6) * sps
            brain_freq_base_record = brain_freq_base

            ki_accumulator = 0.0

            # Unlock residual CDR immediately after ML inference.
            active_kp = kp_bb
            active_ki = ki_bb

        # --------------------------------------------------------
        # FFE / DFE equalizer
        # --------------------------------------------------------
        ffe_reg = np.roll(ffe_reg, 1)
        ffe_reg[0] = y_raw_data

        y_eq = np.dot(w_ffe, ffe_reg) - np.dot(w_dfe, dfe_reg)

        ideal = target_levels[np.argmin(np.abs(target_levels - y_eq))]
        err = ideal - y_eq

        if i > 10 and i >= ml_inference_point:
            w_ffe += mu_ffe * err * ffe_reg
            w_dfe -= mu_dfe * err * dfe_reg

            # Main tap anchor
            w_ffe[1] = 1.0

            # Avoid unstable DFE feedback
            w_dfe = np.clip(w_dfe, -0.5, 0.5)

        dfe_reg = np.roll(dfe_reg, 1)
        dfe_reg[0] = ideal

        # --------------------------------------------------------
        # Dead-Zone Linear Phase Detector
        # --------------------------------------------------------
        d_curr_sign = np.sign(y_eq)

        if d_curr_sign != d_prev_sign:
            if np.abs(y_raw_edge) < 0.15:
                pd_vote = 0.0
            else:
                pd_vote = np.clip(y_raw_edge, -1.0, 1.0)
        else:
            pd_vote = 0.0

        # --------------------------------------------------------
        # Residual second-order CDR update
        # --------------------------------------------------------
        if i > 10:
            # Ki only corrects residual PPM after ML compensation.
            ki_accumulator += active_ki * pd_vote
            ki_accumulator = np.clip(ki_accumulator, -0.0005, 0.0005)

            if i >= ml_inference_point:
                total_freq_loop = brain_freq_base + ki_accumulator
            else:
                total_freq_loop = 0.0

            # Frequency compensation must update every symbol.
            freq_correction_acc += total_freq_loop

            # Kp path handles phase offset and jitter.
            phase_trim += active_kp * pd_vote
            phase_trim = np.clip(phase_trim, -1.5, 1.5)

        d_prev_sign = d_curr_sign

        # --------------------------------------------------------
        # Record histories
        # --------------------------------------------------------
        residual_phase = ppm_drift - freq_correction_acc

        out_signals.append(y_eq)
        mse_history.append(err ** 2)

        effective_phase_history.append(effective_phase)
        phase_trim_history.append(phase_trim)
        drift_history.append(ppm_drift)
        freq_corr_history.append(freq_correction_acc)
        residual_phase_history.append(residual_phase)
        pd_vote_history.append(pd_vote)
        ki_history.append(ki_accumulator)

    # ============================================================
    # Convert to arrays
    # ============================================================
    out_signals = np.array(out_signals)
    mse_history = np.array(mse_history)

    effective_phase_history = np.array(effective_phase_history)
    phase_trim_history = np.array(phase_trim_history)
    drift_history = np.array(drift_history)
    freq_corr_history = np.array(freq_corr_history)
    residual_phase_history = np.array(residual_phase_history)
    pd_vote_history = np.array(pd_vote_history)
    ki_history = np.array(ki_history)

    # ============================================================
    # MSE smoothing
    # ============================================================
    smooth_len = 1000
    if len(mse_history) > smooth_len:
        mse_smooth = np.convolve(
            mse_history,
            np.ones(smooth_len) / smooth_len,
            mode="valid"
        )
        mse_smooth_db = 10 * np.log10(mse_smooth + 1e-12)
    else:
        mse_smooth_db = 10 * np.log10(mse_history + 1e-12)

    # ============================================================
    # Metrics
    # ============================================================
    after_ml_start = min(ml_inference_point, len(residual_phase_history) - 1)

    final_residual = residual_phase_history[-1]
    max_abs_residual_after_ml = np.max(np.abs(residual_phase_history[after_ml_start:]))

    final_mse_db = mse_smooth_db[-1]
    max_mse_db_after_ml = np.max(mse_smooth_db[after_ml_start:]) if len(mse_smooth_db) > after_ml_start else np.max(mse_smooth_db)
    min_mse_db_after_ml = np.min(mse_smooth_db[after_ml_start:]) if len(mse_smooth_db) > after_ml_start else np.min(mse_smooth_db)

    phase_trim_hit_wall_ratio = np.mean(np.abs(phase_trim_history) > 1.45)
    phase_trim_rms_after_ml = np.sqrt(np.mean(phase_trim_history[after_ml_start:] ** 2))

    ki_rms_after_ml = np.sqrt(np.mean(ki_history[after_ml_start:] ** 2))

    # ------------------------------------------------------------
    # Scoring:
    # lower is better.
    #
    # final residual small
    # max residual small
    # final MSE below -30 dB
    # phase trim should not hit wall
    # phase trim RMS should be moderate
    # ------------------------------------------------------------
    score = (
        2.0 * abs(final_residual)
        + 0.5 * max_abs_residual_after_ml
        + 0.25 * max(0.0, final_mse_db + 30.0)
        + 12.0 * phase_trim_hit_wall_ratio
        + 0.3 * phase_trim_rms_after_ml
        + 1000.0 * ki_rms_after_ml
    )

    result = {
        "ml_gain": ml_gain,
        "kp_bb": kp_bb,
        "ki_bb": ki_bb,
        "target_ppm": target_ppm,
        "predicted_ppm": predicted_ppm_record,
        "effective_predicted_ppm": None if predicted_ppm_record is None else predicted_ppm_record * ml_gain,
        "brain_freq_base": brain_freq_base_record,
        "final_drift": drift_history[-1],
        "final_compensation": freq_corr_history[-1],
        "final_residual": final_residual,
        "max_abs_residual_after_ml": max_abs_residual_after_ml,
        "final_mse_db": final_mse_db,
        "max_mse_db_after_ml": max_mse_db_after_ml,
        "min_mse_db_after_ml": min_mse_db_after_ml,
        "phase_trim_hit_wall_ratio": phase_trim_hit_wall_ratio,
        "phase_trim_rms_after_ml": phase_trim_rms_after_ml,
        "ki_rms_after_ml": ki_rms_after_ml,
        "score": score,
        "histories": {
            "out_signals": out_signals,
            "mse_smooth_db": mse_smooth_db,
            "effective_phase": effective_phase_history,
            "phase_trim": phase_trim_history,
            "drift": drift_history,
            "freq_corr": freq_corr_history,
            "residual_phase": residual_phase_history,
            "pd_vote": pd_vote_history,
            "ki": ki_history,
        },
    }

    if plot:
        plot_result(result, ml_inference_point)

    return result


# ============================================================
#  Plot selected result
# ============================================================
def plot_result(result, ml_inference_point=2000):
    h = result["histories"]

    out_signals = h["out_signals"]
    mse_smooth_db = h["mse_smooth_db"]
    drift_history = h["drift"]
    freq_corr_history = h["freq_corr"]
    residual_phase_history = h["residual_phase"]
    phase_trim_history = h["phase_trim"]
    ki_history = h["ki"]

    fig, axes = plt.subplots(2, 3, figsize=(18, 8))

    title = (
        "Improved AI-Assisted Residual 2nd-Order CDR | "
        f"ml_gain={result['ml_gain']:.3f}, "
        f"kp={result['kp_bb']:.4f}, "
        f"ki={result['ki_bb']:.1e}, "
        f"pred_ppm={result['predicted_ppm']:.3f}"
    )

    fig.suptitle(title, fontsize=14, fontweight="bold")

    # ------------------------------------------------------------
    # Eye diagram style plot
    # ------------------------------------------------------------
    ax1 = axes[0, 0]
    plot_data = out_signals[-10000:]

    for j in range(0, len(plot_data) - 2, 20):
        seg = np.repeat(plot_data[j:j + 2], 10)
        ax1.plot(seg, alpha=0.03)

    ax1.set_ylim([-5, 5])
    ax1.set_title("Eye-style Symbol Visualization")
    ax1.grid(True)

    # ------------------------------------------------------------
    # Drift vs compensation
    # ------------------------------------------------------------
    ax2 = axes[0, 1]
    ax2.plot(drift_history, label="Physical PPM Drift", linewidth=1.5)
    ax2.plot(freq_corr_history, label="CDR Frequency Compensation", linewidth=1.5)
    ax2.axvline(x=ml_inference_point, linestyle="--", label="ML Inference")
    ax2.set_title("Drift vs Compensation")
    ax2.set_xlabel("Symbol Index")
    ax2.set_ylabel("Samples")
    ax2.grid(True)
    ax2.legend()

    # ------------------------------------------------------------
    # Residual drift
    # ------------------------------------------------------------
    ax3 = axes[0, 2]
    ax3.plot(residual_phase_history, linewidth=1.5)
    ax3.axhline(y=0.0, linestyle="--")
    ax3.axvline(x=ml_inference_point, linestyle="--")
    ax3.set_title("Residual Drift: ppm_drift - compensation")
    ax3.set_xlabel("Symbol Index")
    ax3.set_ylabel("Samples")
    ax3.grid(True)

    # ------------------------------------------------------------
    # Phase trim
    # ------------------------------------------------------------
    ax4 = axes[1, 0]
    ax4.plot(phase_trim_history, linewidth=1.5)
    ax4.axhline(y=0.0, linestyle="--")
    ax4.axhline(y=1.5, linestyle=":")
    ax4.axhline(y=-1.5, linestyle=":")
    ax4.axvline(x=ml_inference_point, linestyle="--")
    ax4.set_title("Short-Term Phase Trim")
    ax4.set_xlabel("Symbol Index")
    ax4.set_ylabel("Samples")
    ax4.grid(True)

    # ------------------------------------------------------------
    # KI accumulator
    # ------------------------------------------------------------
    ax5 = axes[1, 1]
    ax5.plot(ki_history, linewidth=1.5)
    ax5.axhline(y=0.0, linestyle="--")
    ax5.axvline(x=ml_inference_point, linestyle="--")
    ax5.set_title("Residual KI Accumulator")
    ax5.set_xlabel("Symbol Index")
    ax5.grid(True)

    # ------------------------------------------------------------
    # MSE
    # ------------------------------------------------------------
    ax6 = axes[1, 2]
    ax6.plot(mse_smooth_db, linewidth=1.5)
    ax6.axvline(x=ml_inference_point, linestyle="--")
    ax6.set_title("Decision-directed Slicer MSE")
    ax6.set_xlabel("Symbol Index")
    ax6.set_ylabel("MSE dB")
    ax6.grid(True)

    plt.tight_layout()
    plt.show()


# ============================================================
#  Sweep parameters and plot best case
# ============================================================
def sweep_and_plot_best():
    # ------------------------------------------------------------
    # Sweep range:
    # 上一版最佳是 ml_gain=1.05, ki=2e-7。
    # 這次增加 kp sweep，用來降低 phase_trim 撞邊風險。
    # ------------------------------------------------------------
    ml_gain_list = [1.00, 1.03, 1.05, 1.07, 1.10]
    kp_list = [0.008, 0.010, 0.012, 0.015]
    ki_list = [0.0, 1e-7, 2e-7, 5e-7]

    results = []

    print("====================================================")
    print("Start parameter sweep")
    print("====================================================")

    for ml_gain in ml_gain_list:
        for kp_bb in kp_list:
            for ki_bb in ki_list:
                result = run_one_case(
                    ml_gain=ml_gain,
                    kp_bb=kp_bb,
                    ki_bb=ki_bb,
                    target_ppm=20,
                    N=75000,
                    sps=10,
                    seed=9487,
                    plot=False,
                )

                results.append(result)

                print(
                    f"ml_gain={ml_gain:.2f}, "
                    f"kp={kp_bb:.4f}, "
                    f"ki={ki_bb:.1e}, "
                    f"pred_ppm={result['predicted_ppm']:.3f}, "
                    f"eff_ppm={result['effective_predicted_ppm']:.3f}, "
                    f"final_res={result['final_residual']:.3f}, "
                    f"max_abs_res={result['max_abs_residual_after_ml']:.3f}, "
                    f"final_MSE={result['final_mse_db']:.2f} dB, "
                    f"phase_wall={result['phase_trim_hit_wall_ratio']:.3f}, "
                    f"phase_rms={result['phase_trim_rms_after_ml']:.3f}, "
                    f"score={result['score']:.3f}"
                )

    best = min(results, key=lambda r: r["score"])

    print("\n================ BEST RESULT ================")
    print(f"Best ml_gain              : {best['ml_gain']:.3f}")
    print(f"Best kp_bb                : {best['kp_bb']:.6f}")
    print(f"Best ki_bb                : {best['ki_bb']:.1e}")
    print(f"Target PPM                : {best['target_ppm']:.6f}")
    print(f"Predicted PPM             : {best['predicted_ppm']:.6f}")
    print(f"Effective predicted PPM   : {best['effective_predicted_ppm']:.6f}")
    print(f"Final physical drift      : {best['final_drift']:.6f} samples")
    print(f"Final compensation        : {best['final_compensation']:.6f} samples")
    print(f"Final residual            : {best['final_residual']:.6f} samples")
    print(f"Max abs residual after ML : {best['max_abs_residual_after_ml']:.6f} samples")
    print(f"Final MSE                 : {best['final_mse_db']:.3f} dB")
    print(f"Max MSE after ML          : {best['max_mse_db_after_ml']:.3f} dB")
    print(f"Min MSE after ML          : {best['min_mse_db_after_ml']:.3f} dB")
    print(f"Phase trim wall ratio     : {best['phase_trim_hit_wall_ratio']:.6f}")
    print(f"Phase trim RMS after ML   : {best['phase_trim_rms_after_ml']:.6f}")
    print(f"KI RMS after ML           : {best['ki_rms_after_ml']:.10f}")
    print(f"Score                     : {best['score']:.6f}")
    print("=============================================\n")

    plot_result(best, ml_inference_point=2000)

    return best, results


# ============================================================
#  Run
# ============================================================
if __name__ == "__main__":
    best, results = sweep_and_plot_best()