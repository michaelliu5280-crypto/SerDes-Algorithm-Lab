import numpy as np
import matplotlib.pyplot as plt

# ==========================================
# 1. Parameters
# ==========================================
np.random.seed(20)

N = 100000
block_size = 1000
num_blocks = N // block_size

pam4_levels = np.array([
    -3.0,
    -1.0,
     1.0,
     3.0
])

sigma = 0.35


# ==========================================
# 2. Generate PAM4 symbols
# ==========================================
tx_index = np.random.randint(
    0,
    4,
    size=N
)

tx = pam4_levels[tx_index]


# ==========================================
# 3. Step-changing offset
# ==========================================
offset = np.zeros(N)

offset[:40000] = 0.0
offset[40000:70000] = 0.6
offset[70000:] = -0.3


# ==========================================
# 4. RX signal
# ==========================================
rx = (
    tx
    + offset
    + sigma * np.random.randn(N)
)


# ==========================================
# 5. PAM4 detector
# ==========================================
def pam4_detect(x, thresholds):

    return np.digitize(
        x,
        thresholds
    )


# ==========================================
# 6. K-means center estimator
# ==========================================
def estimate_centers(
    rx_block,
    initial_centers
):

    centers = initial_centers.copy()

    for _ in range(20):

        distances = np.abs(
            rx_block[:, None]
            - centers[None, :]
        )

        cluster_index = np.argmin(
            distances,
            axis=1
        )

        new_centers = centers.copy()

        for k in range(4):

            samples = rx_block[
                cluster_index == k
            ]

            if len(samples) > 0:

                new_centers[k] = np.mean(
                    samples
                )

        new_centers = np.sort(
            new_centers
        )

        if np.max(
            np.abs(
                new_centers - centers
            )
        ) < 1e-6:

            centers = new_centers
            break

        centers = new_centers

    return centers


# ==========================================
# 7. First-version adaptive alpha
# ==========================================
def choose_alpha(
    thresholds,
    estimated_thresholds
):

    error = np.max(
        np.abs(
            estimated_thresholds
            - thresholds
        )
    )

    if error > 0.20:

        alpha = 0.80

    elif error > 0.05:

        alpha = 0.20

    else:

        alpha = 0.05

    return alpha, error


# ==========================================
# 8. Run controller
# ==========================================
centers = pam4_levels.copy()

thresholds = np.array([
    -2.0,
     0.0,
     2.0
])

threshold_history = []
alpha_history = []
error_history = []
ser_history = []


for block in range(num_blocks):

    start = block * block_size
    end = start + block_size

    rx_block = rx[start:end]
    tx_block = tx_index[start:end]

    estimated_centers = estimate_centers(
        rx_block,
        centers
    )

    estimated_thresholds = (
        estimated_centers[:-1]
        + estimated_centers[1:]
    ) / 2

    alpha, error = choose_alpha(
        thresholds,
        estimated_thresholds
    )

    thresholds = (
        (1 - alpha) * thresholds
        +
        alpha * estimated_thresholds
    )

    centers = estimated_centers

    decision = pam4_detect(
        rx_block,
        thresholds
    )

    ser = np.mean(
        decision != tx_block
    )

    threshold_history.append(
        thresholds.copy()
    )

    alpha_history.append(
        alpha
    )

    error_history.append(
        error
    )

    ser_history.append(
        ser
    )


threshold_history = np.array(
    threshold_history
)

alpha_history = np.array(
    alpha_history
)

error_history = np.array(
    error_history
)

ser_history = np.array(
    ser_history
)


# ==========================================
# 9. Define regions
# ==========================================

# Avoid transition periods.
#
# 0-39: offset = 0
# 40-69: offset = +0.6
# 70-99: offset = -0.3
#
# Leave ~10 blocks after each transition.

steady_mask = (
    ((np.arange(num_blocks) >= 10)
     & (np.arange(num_blocks) < 40))
    |
    ((np.arange(num_blocks) >= 50)
     & (np.arange(num_blocks) < 70))
    |
    ((np.arange(num_blocks) >= 80)
     & (np.arange(num_blocks) < 100))
)


# ==========================================
# 10. Step-change performance
# ==========================================

# Look at first 5 blocks after each step
step1_region = np.arange(40, 45)
step2_region = np.arange(70, 75)

peak_ser_step1 = np.max(
    ser_history[step1_region]
)

peak_ser_step2 = np.max(
    ser_history[step2_region]
)


# ==========================================
# 11. Steady-state performance
# ==========================================

steady_ser = ser_history[
    steady_mask
]

steady_alpha = alpha_history[
    steady_mask
]

steady_thresholds = threshold_history[
    steady_mask
]

avg_steady_ser = np.mean(
    steady_ser
)

std_T2 = np.std(
    steady_thresholds[:, 1]
)


# ==========================================
# 12. Alpha-specific SER
# ==========================================

mask_alpha_005 = (
    steady_mask
    & (alpha_history == 0.05)
)

mask_alpha_02 = (
    steady_mask
    & (alpha_history == 0.20)
)

ser_alpha_005 = ser_history[
    mask_alpha_005
]

ser_alpha_02 = ser_history[
    mask_alpha_02
]


if len(ser_alpha_005) > 0:

    avg_ser_alpha_005 = np.mean(
        ser_alpha_005
    )

else:

    avg_ser_alpha_005 = np.nan


if len(ser_alpha_02) > 0:

    avg_ser_alpha_02 = np.mean(
        ser_alpha_02
    )

else:

    avg_ser_alpha_02 = np.nan


# ==========================================
# 13. Switching count
# ==========================================

switch_count = np.sum(
    alpha_history[1:]
    != alpha_history[:-1]
)


# ==========================================
# 14. Results
# ==========================================

print("===================================")
print("Adaptive Alpha Characterization")
print("===================================")

print("\nPeak SER after 0 -> +0.6 step:")
print(
    peak_ser_step1
)

print("\nPeak SER after +0.6 -> -0.3 step:")
print(
    peak_ser_step2
)

print("\nAverage steady-state SER:")
print(
    avg_steady_ser
)

print("\nSteady-state T2 standard deviation:")
print(
    std_T2
)

print("\nAverage steady SER when alpha = 0.05:")
print(
    avg_ser_alpha_005
)

print(
    "Number of alpha = 0.05 steady blocks:"
)
print(
    len(ser_alpha_005)
)

print("\nAverage steady SER when alpha = 0.20:")
print(
    avg_ser_alpha_02
)

print(
    "Number of alpha = 0.20 steady blocks:"
)
print(
    len(ser_alpha_02)
)

print("\nTotal alpha switching count:")
print(
    switch_count
)


# ==========================================
# 15. SER plot
# ==========================================

plt.figure(
    figsize=(10, 6)
)

plt.plot(
    ser_history,
    label="Adaptive-alpha SER"
)

plt.axvline(
    40,
    linestyle="--"
)

plt.axvline(
    70,
    linestyle="--"
)

plt.xlabel(
    "Block index"
)

plt.ylabel(
    "SER"
)

plt.title(
    "Adaptive Alpha SER Characterization"
)

plt.grid(True)

plt.legend()

plt.show()


# ==========================================
# 16. Alpha history
# ==========================================

plt.figure(
    figsize=(10, 5)
)

plt.step(
    np.arange(num_blocks),
    alpha_history,
    where="post"
)

plt.xlabel(
    "Block index"
)

plt.ylabel(
    "Alpha"
)

plt.title(
    "Adaptive Alpha History"
)

plt.grid(True)

plt.show()