import numpy as np
import matplotlib.pyplot as plt

# ============================================================
# Level 6C: PAM4 Margin Analysis under ADC Full-Scale Sweep
#
# Goal:
#   Do not select ADC full-scale only by BER.
#   Add margin-based robustness metrics.
#
# PAM4 thresholds:
#   -2, 0, +2
#
# Margin idea:
#   TX -3 level should stay below -2
#   TX -1 level should stay between -2 and 0
#   TX +1 level should stay between 0 and +2
#   TX +3 level should stay above +2
#
# Normalized margin:
#   distance from level mean to nearest threshold / level std
# ============================================================

np.random.seed(10)

# ------------------------------------------------------------
# 1. Basic settings
# ------------------------------------------------------------

n_symbols = 50000

pam4_levels = np.array([-3.0, -1.0, 1.0, 3.0])

symbols = np.random.choice(pam4_levels, size=n_symbols)

channel = np.array([1.0, 0.35, 0.15])

noise_sigma = 0.25

# RX FIR setting
rx_fir_len = 3
main_index = 1
tap_bits = 6
tap_min = -0.5
tap_max = 1.0

# ADC setting
adc_bits = 5
adc_full_scale_list = [3.5, 4.0, 4.5, 5.0, 5.5, 6.0]


# ------------------------------------------------------------
# 2. Basic functions
# ------------------------------------------------------------

def apply_channel(symbols, channel):
    return np.convolve(symbols, channel, mode="full")


def add_noise(signal, noise_sigma):
    noise = np.random.normal(0.0, noise_sigma, size=len(signal))
    return signal + noise, noise


def apply_rx_fir(signal, rx_fir):
    return np.convolve(signal, rx_fir, mode="full")


def build_conv_matrix(channel, fir_len):
    h_len = len(channel)
    out_len = h_len + fir_len - 1

    H = np.zeros((out_len, fir_len))

    for col in range(fir_len):
        H[col:col + h_len, col] = channel

    return H


def design_rx_fir_ls(channel, rx_fir_len, main_index):
    combined_len = len(channel) + rx_fir_len - 1
    desired = np.zeros(combined_len)
    desired[main_index] = 1.0

    H = build_conv_matrix(channel, rx_fir_len)

    rx_fir_ls, residuals, rank, s = np.linalg.lstsq(H, desired, rcond=None)

    return rx_fir_ls


def quantize_taps(taps, bits=None, tap_min=-1.0, tap_max=1.0):
    clipped = np.clip(taps, tap_min, tap_max)

    if bits is None:
        return clipped

    levels = 2 ** bits
    step = (tap_max - tap_min) / (levels - 1)

    quantized = np.round((clipped - tap_min) / step) * step + tap_min

    return quantized


def adc_quantize(signal, bits=None, full_scale=4.5):
    if bits is None:
        return signal.copy()

    levels = 2 ** bits

    clipped = np.clip(signal, -full_scale, full_scale)

    step = 2 * full_scale / (levels - 1)

    quantized = np.round((clipped + full_scale) / step) * step - full_scale

    return quantized


def adc_clipping_rate(signal, full_scale):
    return np.mean(np.abs(signal) > full_scale)


def adc_step_size(bits, full_scale):
    levels = 2 ** bits
    return 2 * full_scale / (levels - 1)


def isi_ratio(pulse_response, main_index):
    main = np.abs(pulse_response[main_index])
    total = np.sum(np.abs(pulse_response))
    isi = total - main
    return isi / main


# ------------------------------------------------------------
# 3. PAM4 slicer and BER
# ------------------------------------------------------------

def slicer_pam4(samples):
    decisions = np.empty_like(samples)

    decisions[samples < -2.0] = -3.0
    decisions[(samples >= -2.0) & (samples < 0.0)] = -1.0
    decisions[(samples >= 0.0) & (samples < 2.0)] = 1.0
    decisions[samples >= 2.0] = 3.0

    return decisions


def pam4_symbol_to_bits(symbol):
    if symbol == -3.0:
        return np.array([0, 0])
    elif symbol == -1.0:
        return np.array([0, 1])
    elif symbol == 1.0:
        return np.array([1, 1])
    elif symbol == 3.0:
        return np.array([1, 0])
    else:
        raise ValueError("Invalid PAM4 symbol")


def symbols_to_bits_pam4(symbol_array):
    bits = np.zeros((len(symbol_array), 2), dtype=int)

    for i in range(len(symbol_array)):
        bits[i, :] = pam4_symbol_to_bits(float(symbol_array[i]))

    return bits


def compute_ser_ber_pam4(signal, tx_symbols, sample_delay):
    samples = signal[sample_delay:sample_delay + len(tx_symbols)]
    decisions = slicer_pam4(samples)

    ser = np.mean(decisions != tx_symbols)

    tx_bits = symbols_to_bits_pam4(tx_symbols)
    rx_bits = symbols_to_bits_pam4(decisions)

    ber = np.mean(tx_bits != rx_bits)

    return ser, ber, samples, decisions


# ------------------------------------------------------------
# 4. PAM4 level and margin statistics
# ------------------------------------------------------------

def level_statistics(samples, tx_symbols, pam4_levels):
    stats = {}

    for level in pam4_levels:
        selected_samples = samples[tx_symbols == level]

        stats[level] = {
            "mean": np.mean(selected_samples),
            "std": np.std(selected_samples),
            "count": len(selected_samples)
        }

    return stats


def pam4_margin_analysis(level_stats):
    """
    Compute margin to nearest decision threshold for each PAM4 level.

    Thresholds:
        -2, 0, +2

    For each level:
        -3: margin = (-2) - mean(-3)
        -1: margin = min(mean(-1) - (-2), 0 - mean(-1))
        +1: margin = min(mean(+1) - 0, 2 - mean(+1))
        +3: margin = mean(+3) - 2

    Normalized margin = margin / std
    """

    mean_m3 = level_stats[-3.0]["mean"]
    std_m3 = level_stats[-3.0]["std"]

    mean_m1 = level_stats[-1.0]["mean"]
    std_m1 = level_stats[-1.0]["std"]

    mean_p1 = level_stats[1.0]["mean"]
    std_p1 = level_stats[1.0]["std"]

    mean_p3 = level_stats[3.0]["mean"]
    std_p3 = level_stats[3.0]["std"]

    margin_m3 = -2.0 - mean_m3
    margin_m1 = min(mean_m1 - (-2.0), 0.0 - mean_m1)
    margin_p1 = min(mean_p1 - 0.0, 2.0 - mean_p1)
    margin_p3 = mean_p3 - 2.0

    margins = {
        -3.0: margin_m3,
        -1.0: margin_m1,
         1.0: margin_p1,
         3.0: margin_p3
    }

    normalized_margins = {
        -3.0: margin_m3 / std_m3,
        -1.0: margin_m1 / std_m1,
         1.0: margin_p1 / std_p1,
         3.0: margin_p3 / std_p3
    }

    min_margin = min(margins.values())
    min_normalized_margin = min(normalized_margins.values())

    avg_normalized_margin = np.mean(list(normalized_margins.values()))

    return margins, normalized_margins, min_margin, min_normalized_margin, avg_normalized_margin


# ------------------------------------------------------------
# 5. Generate RX signal and limited RX FIR
# ------------------------------------------------------------

rx_clean = apply_channel(symbols, channel)
rx_noisy, analog_noise = add_noise(rx_clean, noise_sigma)

rx_fir_float = design_rx_fir_ls(
    channel=channel,
    rx_fir_len=rx_fir_len,
    main_index=main_index
)

rx_fir_limited = quantize_taps(
    rx_fir_float,
    bits=tap_bits,
    tap_min=tap_min,
    tap_max=tap_max
)

combined_response = np.convolve(channel, rx_fir_limited)

print("========== Fixed PAM4 RX FIR Environment ==========")
print("Channel:", channel)
print("noise_sigma:", noise_sigma)
print("RX FIR:", rx_fir_limited)
print("Combined response:", combined_response)
print("ISI ratio:", isi_ratio(combined_response, main_index))
print("ADC bits:", adc_bits)
print()


# ------------------------------------------------------------
# 6. Sweep ADC full-scale
# ------------------------------------------------------------

fs_label_list = []
ber_list = []
ser_list = []
clip_rate_list = []
adc_step_list = []
quant_error_power_list = []
min_margin_list = []
min_norm_margin_list = []
avg_norm_margin_list = []

all_level_stats = []
all_margins = []
all_norm_margins = []

print("========== Level 6C: PAM4 ADC Full-Scale Margin Analysis ==========")
print()
print("FS | step | clip | quant_err | SER | BER | min_margin | min_margin/std | avg_margin/std")
print("----------------------------------------------------------------------------------------")

for fs in adc_full_scale_list:

    rx_adc = adc_quantize(
        rx_noisy,
        bits=adc_bits,
        full_scale=fs
    )

    rx_eq = apply_rx_fir(rx_adc, rx_fir_limited)

    ser, ber, samples, decisions = compute_ser_ber_pam4(
        rx_eq,
        symbols,
        sample_delay=main_index
    )

    level_stats = level_statistics(samples, symbols, pam4_levels)

    margins, normalized_margins, min_margin, min_norm_margin, avg_norm_margin = pam4_margin_analysis(
        level_stats
    )

    rx_adc_clean = adc_quantize(
        rx_clean,
        bits=adc_bits,
        full_scale=fs
    )

    quant_error = rx_adc_clean - rx_clean
    quant_error_power = np.mean(quant_error ** 2)

    clip_rate = adc_clipping_rate(rx_noisy, fs)
    step = adc_step_size(adc_bits, fs)

    fs_label_list.append(str(fs))
    ber_list.append(ber)
    ser_list.append(ser)
    clip_rate_list.append(clip_rate)
    adc_step_list.append(step)
    quant_error_power_list.append(quant_error_power)
    min_margin_list.append(min_margin)
    min_norm_margin_list.append(min_norm_margin)
    avg_norm_margin_list.append(avg_norm_margin)

    all_level_stats.append(level_stats)
    all_margins.append(margins)
    all_norm_margins.append(normalized_margins)

    print(
        f"{fs:3.1f} | "
        f"{step:5.3f} | "
        f"{clip_rate:5.3f} | "
        f"{quant_error_power:9.5f} | "
        f"{ser:7.5f} | "
        f"{ber:7.5f} | "
        f"{min_margin:10.5f} | "
        f"{min_norm_margin:14.5f} | "
        f"{avg_norm_margin:14.5f}"
    )


# ------------------------------------------------------------
# 7. Select best full-scale by robust criterion
# ------------------------------------------------------------

best_ber_idx = int(np.argmin(ber_list))
best_margin_idx = int(np.argmax(min_norm_margin_list))

print()
print("========== Selection Summary ==========")
print("Best by BER:")
print("  FS =", adc_full_scale_list[best_ber_idx])
print("  BER =", ber_list[best_ber_idx])
print("  clipping rate =", clip_rate_list[best_ber_idx])
print("  min normalized margin =", min_norm_margin_list[best_ber_idx])
print()

print("Best by minimum normalized margin:")
print("  FS =", adc_full_scale_list[best_margin_idx])
print("  BER =", ber_list[best_margin_idx])
print("  clipping rate =", clip_rate_list[best_margin_idx])
print("  min normalized margin =", min_norm_margin_list[best_margin_idx])
print()


# ------------------------------------------------------------
# 8. Plot BER and clipping rate
# ------------------------------------------------------------

x = np.arange(len(fs_label_list))

plt.figure(figsize=(7, 4))
plt.plot(x, ber_list, marker="o", label="BER")
plt.xticks(x, fs_label_list)
plt.title("BER vs ADC Full-Scale")
plt.xlabel("ADC Full-Scale")
plt.ylabel("BER")
plt.grid(True)
plt.legend()
plt.show()

plt.figure(figsize=(7, 4))
plt.plot(x, clip_rate_list, marker="o", label="Clipping rate")
plt.xticks(x, fs_label_list)
plt.title("Clipping Rate vs ADC Full-Scale")
plt.xlabel("ADC Full-Scale")
plt.ylabel("Clipping Rate")
plt.grid(True)
plt.legend()
plt.show()


# ------------------------------------------------------------
# 9. Plot normalized margin
# ------------------------------------------------------------

plt.figure(figsize=(7, 4))
plt.plot(x, min_norm_margin_list, marker="o", label="Minimum margin/std")
plt.plot(x, avg_norm_margin_list, marker="s", label="Average margin/std")
plt.xticks(x, fs_label_list)
plt.title("PAM4 Normalized Margin vs ADC Full-Scale")
plt.xlabel("ADC Full-Scale")
plt.ylabel("Margin / Std")
plt.grid(True)
plt.legend()
plt.show()


# ------------------------------------------------------------
# 10. Plot quantization error power and ADC step
# ------------------------------------------------------------

plt.figure(figsize=(7, 4))
plt.plot(x, quant_error_power_list, marker="o")
plt.xticks(x, fs_label_list)
plt.title("Quantization Error Power vs ADC Full-Scale")
plt.xlabel("ADC Full-Scale")
plt.ylabel("Quantization Error Power")
plt.grid(True)
plt.show()

plt.figure(figsize=(7, 4))
plt.plot(x, adc_step_list, marker="o")
plt.xticks(x, fs_label_list)
plt.title("ADC Step Size vs ADC Full-Scale")
plt.xlabel("ADC Full-Scale")
plt.ylabel("ADC Step Size")
plt.grid(True)
plt.show()


# ------------------------------------------------------------
# 11. Print detailed level stats for BER-best and margin-best
# ------------------------------------------------------------

def print_full_scale_detail(idx, title):
    print()
    print("==========", title, "==========")
    print("FS:", adc_full_scale_list[idx])
    print("BER:", ber_list[idx])
    print("SER:", ser_list[idx])
    print("clipping rate:", clip_rate_list[idx])
    print("min normalized margin:", min_norm_margin_list[idx])
    print()

    print("Level | Mean | Std | Margin | Margin/Std")
    print("------------------------------------------")

    level_stats = all_level_stats[idx]
    margins = all_margins[idx]
    norm_margins = all_norm_margins[idx]

    for level in pam4_levels:
        print(
            f"{level:5.1f} | "
            f"{level_stats[level]['mean']:8.5f} | "
            f"{level_stats[level]['std']:7.5f} | "
            f"{margins[level]:8.5f} | "
            f"{norm_margins[level]:10.5f}"
        )


print_full_scale_detail(best_ber_idx, "Detail: Best by BER")
print_full_scale_detail(best_margin_idx, "Detail: Best by Minimum Normalized Margin")