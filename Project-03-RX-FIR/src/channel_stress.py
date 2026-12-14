import numpy as np
import matplotlib.pyplot as plt

# ============================================================
# Level 12: Noise Enhancement Characterization
#
# Goal:
#   Study when RX FIR noise enhancement becomes significant.
#
# Key question:
#   For mild channels, RX FIR may not enhance noise much.
#   For severe ISI channels, RX FIR may require aggressive taps,
#   which can increase noise enhancement and reduce PAM4 margin.
# ============================================================

np.random.seed(61)

# ------------------------------------------------------------
# 1. Basic settings
# ------------------------------------------------------------

n_symbols = 50000

pam4_levels = np.array([-3.0, -1.0, 1.0, 3.0])
symbols = np.random.choice(pam4_levels, size=n_symbols)

channel_list = [
    np.array([1.0, 0.25, 0.10]),
    np.array([1.0, 0.35, 0.15]),
    np.array([1.0, 0.50, 0.25]),
    np.array([1.0, 0.65, 0.35]),
    np.array([1.0, 0.80, 0.50])
]

channel_labels = [
    "mild",
    "nominal",
    "strong",
    "severe",
    "very_severe"
]

rx_fir_len = 3
main_index = 1
alpha = 1.0

tap_bits = 4
tap_min = -0.5
tap_max = 1.0

adc_bits = 5
adc_full_scale = 4.5

noise_sigma = 0.25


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


def level_statistics(samples, tx_symbols, pam4_levels):
    stats = {}

    for level in pam4_levels:
        selected = samples[tx_symbols == level]

        stats[level] = {
            "mean": np.mean(selected),
            "std": np.std(selected),
            "count": len(selected)
        }

    return stats


def min_normalized_margin(samples, tx_symbols, pam4_levels):
    stats = level_statistics(samples, tx_symbols, pam4_levels)

    mean_m3 = stats[-3.0]["mean"]
    std_m3 = stats[-3.0]["std"]

    mean_m1 = stats[-1.0]["mean"]
    std_m1 = stats[-1.0]["std"]

    mean_p1 = stats[1.0]["mean"]
    std_p1 = stats[1.0]["std"]

    mean_p3 = stats[3.0]["mean"]
    std_p3 = stats[3.0]["std"]

    margin_m3 = -2.0 - mean_m3
    margin_m1 = min(mean_m1 - (-2.0), 0.0 - mean_m1)
    margin_p1 = min(mean_p1 - 0.0, 2.0 - mean_p1)
    margin_p3 = mean_p3 - 2.0

    norm_m3 = margin_m3 / std_m3
    norm_m1 = margin_m1 / std_m1
    norm_p1 = margin_p1 / std_p1
    norm_p3 = margin_p3 / std_p3

    return min(norm_m3, norm_m1, norm_p1, norm_p3)


def dfe_burden_penalty(combined_response, main_index):
    post = combined_response[main_index + 1:]

    weights = np.array([2.0, 1.0, 0.5, 0.25, 0.125])

    if len(post) > len(weights):
        extra = len(post) - len(weights)
        weights = np.concatenate([weights, 0.125 * np.ones(extra)])

    weights = weights[:len(post)]

    return np.sum(weights * np.abs(post))


def noise_enhancement(rx_fir):
    """
    White-noise power gain through FIR.
    """
    return np.sum(rx_fir ** 2)


def make_identity_fir(rx_fir_len, main_index):
    fir = np.zeros(rx_fir_len)
    fir[main_index] = 1.0
    return fir


# ------------------------------------------------------------
# 3. Noise enhancement characterization
# ------------------------------------------------------------

results = []

print("========== Noise Enhancement Characterization ==========")
print("channel      | channel h              | RX FIR                    | BER       | SER       | margin/std | DFE burden | noise enh | clipping")
print("------------------------------------------------------------------------------------------------------------------------------")

for label, channel in zip(channel_labels, channel_list):

    rx_fir_ls = design_rx_fir_ls(
        channel=channel,
        rx_fir_len=rx_fir_len,
        main_index=main_index
    )

    rx_fir_identity = make_identity_fir(rx_fir_len, main_index)

    rx_fir_alpha_float = rx_fir_identity + alpha * (rx_fir_ls - rx_fir_identity)

    rx_fir = quantize_taps(
        rx_fir_alpha_float,
        bits=tap_bits,
        tap_min=tap_min,
        tap_max=tap_max
    )

    ne = noise_enhancement(rx_fir)

    rx_clean = apply_channel(symbols, channel)
    rx_noisy, noise = add_noise(rx_clean, noise_sigma)

    clip = adc_clipping_rate(rx_noisy, adc_full_scale)

    rx_adc = adc_quantize(
        rx_noisy,
        bits=adc_bits,
        full_scale=adc_full_scale
    )

    rx_eq = apply_rx_fir(rx_adc, rx_fir)

    ser, ber, samples, decisions = compute_ser_ber_pam4(
        rx_eq,
        symbols,
        sample_delay=main_index
    )

    margin = min_normalized_margin(
        samples,
        symbols,
        pam4_levels
    )

    combined_response = np.convolve(channel, rx_fir)
    dfe_burden = dfe_burden_penalty(combined_response, main_index)

    results.append({
        "label": label,
        "channel": channel.copy(),
        "rx_fir": rx_fir.copy(),
        "rx_fir_float": rx_fir_alpha_float.copy(),
        "combined_response": combined_response.copy(),
        "ber": ber,
        "ser": ser,
        "margin": margin,
        "dfe_burden": dfe_burden,
        "noise_enhancement": ne,
        "clipping": clip
    })

    print(
        f"{label:12s} | "
        f"{str(channel):22s} | "
        f"{str(np.round(rx_fir, 5)):25s} | "
        f"{ber:9.6f} | "
        f"{ser:9.6f} | "
        f"{margin:10.5f} | "
        f"{dfe_burden:10.5f} | "
        f"{ne:9.5f} | "
        f"{clip:8.5f}"
    )


# ------------------------------------------------------------
# 4. Detailed response print
# ------------------------------------------------------------

print()
print("========== Detailed Combined Responses ==========")
print("channel      | floating RX FIR              | quantized RX FIR        | combined response")
print("------------------------------------------------------------------------------------------------")

for r in results:
    print(
        f"{r['label']:12s} | "
        f"{str(np.round(r['rx_fir_float'], 5)):28s} | "
        f"{str(np.round(r['rx_fir'], 5)):23s} | "
        f"{np.round(r['combined_response'], 5)}"
    )


# ------------------------------------------------------------
# 5. Plots
# ------------------------------------------------------------

x_labels = [r["label"] for r in results]
x = np.arange(len(x_labels))

ber_array = np.array([r["ber"] for r in results])
ser_array = np.array([r["ser"] for r in results])
margin_array = np.array([r["margin"] for r in results])
dfe_array = np.array([r["dfe_burden"] for r in results])
ne_array = np.array([r["noise_enhancement"] for r in results])
clip_array = np.array([r["clipping"] for r in results])

plt.figure(figsize=(7, 4))
plt.plot(x, ber_array, marker="o", label="BER")
plt.plot(x, ser_array, marker="s", label="SER")
plt.xticks(x, x_labels)
plt.title("Noise Enhancement Test: Error Rate")
plt.xlabel("Channel Condition")
plt.ylabel("Error Rate")
plt.grid(True)
plt.legend()
plt.show()

plt.figure(figsize=(7, 4))
plt.plot(x, margin_array, marker="o")
plt.xticks(x, x_labels)
plt.title("Noise Enhancement Test: Minimum Normalized Margin")
plt.xlabel("Channel Condition")
plt.ylabel("Minimum Margin / Std")
plt.grid(True)
plt.show()

plt.figure(figsize=(7, 4))
plt.plot(x, dfe_array, marker="o")
plt.xticks(x, x_labels)
plt.title("Noise Enhancement Test: DFE Burden")
plt.xlabel("Channel Condition")
plt.ylabel("Weighted Post-Cursor Burden")
plt.grid(True)
plt.show()

plt.figure(figsize=(7, 4))
plt.plot(x, ne_array, marker="o")
plt.xticks(x, x_labels)
plt.title("Noise Enhancement Test: RX FIR Noise Enhancement")
plt.xlabel("Channel Condition")
plt.ylabel("Sum of RX FIR Tap Squares")
plt.grid(True)
plt.show()

plt.figure(figsize=(7, 4))
plt.plot(x, clip_array, marker="o")
plt.xticks(x, x_labels)
plt.title("Noise Enhancement Test: ADC Clipping Rate")
plt.xlabel("Channel Condition")
plt.ylabel("Clipping Rate")
plt.grid(True)
plt.show()