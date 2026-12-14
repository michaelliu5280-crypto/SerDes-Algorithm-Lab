import numpy as np
import matplotlib.pyplot as plt


# ============================================================
# Final Evaluation:
# Final RX-Feedback-Based TX FIR System under Different Channels
# ============================================================


# -----------------------------
# Final system settings
# -----------------------------
n_symbols = 3000

num_codes = 64
post_codebook = np.linspace(-0.6, 0.6, num_codes)

pre_tap = 0.0
main_tap = 1.0
sample_delay = 1

average_count = 8
decision_threshold = 0.001

coarse_step = 4
fine_step = 1

noise_sigma_list = [0.0, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08]
num_seeds = 100
max_rounds = 100


# -----------------------------
# Channel set
# -----------------------------
channel_set = {
    "weak_isi": np.array([1.0, 0.08, 0.03]),
    "mild_isi": np.array([1.0, 0.20, 0.08]),
    "medium_isi": np.array([1.0, 0.35, 0.15]),
    "strong_isi": np.array([1.0, 0.55, 0.25]),
    "long_tail": np.array([1.0, 0.30, 0.20, 0.12, 0.08]),
    "post2_dominant": np.array([1.0, 0.10, 0.55, 0.15]),
    "mixed_sign": np.array([1.0, 0.30, -0.20, 0.10])
}


# -----------------------------
# TX functions
# -----------------------------
def normalize_tap(raw_tap):
    total = np.sum(np.abs(raw_tap))
    if total == 0:
        return raw_tap
    return raw_tap / total


def tx_build_fir_from_code(code_index):
    post_tap = post_codebook[code_index]
    raw_tap = np.array([pre_tap, main_tap, post_tap])
    tx_fir = normalize_tap(raw_tap)
    return tx_fir, raw_tap, post_tap


def tx_apply_command(current_code, command, step_size=1):
    if command == "DEC":
        return max(current_code - step_size, 0)
    elif command == "INC":
        return min(current_code + step_size, num_codes - 1)
    else:
        return current_code


# -----------------------------
# RX measurement
# -----------------------------
def rx_measure_mse(training, tx_fir, channel, sample_delay):
    tx_signal = np.convolve(training, tx_fir)
    rx_signal = np.convolve(tx_signal, channel)

    rx_samples = rx_signal[sample_delay : sample_delay + len(training)]

    error = rx_samples - training
    mse = np.mean(error ** 2)

    return mse


def rx_measure_mse_noisy(training, tx_fir, channel, sample_delay, measurement_noise_sigma):
    true_mse = rx_measure_mse(training, tx_fir, channel, sample_delay)

    measured_mse = true_mse + np.random.normal(0.0, measurement_noise_sigma)

    if measured_mse < 0:
        measured_mse = 0.0

    return measured_mse, true_mse


def rx_measure_mse_noisy_average(
    training,
    tx_fir,
    channel,
    sample_delay,
    measurement_noise_sigma,
    average_count
):
    measured_list = []

    for _ in range(average_count):
        measured_mse, true_mse = rx_measure_mse_noisy(
            training,
            tx_fir,
            channel,
            sample_delay,
            measurement_noise_sigma
        )
        measured_list.append(measured_mse)

    avg_measured_mse = np.mean(measured_list)

    return avg_measured_mse


# -----------------------------
# RX feedback decision
# -----------------------------
def rx_training_controller_fixed(
    training,
    channel,
    current_code,
    measurement_noise_sigma,
    average_count,
    decision_threshold,
    step_size=1
):
    candidate_commands = ["DEC", "HOLD", "INC"]
    results = {}

    for cmd in candidate_commands:
        candidate_code = tx_apply_command(current_code, cmd, step_size=step_size)
        tx_fir, raw_tap, post_tap = tx_build_fir_from_code(candidate_code)

        avg_measured_mse = rx_measure_mse_noisy_average(
            training,
            tx_fir,
            channel,
            sample_delay,
            measurement_noise_sigma,
            average_count
        )

        results[cmd] = {
            "candidate_code": candidate_code,
            "post_tap": post_tap,
            "avg_measured_mse": avg_measured_mse
        }

    avg_current = results["HOLD"]["avg_measured_mse"]
    avg_dec = results["DEC"]["avg_measured_mse"]
    avg_inc = results["INC"]["avg_measured_mse"]

    dec_improvement = avg_current - avg_dec
    inc_improvement = avg_current - avg_inc

    if dec_improvement > decision_threshold or inc_improvement > decision_threshold:
        if dec_improvement > inc_improvement:
            command = "DEC"
        else:
            command = "INC"
    else:
        command = "HOLD"

    return command


# -----------------------------
# Final system: coarse-to-fine feedback loop
# -----------------------------
def final_tx_fir_feedback_system(
    training,
    channel,
    measurement_noise_sigma,
    average_count,
    decision_threshold,
    coarse_step=4,
    fine_step=1,
    max_coarse_rounds=20,
    max_fine_rounds=100
):
    current_code = np.argmin(np.abs(post_codebook - 0.0))
    history = []
    global_round = 0

    # Coarse phase
    for _ in range(max_coarse_rounds):
        current_tx_fir, current_raw_tap, current_post = tx_build_fir_from_code(current_code)
        current_true_mse = rx_measure_mse(training, current_tx_fir, channel, sample_delay)

        command = rx_training_controller_fixed(
            training,
            channel,
            current_code,
            measurement_noise_sigma,
            average_count,
            decision_threshold,
            step_size=coarse_step
        )

        next_code = tx_apply_command(current_code, command, step_size=coarse_step)

        history.append({
            "round": global_round,
            "phase": "coarse",
            "step_size": coarse_step,
            "current_code": current_code,
            "current_post": current_post,
            "current_true_mse": current_true_mse,
            "command": command,
            "next_code": next_code
        })

        global_round += 1

        if command == "HOLD":
            break

        current_code = next_code

    # Fine phase
    for _ in range(max_fine_rounds):
        current_tx_fir, current_raw_tap, current_post = tx_build_fir_from_code(current_code)
        current_true_mse = rx_measure_mse(training, current_tx_fir, channel, sample_delay)

        command = rx_training_controller_fixed(
            training,
            channel,
            current_code,
            measurement_noise_sigma,
            average_count,
            decision_threshold,
            step_size=fine_step
        )

        next_code = tx_apply_command(current_code, command, step_size=fine_step)

        history.append({
            "round": global_round,
            "phase": "fine",
            "step_size": fine_step,
            "current_code": current_code,
            "current_post": current_post,
            "current_true_mse": current_true_mse,
            "command": command,
            "next_code": next_code
        })

        global_round += 1

        if command == "HOLD":
            break

        current_code = next_code

    final_tx_fir, final_raw_tap, final_post = tx_build_fir_from_code(current_code)
    final_true_mse = rx_measure_mse(training, final_tx_fir, channel, sample_delay)

    return {
        "final_code": current_code,
        "final_post": final_post,
        "final_tx_fir": final_tx_fir,
        "final_raw_tap": final_raw_tap,
        "final_true_mse": final_true_mse,
        "history": history
    }


# -----------------------------
# Grid-search reference
# -----------------------------
def grid_search_reference(training, channel):
    best_code = None
    best_mse = None
    best_post = None
    best_tx_fir = None
    all_mse = []

    for code in range(num_codes):
        tx_fir, raw_tap, post_tap = tx_build_fir_from_code(code)
        mse = rx_measure_mse(training, tx_fir, channel, sample_delay)

        all_mse.append(mse)

        if best_mse is None or mse < best_mse:
            best_mse = mse
            best_code = code
            best_post = post_tap
            best_tx_fir = tx_fir

    return {
        "best_code": best_code,
        "best_post": best_post,
        "best_mse": best_mse,
        "best_tx_fir": best_tx_fir,
        "all_mse": np.array(all_mse)
    }


# -----------------------------
# Run final channel evaluation
# -----------------------------
summary_results = {}

for channel_name, channel in channel_set.items():
    summary_results[channel_name] = {}

    for sigma in noise_sigma_list:
        success_list = []
        mse_ratio_list = []
        code_error_list = []
        rounds_list = []
        measurement_cost_list = []
        final_post_list = []
        grid_post_list = []
        final_mse_list = []
        grid_mse_list = []

        for seed in range(num_seeds):
            np.random.seed(seed)

            training = np.random.choice([-1.0, 1.0], size=n_symbols)
            grid_ref = grid_search_reference(training, channel)

            result = final_tx_fir_feedback_system(
                training,
                channel,
                measurement_noise_sigma=sigma,
                average_count=average_count,
                decision_threshold=decision_threshold,
                coarse_step=coarse_step,
                fine_step=fine_step,
                max_coarse_rounds=20,
                max_fine_rounds=max_rounds
            )

            final_code = result["final_code"]
            final_mse = result["final_true_mse"]
            grid_best_code = grid_ref["best_code"]
            grid_best_mse = grid_ref["best_mse"]

            code_error = abs(final_code - grid_best_code)
            mse_ratio = final_mse / grid_best_mse
            rounds = len(result["history"])
            measurement_cost = rounds * average_count * 3

            success = 1 if code_error <= 1 else 0

            success_list.append(success)
            mse_ratio_list.append(mse_ratio)
            code_error_list.append(code_error)
            rounds_list.append(rounds)
            measurement_cost_list.append(measurement_cost)
            final_post_list.append(result["final_post"])
            grid_post_list.append(grid_ref["best_post"])
            final_mse_list.append(final_mse)
            grid_mse_list.append(grid_best_mse)

        summary_results[channel_name][sigma] = {
            "success_rate": np.mean(success_list),
            "avg_mse_ratio": np.mean(mse_ratio_list),
            "avg_code_error": np.mean(code_error_list),
            "avg_rounds": np.mean(rounds_list),
            "avg_measurement_cost": np.mean(measurement_cost_list),
            "avg_final_post": np.mean(final_post_list),
            "avg_grid_post": np.mean(grid_post_list),
            "avg_final_mse": np.mean(final_mse_list),
            "avg_grid_mse": np.mean(grid_mse_list)
        }


# -----------------------------
# Print summary table
# -----------------------------
print("============================================================")
print("Final System Evaluation under Different Channels")
print("============================================================")
print("System settings:")
print("TX FIR = main + post1")
print("tap quantization = 6-bit")
print("swing constraint = normalization")
print("average_count =", average_count)
print("decision_threshold =", decision_threshold)
print("coarse_to_fine =", coarse_step, "->", fine_step)
print("num_seeds =", num_seeds)
print("success definition: abs(final_code - grid_best_code) <= 1")
print()

for channel_name in channel_set.keys():
    print("============================================================")
    print("Channel:", channel_name)
    print("Channel response:", channel_set[channel_name])
    print("============================================================")
    print("Sigma  | SuccessRate | AvgMSERatio | AvgCodeErr | AvgRounds | AvgMeasCost | AvgFinalPost | AvgGridPost | AvgFinalMSE | AvgGridMSE")

    for sigma in noise_sigma_list:
        r = summary_results[channel_name][sigma]

        print(
            f"{sigma:6.3f} | "
            f"{r['success_rate']:11.3f} | "
            f"{r['avg_mse_ratio']:11.4f} | "
            f"{r['avg_code_error']:10.3f} | "
            f"{r['avg_rounds']:9.3f} | "
            f"{r['avg_measurement_cost']:11.3f} | "
            f"{r['avg_final_post']:12.4f} | "
            f"{r['avg_grid_post']:11.4f} | "
            f"{r['avg_final_mse']:11.6f} | "
            f"{r['avg_grid_mse']:10.6f}"
        )

    print()


# -----------------------------
# Figure 1:
# Success rate across channels
# -----------------------------
plt.figure(figsize=(11, 5))

target_sigma = 0.01
channel_names = list(channel_set.keys())

success_values = [
    summary_results[ch][target_sigma]["success_rate"]
    for ch in channel_names
]

plt.bar(channel_names, success_values)
plt.xticks(rotation=30)
plt.ylabel("Success rate")
plt.title(f"Final System Success Rate across Channels, sigma = {target_sigma}")
plt.grid(True, axis="y")
plt.tight_layout()
plt.show()


# -----------------------------
# Figure 2:
# MSE ratio across channels
# -----------------------------
plt.figure(figsize=(11, 5))

mse_ratio_values = [
    summary_results[ch][target_sigma]["avg_mse_ratio"]
    for ch in channel_names
]

plt.bar(channel_names, mse_ratio_values)
plt.xticks(rotation=30)
plt.ylabel("Average MSE ratio")
plt.title(f"Final System MSE Ratio across Channels, sigma = {target_sigma}")
plt.grid(True, axis="y")
plt.tight_layout()
plt.show()


# -----------------------------
# Figure 3:
# Measurement cost across channels
# -----------------------------
plt.figure(figsize=(11, 5))

cost_values = [
    summary_results[ch][target_sigma]["avg_measurement_cost"]
    for ch in channel_names
]

plt.bar(channel_names, cost_values)
plt.xticks(rotation=30)
plt.ylabel("Average measurement cost")
plt.title(f"Final System Measurement Cost across Channels, sigma = {target_sigma}")
plt.grid(True, axis="y")
plt.tight_layout()
plt.show()


# -----------------------------
# Figure 4:
# Grid best post vs final post
# -----------------------------
plt.figure(figsize=(11, 5))

grid_post_values = [
    summary_results[ch][target_sigma]["avg_grid_post"]
    for ch in channel_names
]

final_post_values = [
    summary_results[ch][target_sigma]["avg_final_post"]
    for ch in channel_names
]

x = np.arange(len(channel_names))
width = 0.35

plt.bar(x - width / 2, grid_post_values, width, label="Grid best post")
plt.bar(x + width / 2, final_post_values, width, label="Final feedback post")
plt.xticks(x, channel_names, rotation=30)
plt.ylabel("Raw post tap value")
plt.title(f"Grid Best Post vs Final Feedback Post, sigma = {target_sigma}")
plt.grid(True, axis="y")
plt.legend()
plt.tight_layout()
plt.show()


# -----------------------------
# Figure 5:
# Success rate vs noise for each channel
# -----------------------------
plt.figure(figsize=(10, 6))

for channel_name in channel_names:
    y = [
        summary_results[channel_name][sigma]["success_rate"]
        for sigma in noise_sigma_list
    ]

    plt.plot(noise_sigma_list, y, marker="o", label=channel_name)

plt.xlabel("Measurement noise sigma")
plt.ylabel("Success rate")
plt.title("Final System Success Rate vs Noise across Channels")
plt.grid(True)
plt.legend()
plt.show()


# -----------------------------
# Figure 6:
# MSE ratio vs noise for each channel
# -----------------------------
plt.figure(figsize=(10, 6))

for channel_name in channel_names:
    y = [
        summary_results[channel_name][sigma]["avg_mse_ratio"]
        for sigma in noise_sigma_list
    ]

    plt.plot(noise_sigma_list, y, marker="o", label=channel_name)

plt.xlabel("Measurement noise sigma")
plt.ylabel("Average MSE ratio")
plt.title("Final System MSE Ratio vs Noise across Channels")
plt.grid(True)
plt.legend()
plt.show()