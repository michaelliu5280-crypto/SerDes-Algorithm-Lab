import numpy as np
import matplotlib.pyplot as plt

np.random.seed(170)

# ==================================================
# 1. Basic parameters
# ==================================================
N = 100000

step1 = 40000
step2 = 70000

levels = np.array([
    -3.0,
    -1.0,
     1.0,
     3.0
])

sigma_true = 0.35

priors_true = np.array([
    0.25,
    0.25,
    0.25,
    0.25
])

# ==================================================
# 2. Final locked parameters
# ==================================================
mu_normal = 0.0175
mu_fast = 0.10

beta_var = 0.01
beta_prior = 0.01

map_update_interval = 100

# Detector
gamma = 0.01

cm_high = 0.03
cm_low = 0.02

fast_confirm_samples = 20
normal_confirm_samples = 200

coherence_required = 3

# ==================================================
# 3. Settling-time definition
# ==================================================
settling_tolerance = 0.05
settling_hold = 300


# ==================================================
# 4. Generate TX
# ==================================================
tx_index = np.random.choice(
    4,
    size=N,
    p=priors_true
)

tx = levels[tx_index]


# ==================================================
# 5. Benchmark offset
# ==================================================
offset = np.zeros(N)

offset[:step1] = 0.0
offset[step1:step2] = 0.6
offset[step2:] = -0.3


# ==================================================
# 6. RX
# ==================================================
rx = (
    tx
    + offset
    + sigma_true * np.random.randn(N)
)


# ==================================================
# 7. Slicer
# ==================================================
def slicer(sample, thresholds):

    if sample < thresholds[0]:
        return 0

    elif sample < thresholds[1]:
        return 1

    elif sample < thresholds[2]:
        return 2

    else:
        return 3


# ==================================================
# 8. Gaussian PDF
# ==================================================
def gaussian_pdf(x, mu, sigma):

    return (
        1.0
        /
        (
            np.sqrt(2*np.pi)
            * sigma
        )
    ) * np.exp(
        -(x-mu)**2
        /
        (2*sigma**2)
    )


# ==================================================
# 9. MAP threshold
# ==================================================
def find_map_threshold(
    mu1,
    sigma1,
    prior1,
    mu2,
    sigma2,
    prior2
):

    x = np.linspace(
        mu1,
        mu2,
        3000
    )

    metric1 = (
        gaussian_pdf(
            x,
            mu1,
            sigma1
        )
        * prior1
    )

    metric2 = (
        gaussian_pdf(
            x,
            mu2,
            sigma2
        )
        * prior2
    )

    index = np.argmin(
        np.abs(
            metric1 - metric2
        )
    )

    return x[index]


def calculate_map_thresholds(
    centers,
    sigmas,
    priors
):

    thresholds = np.zeros(3)

    for k in range(3):

        thresholds[k] = (
            find_map_threshold(
                centers[k],
                sigmas[k],
                priors[k],

                centers[k+1],
                sigmas[k+1],
                priors[k+1]
            )
        )

    return thresholds


# ==================================================
# 10. Receiver initialization
# ==================================================
centers = levels.copy()

variance_est = np.array([
    sigma_true**2,
    sigma_true**2,
    sigma_true**2,
    sigma_true**2
])

prior_est = np.array([
    0.25,
    0.25,
    0.25,
    0.25
])

thresholds = np.array([
    -2.0,
     0.0,
     2.0
])

decisions = np.zeros(
    N,
    dtype=int
)


# ==================================================
# 11. Detector initialization
# ==================================================
innovation_level = np.zeros(4)

mode = "NORMAL"

fast_confirm_counter = 0
normal_confirm_counter = 0

fast_count = 0

first_fast_after_step1 = None
first_fast_after_step2 = None


# ==================================================
# 12. History
# ==================================================
T1_full = np.zeros(N)
T2_full = np.zeros(N)
T3_full = np.zeros(N)

mode_full = np.zeros(N)

cm_full = np.zeros(N)

mu_full = np.zeros(N)


# ==================================================
# 13. Main DD-MAP loop
# ==================================================
for n in range(N):

    sample = rx[n]

    # ----------------------------------------------
    # Decision
    # ----------------------------------------------
    decision = slicer(
        sample,
        thresholds
    )

    decisions[n] = decision


    # ----------------------------------------------
    # Innovation
    # ----------------------------------------------
    innovation = (
        sample
        - centers[decision]
    )


    # ----------------------------------------------
    # Per-level innovation EWMA
    # ----------------------------------------------
    innovation_level[decision] = (
        (1-gamma)
        * innovation_level[decision]
        +
        gamma
        * innovation
    )


    # ----------------------------------------------
    # Common-mode innovation
    # ----------------------------------------------
    cm_innovation = np.mean(
        innovation_level
    )


    # ----------------------------------------------
    # Coherence
    # ----------------------------------------------
    if cm_innovation > 0:

        same_direction = np.sum(
            innovation_level > 0
        )

    elif cm_innovation < 0:

        same_direction = np.sum(
            innovation_level < 0
        )

    else:

        same_direction = 0


    coherent = (
        same_direction
        >= coherence_required
    )


    # ==================================================
    # NORMAL -> FAST
    # ==================================================
    if mode == "NORMAL":

        change_condition = (
            abs(cm_innovation) > cm_high
            and coherent
        )


        if change_condition:

            fast_confirm_counter += 1

        else:

            fast_confirm_counter = 0


        if (
            fast_confirm_counter
            >= fast_confirm_samples
        ):

            mode = "FAST"

            fast_confirm_counter = 0
            normal_confirm_counter = 0


            # Record first FAST after each step
            if (
                n >= step1
                and n < step2
                and first_fast_after_step1 is None
            ):

                first_fast_after_step1 = n


            if (
                n >= step2
                and first_fast_after_step2 is None
            ):

                first_fast_after_step2 = n


    # ==================================================
    # FAST -> NORMAL
    # ==================================================
    else:

        stable_condition = (
            abs(cm_innovation)
            < cm_low
        )


        if stable_condition:

            normal_confirm_counter += 1

        else:

            normal_confirm_counter = 0


        if (
            normal_confirm_counter
            >= normal_confirm_samples
        ):

            mode = "NORMAL"

            normal_confirm_counter = 0


    # ----------------------------------------------
    # Select mean learning rate
    # ----------------------------------------------
    if mode == "FAST":

        mu_current = mu_fast
        fast_count += 1

    else:

        mu_current = mu_normal


    # ----------------------------------------------
    # Mean update
    # ----------------------------------------------
    old_mean = centers[decision]

    centers[decision] = (
        (1-mu_current)
        * centers[decision]
        +
        mu_current
        * sample
    )


    # ----------------------------------------------
    # Variance update
    # ----------------------------------------------
    error = (
        sample
        - old_mean
    )

    variance_est[decision] = (
        (1-beta_var)
        * variance_est[decision]
        +
        beta_var
        * error**2
    )


    # ----------------------------------------------
    # Prior update
    # ----------------------------------------------
    target = np.zeros(4)

    target[decision] = 1.0

    prior_est = (
        (1-beta_prior)
        * prior_est
        +
        beta_prior
        * target
    )

    prior_est = np.maximum(
        prior_est,
        1e-6
    )

    prior_est /= np.sum(
        prior_est
    )


    # ----------------------------------------------
    # MAP threshold update
    # ----------------------------------------------
    if (
        n % map_update_interval
        == 0
    ):

        sigma_est = np.sqrt(
            np.maximum(
                variance_est,
                1e-6
            )
        )

        thresholds = (
            calculate_map_thresholds(
                centers,
                sigma_est,
                prior_est
            )
        )


    # ----------------------------------------------
    # Save full history
    # ----------------------------------------------
    T1_full[n] = thresholds[0]
    T2_full[n] = thresholds[1]
    T3_full[n] = thresholds[2]

    cm_full[n] = cm_innovation

    mu_full[n] = mu_current

    mode_full[n] = (
        1 if mode == "FAST"
        else 0
    )


# ==================================================
# 14. Settling-time function
# ==================================================
def settling_time(
    threshold_trace,
    start,
    target
):

    counter = 0

    for n in range(
        start,
        len(threshold_trace)
    ):

        if (
            abs(
                threshold_trace[n]
                - target
            )
            <= settling_tolerance
        ):

            counter += 1

        else:

            counter = 0


        if (
            counter
            >= settling_hold
        ):

            first_good = (
                n
                - settling_hold
                + 1
            )

            return (
                first_good
                - start
            )

    return None


# ==================================================
# 15. SER metrics
# ==================================================

# Stable region 1
steady1 = np.mean(
    decisions[10000:step1]
    != tx_index[10000:step1]
)

# First 1000 after +0.6 step
step1_transient = np.mean(
    decisions[
        step1:
        step1+1000
    ]
    !=
    tx_index[
        step1:
        step1+1000
    ]
)

# Stable region 2
steady2 = np.mean(
    decisions[50000:step2]
    != tx_index[50000:step2]
)

# First 1000 after -0.3 step
step2_transient = np.mean(
    decisions[
        step2:
        step2+1000
    ]
    !=
    tx_index[
        step2:
        step2+1000
    ]
)

# Stable region 3
steady3 = np.mean(
    decisions[80000:]
    != tx_index[80000:]
)


# ==================================================
# 16. Settling times
# ==================================================
settle1 = settling_time(
    T2_full,
    step1,
    0.6
)

settle2 = settling_time(
    T2_full,
    step2,
    -0.3
)


# ==================================================
# 17. Detection delays
# ==================================================
if first_fast_after_step1 is None:
    detection_delay1 = None
else:
    detection_delay1 = (
        first_fast_after_step1
        - step1
    )


if first_fast_after_step2 is None:
    detection_delay2 = None
else:
    detection_delay2 = (
        first_fast_after_step2
        - step2
    )


# ==================================================
# 18. Final expected thresholds
# ==================================================
ideal_final_thresholds = np.array([
    -2.3,
    -0.3,
     1.7
])


# ==================================================
# 19. Print final results
# ==================================================
print(
    "=========================================="
)

print(
    "FINAL ADAPTIVE DD-MAP BENCHMARK"
)

print(
    "=========================================="
)

print("\nLocked parameters:")

print(
    "mu_normal =",
    mu_normal
)

print(
    "mu_fast =",
    mu_fast
)

print(
    "beta_var =",
    beta_var
)

print(
    "beta_prior =",
    beta_prior
)

print(
    "MAP interval =",
    map_update_interval
)


print("\nDetector:")

print(
    "gamma =",
    gamma
)

print(
    "cm_high =",
    cm_high
)

print(
    "cm_low =",
    cm_low
)

print(
    "FAST confirm =",
    fast_confirm_samples
)

print(
    "NORMAL confirm =",
    normal_confirm_samples
)


print("\n------------------------------")
print("SER RESULTS")
print("------------------------------")

print(
    "Steady SER region 1 =",
    steady1
)

print(
    "Step 1 transient SER =",
    step1_transient
)

print(
    "Steady SER region 2 =",
    steady2
)

print(
    "Step 2 transient SER =",
    step2_transient
)

print(
    "Steady SER region 3 =",
    steady3
)


print("\n------------------------------")
print("TRACKING RESULTS")
print("------------------------------")

print(
    "Step 1 detection delay =",
    detection_delay1
)

print(
    "Step 2 detection delay =",
    detection_delay2
)

print(
    "Step 1 settling time =",
    settle1
)

print(
    "Step 2 settling time =",
    settle2
)

print(
    "FAST mode ratio =",
    fast_count / N
)


print("\n------------------------------")
print("FINAL ESTIMATES")
print("------------------------------")

print(
    "Final centers =",
    centers
)

print(
    "Final sigmas =",
    np.sqrt(variance_est)
)

print(
    "Final priors =",
    prior_est
)

print(
    "Final DD-MAP thresholds =",
    thresholds
)

print(
    "Ideal final thresholds =",
    ideal_final_thresholds
)

print(
    "Threshold error =",
    thresholds
    - ideal_final_thresholds
)


# ==================================================
# 20. Plot threshold tracking
# ==================================================
plt.figure(
    figsize=(10, 6)
)

plt.plot(
    T1_full,
    label="T1"
)

plt.plot(
    T2_full,
    label="T2"
)

plt.plot(
    T3_full,
    label="T3"
)

plt.plot(
    np.arange(N),
    offset - 2,
    linestyle="--",
    label="Ideal T1"
)

plt.plot(
    np.arange(N),
    offset,
    linestyle="--",
    label="Ideal T2"
)

plt.plot(
    np.arange(N),
    offset + 2,
    linestyle="--",
    label="Ideal T3"
)

plt.axvline(
    step1,
    linestyle=":"
)

plt.axvline(
    step2,
    linestyle=":"
)

plt.xlabel(
    "Sample index"
)

plt.ylabel(
    "Threshold"
)

plt.title(
    "Final Adaptive DD-MAP Threshold Tracking"
)

plt.grid(True)

plt.legend()

plt.show()


# ==================================================
# 21. FAST / NORMAL mode
# ==================================================
plt.figure(
    figsize=(10, 4)
)

plt.step(
    np.arange(N),
    mode_full,
    where="post"
)

plt.axvline(
    step1,
    linestyle=":"
)

plt.axvline(
    step2,
    linestyle=":"
)

plt.xlabel(
    "Sample index"
)

plt.ylabel(
    "FAST mode"
)

plt.title(
    "Adaptive Mode Switching"
)

plt.grid(True)

plt.show()


# ==================================================
# 22. Common-mode innovation
# ==================================================
plt.figure(
    figsize=(10, 5)
)

plt.plot(
    cm_full
)

plt.axhline(
    cm_high,
    linestyle="--"
)

plt.axhline(
    -cm_high,
    linestyle="--"
)

plt.axhline(
    cm_low,
    linestyle=":"
)

plt.axhline(
    -cm_low,
    linestyle=":"
)

plt.axvline(
    step1,
    linestyle=":"
)

plt.axvline(
    step2,
    linestyle=":"
)

plt.xlabel(
    "Sample index"
)

plt.ylabel(
    "Common-mode innovation"
)

plt.title(
    "Final Common-Mode Change Detector"
)

plt.grid(True)

plt.show()