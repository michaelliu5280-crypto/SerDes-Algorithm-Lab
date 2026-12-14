import numpy as np
import matplotlib.pyplot as plt
from collections import deque


# ============================================================
# FINAL PROJECT
#
# 56-GBd PAM4
# REALISTIC CHANNEL
# + SECOND-ORDER DIGITAL CDR
# + ADAPTIVE 2-TAP FFE
# + ADAPTIVE 3-TAP DFE
# + DECISION-DIRECTED TRACKING
#
# ------------------------------------------------------------
#
# Final receiver architecture:
#
#   PAM4 TX
#       ->
#   Physics-Informed Realistic Channel
#       ->
#   Second-Order Digital CDR
#       ->
#   2-Tap Adaptive FFE
#       ->
#   3-Tap Adaptive DFE
#       ->
#   PAM4 Slicer
#
# Bring-up:
#
#   CDR acquisition
#       ->
#   FFE training
#       ->
#   DFE training
#       ->
#   Joint DD tracking
#       ->
#   Frozen final validation
#
# ------------------------------------------------------------
#
# IMPORTANT:
#
# This is the FINAL REFERENCE IMPLEMENTATION.
#
# CDR parameters are LOCKED.
# EQ architecture is LOCKED.
#
# Channel is physics-informed / synthetic,
# not measurement-derived S-parameter sign-off data.
#
# ============================================================


# ============================================================
# 1. TEST SCENARIO
# ============================================================
#
# Use:
#
#       "baseline"
#
# or:
#
#       "combined"
#
# Baseline:
#
#       50 ppm
#       AWGN = 0.02
#       RJ = 0
#       SJ = 0
#
# Combined:
#
#       500 ppm
#       AWGN = 0.05
#       RJ = 0.020 UI RMS
#       SJ = 73.5 MHz / 0.15 UIpp
#
# ============================================================

SCENARIO = "baseline"


if SCENARIO == "baseline":

    frequency_offset_ppm = 50.0

    noise_sigma = 0.02

    RJ_UI_rms = 0.0

    SJ_frequency_Hz = 0.0

    SJ_UIpp = 0.0


elif SCENARIO == "combined":

    frequency_offset_ppm = 500.0

    noise_sigma = 0.05

    RJ_UI_rms = 0.020

    SJ_frequency_Hz = 73.5e6

    SJ_UIpp = 0.15


else:

    raise ValueError(
        "Unknown SCENARIO"
    )


# ============================================================
# 2. SYSTEM PARAMETERS
# ============================================================

baud_rate = 56e9

UI = 1.0 / baud_rate


sps = 8

sample_rate = (
    baud_rate
    *
    sps
)

Ts = (
    1.0
    /
    sample_rate
)


levels = np.array([
    -3.0,
    -1.0,
     1.0,
     3.0
])


N_symbols = 320000

guard_symbols = 3000


# ============================================================
# 3. FINAL LOCKED SECOND-ORDER CDR
# ============================================================

Kp = 0.02

Ki = 2.5e-5


# Early / Late spacing
delta = 1.0


# TED integration block
block_size = 32


# Feedback latency
feedback_latency = 8


# 0.25 sample
#
# 8 samples/UI ->
#
# 0.25 / 8
#
# = 1/32 UI
phase_step = 0.25


initial_phase_error_samples = 0.8


# ============================================================
# 4. FINAL EQ ARCHITECTURE
# ============================================================

ffe_training_length = 20000

dfe_training_length = 20000

dd_length = 50000


# ------------------------------------------------------------
# FFE
# ------------------------------------------------------------

ffe_noise_budget_db = 0.3


ffe_w1_limit = np.sqrt(
    10.0 ** (
        ffe_noise_budget_db
        /
        10.0
    )
    -
    1.0
)


mu_ffe_train = 5e-4

mu_ffe_dd = 5e-5


# ------------------------------------------------------------
# DFE
# ------------------------------------------------------------

mu_dfe_fast = 1e-3

mu_dfe_slow = 2e-4

mu_dfe_dd = 5e-5


dfe_switch = 5000


# ============================================================
# 5. REALISTIC CHANNEL MODEL
#
# Smooth insertion loss:
#
# IL(f) =
#
#   a * sqrt(f_GHz)
#
#       +
#
#   b * f_GHz
#
# This is physics-informed,
# but NOT measured S-parameter data.
# ============================================================

a = 1.1

b = 0.22


N_fft = 65536


freq = np.fft.fftfreq(
    N_fft,
    d=Ts
)


abs_freq = np.abs(
    freq
)


freq_ghz = (
    abs_freq
    /
    1e9
)


IL_db = (
    a
    *
    np.sqrt(
        freq_ghz
    )
    +
    b
    *
    freq_ghz
)


H_mag = (
    10.0 ** (
        -IL_db
        /
        20.0
    )
)


H_mag = np.maximum(
    H_mag,
    1e-12
)


# ============================================================
# 6. ANALYTIC SIGNAL
#
# Used for minimum-phase reconstruction.
# ============================================================

def analytic_signal(x):

    N = len(x)

    X = np.fft.fft(
        x
    )


    multiplier = np.zeros(
        N
    )


    if N % 2 == 0:

        multiplier[0] = 1.0

        multiplier[
            N // 2
        ] = 1.0

        multiplier[
            1:N // 2
        ] = 2.0


    else:

        multiplier[0] = 1.0

        multiplier[
            1:(N + 1) // 2
        ] = 2.0


    return np.fft.ifft(
        X
        *
        multiplier
    )


# ============================================================
# 7. MINIMUM-PHASE CHANNEL
# ============================================================

log_mag_shifted = np.fft.fftshift(
    np.log(
        H_mag
    )
)


analytic_log_mag = analytic_signal(
    log_mag_shifted
)


phase_min_shifted = (
    -np.imag(
        analytic_log_mag
    )
)


phase_min = np.fft.ifftshift(
    phase_min_shifted
)


# ------------------------------------------------------------
# Propagation delay
# ------------------------------------------------------------

propagation_delay = 1e-9


phase_delay = (
    -2.0
    *
    np.pi
    *
    freq
    *
    propagation_delay
)


H_complex = (
    H_mag
    *
    np.exp(
        1j
        *
        (
            phase_min
            +
            phase_delay
        )
    )
)


# ============================================================
# 8. CHANNEL IMPULSE RESPONSE
# ============================================================

h_time = np.real(
    np.fft.ifft(
        H_complex
    )
)


impulse_peak_index = int(
    np.argmax(
        np.abs(
            h_time
        )
    )
)


pre_samples = (
    4
    *
    sps
)


post_samples = (
    28
    *
    sps
)


start_idx = max(
    0,
    impulse_peak_index
    -
    pre_samples
)


end_idx = min(
    len(
        h_time
    ),
    impulse_peak_index
    +
    post_samples
)


h_channel = (
    h_time[
        start_idx:end_idx
    ].copy()
)


# Normalize DC gain
h_channel = (
    h_channel
    /
    np.sum(
        h_channel
    )
)


# ============================================================
# 9. CHANNEL PULSE RESPONSE
# ============================================================

tx_pulse = np.ones(
    sps
)


channel_pulse = np.convolve(
    h_channel,
    tx_pulse,
    mode="full"
)


main_cursor_index = int(
    np.argmax(
        np.abs(
            channel_pulse
        )
    )
)


main_cursor_value = (
    channel_pulse[
        main_cursor_index
    ]
)


# Nominal sampling reference.
#
# CDR will move away from this
# and settle at its own TED equilibrium.
best_phase_reference = 1.0


# ============================================================
# 10. PAM4 DATA
# ============================================================

np.random.seed(1)


tx_symbols = np.random.choice(
    levels,
    size=N_symbols
)


tx_waveform = np.repeat(
    tx_symbols,
    sps
)


# ============================================================
# 11. CHANNEL
# ============================================================

rx_channel = np.convolve(
    tx_waveform,
    h_channel,
    mode="full"
)


# ============================================================
# 12. AWGN
# ============================================================

np.random.seed(2)


noise = np.random.normal(
    0.0,
    noise_sigma,
    size=len(
        rx_channel
    )
)


rx_waveform = (
    rx_channel
    +
    noise
)


# ============================================================
# 13. RANDOM JITTER
# ============================================================

np.random.seed(3)


N_recovered_max = (
    N_symbols
    -
    2
    *
    guard_symbols
)


rj_unit_sequence = np.random.normal(
    0.0,
    1.0,
    size=N_recovered_max
)


# ============================================================
# 14. INTERPOLATOR
# ============================================================

def interp_sample(
    signal,
    position
):

    i0 = int(
        np.floor(
            position
        )
    )


    frac = (
        position
        -
        i0
    )


    if i0 < 0:

        return signal[0]


    if (
        i0 + 1
        >= len(
            signal
        )
    ):

        return signal[-1]


    return (
        signal[i0]
        +
        frac
        *
        (
            signal[i0 + 1]
            -
            signal[i0]
        )
    )


# ============================================================
# 15. PAM4 SLICER
# ============================================================

def pam4_slicer(x):

    if x < -2.0:

        return -3.0


    elif x < 0.0:

        return -1.0


    elif x < 2.0:

        return 1.0


    else:

        return 3.0


# ============================================================
# 16. MOVING AVERAGE
#
# Used ONLY for offline lock diagnostic
# under RJ / SJ.
# ============================================================

def moving_average(
    x,
    window
):

    kernel = (
        np.ones(
            window
        )
        /
        window
    )


    return np.convolve(
        x,
        kernel,
        mode="same"
    )


# ============================================================
# 17. SINUSOID AMPLITUDE ESTIMATOR
# ============================================================

def estimate_sine_amplitude(
    signal,
    frequency_Hz
):

    if frequency_Hz <= 0:

        return 0.0


    N = len(
        signal
    )


    n = np.arange(
        N
    )


    omega = (
        2.0
        *
        np.pi
        *
        frequency_Hz
        /
        baud_rate
    )


    X = np.column_stack([
        np.sin(
            omega * n
        ),
        np.cos(
            omega * n
        ),
        np.ones(
            N
        )
    ])


    coeff, _, _, _ = np.linalg.lstsq(
        X,
        signal,
        rcond=None
    )


    return np.sqrt(
        coeff[0] ** 2
        +
        coeff[1] ** 2
    )


# ============================================================
# 18. SECOND-ORDER CDR
# ============================================================

phase_state = 0.0

freq_state = 0.0


# Frequency drift in samples / UI
injected_frequency_step = (
    sps
    *
    frequency_offset_ppm
    *
    1e-6
)


feedback_queue = deque()


ted_accumulator = 0.0

ted_count = 0


center_history = []

early_history = []

late_history = []

target_history = []


ted_history = []

freq_ppm_history = []

phase_state_history = []

residual_timing_history = []

rj_history = []

sj_history = []


start_symbol = guard_symbols


end_symbol = (
    N_symbols
    -
    guard_symbols
)


SJ_peak_UI = (
    SJ_UIpp
    /
    2.0
)


# ============================================================
# 19. MAIN CDR LOOP
# ============================================================

for local_n, k in enumerate(
    range(
        start_symbol,
        end_symbol
    )
):

    # --------------------------------------------------------
    # Frequency state advances phase every UI
    # --------------------------------------------------------

    phase_state += (
        freq_state
    )


    # --------------------------------------------------------
    # Process delayed loop updates
    # --------------------------------------------------------

    updated_queue = deque()


    while feedback_queue:

        remaining_delay, block_error = (
            feedback_queue.popleft()
        )


        remaining_delay -= 1


        if remaining_delay <= 0:

            # Second-order frequency integrator
            freq_state -= (
                Ki
                *
                block_error
            )


            # Proportional phase correction
            phase_state -= (
                Kp
                *
                block_error
            )


        else:

            updated_queue.append(
                (
                    remaining_delay,
                    block_error
                )
            )


    feedback_queue = (
        updated_queue
    )


    # --------------------------------------------------------
    # Quantized phase actuator
    # --------------------------------------------------------

    quantized_phase_state = (
        np.round(
            phase_state
            /
            phase_step
        )
        *
        phase_step
    )


    # --------------------------------------------------------
    # Random jitter
    # --------------------------------------------------------

    if RJ_UI_rms > 0:

        rj_UI = (
            RJ_UI_rms
            *
            rj_unit_sequence[
                local_n
            ]
        )

    else:

        rj_UI = 0.0


    rj_samples = (
        rj_UI
        *
        sps
    )


    # --------------------------------------------------------
    # Sinusoidal jitter
    # --------------------------------------------------------

    if (
        SJ_UIpp > 0
        and
        SJ_frequency_Hz > 0
    ):

        sj_UI = (
            SJ_peak_UI
            *
            np.sin(
                2.0
                *
                np.pi
                *
                SJ_frequency_Hz
                *
                (
                    local_n
                    /
                    baud_rate
                )
            )
        )

    else:

        sj_UI = 0.0


    sj_samples = (
        sj_UI
        *
        sps
    )


    # --------------------------------------------------------
    # Total injected clock timing
    # --------------------------------------------------------

    injected_phase = (
        initial_phase_error_samples
        +
        local_n
        *
        injected_frequency_step
        +
        rj_samples
        +
        sj_samples
    )


    # --------------------------------------------------------
    # Residual timing after CDR correction
    # --------------------------------------------------------

    residual_timing_samples = (
        injected_phase
        +
        quantized_phase_state
    )


    sample_position = (
        k
        *
        sps
        +
        main_cursor_index
        +
        best_phase_reference
        +
        residual_timing_samples
    )


    # --------------------------------------------------------
    # Early / center / late
    # --------------------------------------------------------

    early = interp_sample(
        rx_waveform,
        sample_position
        -
        delta
    )


    center = interp_sample(
        rx_waveform,
        sample_position
    )


    late = interp_sample(
        rx_waveform,
        sample_position
        +
        delta
    )


    # --------------------------------------------------------
    # Normalize against channel main cursor
    # --------------------------------------------------------

    early_norm = (
        early
        /
        main_cursor_value
    )


    center_norm = (
        center
        /
        main_cursor_value
    )


    late_norm = (
        late
        /
        main_cursor_value
    )


    # --------------------------------------------------------
    # Early-Late TED
    # --------------------------------------------------------

    ted_decision = pam4_slicer(
        center_norm
    )


    ted_error = (
        ted_decision
        *
        (
            early_norm
            -
            late_norm
        )
    )


    ted_accumulator += (
        ted_error
    )


    ted_count += 1


    # --------------------------------------------------------
    # 32-UI block update
    # --------------------------------------------------------

    if ted_count >= block_size:

        feedback_queue.append(
            (
                feedback_latency,
                ted_accumulator
            )
        )


        ted_accumulator = 0.0

        ted_count = 0


    # --------------------------------------------------------
    # Store
    # --------------------------------------------------------

    center_history.append(
        center_norm
    )


    early_history.append(
        early_norm
    )


    late_history.append(
        late_norm
    )


    target_history.append(
        tx_symbols[k]
    )


    ted_history.append(
        ted_error
    )


    freq_ppm_history.append(
        (
            freq_state
            /
            sps
        )
        *
        1e6
    )


    phase_state_history.append(
        quantized_phase_state
    )


    residual_timing_history.append(
        residual_timing_samples
        /
        sps
    )


    rj_history.append(
        rj_UI
    )


    sj_history.append(
        sj_UI
    )


# ============================================================
# 20. ARRAYS
# ============================================================

center_history = np.array(
    center_history
)


early_history = np.array(
    early_history
)


late_history = np.array(
    late_history
)


target_history = np.array(
    target_history
)


ted_history = np.array(
    ted_history
)


freq_ppm_history = np.array(
    freq_ppm_history
)


phase_state_history = np.array(
    phase_state_history
)


residual_timing_history = np.array(
    residual_timing_history
)


rj_history = np.array(
    rj_history
)


sj_history = np.array(
    sj_history
)


# ============================================================
# 21. OFFLINE LOCK DIAGNOSTIC
#
# Important:
#
# A realistic asymmetric channel may create
# non-zero TED equilibrium timing bias.
#
# Therefore:
#
#   lock != residual timing = 0
#
# Lock is defined as convergence toward
# the final timing + frequency operating point.
#
# This is an OFFLINE simulation diagnostic.
# It is NOT part of the actual CDR controller.
# ============================================================


# ------------------------------------------------------------
# If SJ exists, smooth approximately one SJ period.
#
# Otherwise:
#
#   256 UI smoothing under RJ
#
#   or no smoothing for clean baseline.
# ------------------------------------------------------------

if (
    SJ_frequency_Hz > 0
    and
    SJ_UIpp > 0
):

    sj_period_UI = (
        baud_rate
        /
        SJ_frequency_Hz
    )


    lock_average_window = int(
        max(
            256,
            round(
                sj_period_UI
            )
        )
    )


elif RJ_UI_rms > 0:

    lock_average_window = 256


else:

    lock_average_window = 1


if lock_average_window > 1:

    timing_for_lock = moving_average(
        residual_timing_history,
        lock_average_window
    )


    frequency_for_lock = moving_average(
        freq_ppm_history,
        lock_average_window
    )


else:

    timing_for_lock = (
        residual_timing_history.copy()
    )


    frequency_for_lock = (
        freq_ppm_history.copy()
    )


# ------------------------------------------------------------
# Final steady reference
# ------------------------------------------------------------

lock_reference_window = min(
    30000,
    len(
        residual_timing_history
    )
)


timing_reference_UI = np.mean(
    timing_for_lock[
        -lock_reference_window:
    ]
)


frequency_reference_ppm = np.mean(
    frequency_for_lock[
        -lock_reference_window:
    ]
)


# ------------------------------------------------------------
# Lock window
# ------------------------------------------------------------

lock_timing_tolerance_UI = 0.05


if SCENARIO == "combined":

    lock_frequency_tolerance_ppm = 15.0

else:

    lock_frequency_tolerance_ppm = 10.0


lock_window = 256


inside_lock = (
    (
        np.abs(
            timing_for_lock
            -
            timing_reference_UI
        )
        <
        lock_timing_tolerance_UI
    )
    &
    (
        np.abs(
            frequency_for_lock
            -
            frequency_reference_ppm
        )
        <
        lock_frequency_tolerance_ppm
    )
)


lock_index = None

run_length = 0


search_start = (
    lock_average_window
)


search_end = (
    len(
        inside_lock
    )
    -
    lock_average_window
)


for i in range(
    search_start,
    search_end
):

    if inside_lock[i]:

        run_length += 1


        if (
            run_length
            >=
            lock_window
        ):

            lock_index = (
                i
                -
                lock_window
                +
                1
            )

            break


    else:

        run_length = 0


if lock_index is None:

    raise RuntimeError(
        "CDR lock was not detected."
    )


lock_time_ns = (
    lock_index
    /
    baud_rate
    *
    1e9
)


# ============================================================
# 22. RECEIVER BRING-UP TIMELINE
# ============================================================

eq_settle_after_lock = 2000


ffe_start = (
    lock_index
    +
    eq_settle_after_lock
)


ffe_end = (
    ffe_start
    +
    ffe_training_length
)


dfe_start = (
    ffe_end
)


dfe_end = (
    dfe_start
    +
    dfe_training_length
)


dd_start = (
    dfe_end
)


dd_end = (
    dd_start
    +
    dd_length
)


if (
    dd_end
    +
    10000
    >=
    len(
        center_history
    )
):

    raise RuntimeError(
        "Not enough symbols after acquisition."
    )


# ============================================================
# 23. FFE TRAINING
#
# 2-tap:
#
# y[n] =
#
# x[n]
#
# +
#
# w1*x[n-1]
#
# Hardware constraint:
#
# <= 0.3 dB shape-noise budget
# ============================================================

w1 = 0.0


ffe_training_history = np.zeros(
    ffe_training_length
)


ffe_training_error = np.zeros(
    ffe_training_length
)


for i, n in enumerate(
    range(
        ffe_start,
        ffe_end
    )
):

    x_previous = (
        center_history[
            n - 1
        ]
    )


    y = (
        center_history[n]
        +
        w1
        *
        x_previous
    )


    desired = (
        target_history[n]
    )


    error = (
        desired
        -
        y
    )


    w1 += (
        mu_ffe_train
        *
        error
        *
        x_previous
    )


    w1 = np.clip(
        w1,
        -ffe_w1_limit,
        ffe_w1_limit
    )


    ffe_training_history[i] = (
        w1
    )


    ffe_training_error[i] = (
        error
    )


ffe_w1_after_training = (
    w1
)


# ============================================================
# 24. BUILD TRAINED FFE STREAM
# ============================================================

ffe_output = np.zeros(
    len(
        center_history
    )
)


ffe_output[0] = (
    center_history[0]
)


for n in range(
    1,
    len(
        center_history
    )
):

    ffe_output[n] = (
        center_history[n]
        +
        ffe_w1_after_training
        *
        center_history[
            n - 1
        ]
    )


# ============================================================
# 25. FFE GAIN CALIBRATION
# ============================================================

ffe_training_cluster_means = []


for level in levels:

    mask = (
        target_history[
            ffe_start:
            ffe_end
        ]
        ==
        level
    )


    values = (
        ffe_output[
            ffe_start:
            ffe_end
        ][
            mask
        ]
    )


    ffe_training_cluster_means.append(
        np.mean(
            values
        )
    )


ffe_training_cluster_means = np.array(
    ffe_training_cluster_means
)


ffe_gain = (
    (
        ffe_training_cluster_means[3]
        -
        ffe_training_cluster_means[0]
    )
    /
    6.0
)


ffe_output_norm = (
    ffe_output
    /
    ffe_gain
)


# ============================================================
# 26. DFE TRAINING
#
# Training uses known previous TX symbols.
#
# This prevents decision-error propagation
# during initial coefficient learning.
# ============================================================

dfe_taps = np.zeros(
    3
)


dfe_training_history = np.zeros(
    (
        dfe_training_length,
        3
    )
)


dfe_training_error = np.zeros(
    dfe_training_length
)


for i, n in enumerate(
    range(
        dfe_start,
        dfe_end
    )
):

    if i < dfe_switch:

        mu_now = (
            mu_dfe_fast
        )


    else:

        mu_now = (
            mu_dfe_slow
        )


    past_symbols = np.array([
        target_history[
            n - 1
        ],
        target_history[
            n - 2
        ],
        target_history[
            n - 3
        ]
    ])


    y = (
        ffe_output_norm[n]
        -
        np.dot(
            dfe_taps,
            past_symbols
        )
    )


    desired = (
        target_history[n]
    )


    error = (
        desired
        -
        y
    )


    dfe_taps = (
        dfe_taps
        -
        mu_now
        *
        error
        *
        past_symbols
    )


    dfe_training_history[i] = (
        dfe_taps
    )


    dfe_training_error[i] = (
        error
    )


dfe_after_training = (
    dfe_taps.copy()
)


# ============================================================
# 27. JOINT DECISION-DIRECTED TRACKING
#
# CDR continues operating.
#
# FFE:
#
#   low-speed DD
#
# DFE:
#
#   low-speed DD
#
# ============================================================

w1_dd = (
    ffe_w1_after_training
)


dfe_dd = (
    dfe_after_training.copy()
)


ffe_dd_history = np.zeros(
    dd_length
)


dfe_dd_history = np.zeros(
    (
        dd_length,
        3
    )
)


dd_output = np.zeros(
    dd_length
)


dd_decisions = np.zeros(
    dd_length
)


dd_error_mask = np.zeros(
    dd_length,
    dtype=bool
)


ffe_limit_hit = np.zeros(
    dd_length,
    dtype=bool
)


# Seed feedback with last correct training symbols
decision_history = [
    target_history[
        dd_start - 1
    ],
    target_history[
        dd_start - 2
    ],
    target_history[
        dd_start - 3
    ]
]


for i, n in enumerate(
    range(
        dd_start,
        dd_end
    )
):

    # --------------------------------------------------------
    # FFE
    # --------------------------------------------------------

    ffe_y = (
        center_history[n]
        +
        w1_dd
        *
        center_history[
            n - 1
        ]
    )


    ffe_y_norm = (
        ffe_y
        /
        ffe_gain
    )


    # --------------------------------------------------------
    # DFE
    # --------------------------------------------------------

    feedback_vector = np.array([
        decision_history[0],
        decision_history[1],
        decision_history[2]
    ])


    y = (
        ffe_y_norm
        -
        np.dot(
            dfe_dd,
            feedback_vector
        )
    )


    # --------------------------------------------------------
    # Decision
    # --------------------------------------------------------

    decision = pam4_slicer(
        y
    )


    # --------------------------------------------------------
    # Decision-directed error
    # --------------------------------------------------------

    dd_error = (
        decision
        -
        y
    )


    # --------------------------------------------------------
    # FFE DD update
    # --------------------------------------------------------

    w1_candidate = (
        w1_dd
        +
        mu_ffe_dd
        *
        dd_error
        *
        (
            center_history[
                n - 1
            ]
            /
            ffe_gain
        )
    )


    w1_clipped = np.clip(
        w1_candidate,
        -ffe_w1_limit,
        ffe_w1_limit
    )


    ffe_limit_hit[i] = (
        w1_candidate
        !=
        w1_clipped
    )


    w1_dd = (
        w1_clipped
    )


    # --------------------------------------------------------
    # DFE DD update
    # --------------------------------------------------------

    dfe_dd = (
        dfe_dd
        -
        mu_dfe_dd
        *
        dd_error
        *
        feedback_vector
    )


    # --------------------------------------------------------
    # Store DD diagnostics
    # --------------------------------------------------------

    dd_output[i] = (
        y
    )


    dd_decisions[i] = (
        decision
    )


    dd_error_mask[i] = (
        decision
        !=
        target_history[n]
    )


    ffe_dd_history[i] = (
        w1_dd
    )


    dfe_dd_history[i] = (
        dfe_dd
    )


    # --------------------------------------------------------
    # Real DFE feedback
    #
    # Uses receiver's own decisions.
    # --------------------------------------------------------

    decision_history = [
        decision,
        decision_history[0],
        decision_history[1]
    ]


# ============================================================
# 28. FINAL OPERATING POINT
# ============================================================

ffe_w1_final = (
    w1_dd
)


dfe_taps_final = (
    dfe_dd.copy()
)


ffe_noise_penalty_db = (
    10.0
    *
    np.log10(
        1.0
        +
        ffe_w1_final ** 2
    )
)


# ============================================================
# 29. DD ERROR STATISTICS
# ============================================================

dd_errors = int(
    np.sum(
        dd_error_mask
    )
)


dd_observed_ser = (
    dd_errors
    /
    dd_length
)


longest_dd_burst = 0

current_burst = 0


for error in dd_error_mask:

    if error:

        current_burst += 1


        longest_dd_burst = max(
            longest_dd_burst,
            current_burst
        )


    else:

        current_burst = 0


# ============================================================
# 30. FINAL FREEZE VALIDATION
#
# Adaptation is now frozen.
# DFE feedback uses actual detected decisions.
# ============================================================

validation_start = (
    dd_end
    +
    100
)


validation_end = (
    len(
        center_history
    )
    -
    100
)


N_validation = (
    validation_end
    -
    validation_start
)


validation_output = np.zeros(
    N_validation
)


validation_decisions = np.zeros(
    N_validation
)


# Seed from DD output
decision_history = [
    dd_decisions[-1],
    dd_decisions[-2],
    dd_decisions[-3]
]


for i, n in enumerate(
    range(
        validation_start,
        validation_end
    )
):

    # --------------------------------------------------------
    # Frozen FFE
    # --------------------------------------------------------

    ffe_y = (
        center_history[n]
        +
        ffe_w1_final
        *
        center_history[
            n - 1
        ]
    )


    ffe_y_norm = (
        ffe_y
        /
        ffe_gain
    )


    # --------------------------------------------------------
    # Frozen DFE
    # --------------------------------------------------------

    feedback_vector = np.array([
        decision_history[0],
        decision_history[1],
        decision_history[2]
    ])


    y = (
        ffe_y_norm
        -
        np.dot(
            dfe_taps_final,
            feedback_vector
        )
    )


    decision = pam4_slicer(
        y
    )


    validation_output[i] = (
        y
    )


    validation_decisions[i] = (
        decision
    )


    decision_history = [
        decision,
        decision_history[0],
        decision_history[1]
    ]


validation_targets = (
    target_history[
        validation_start:
        validation_end
    ]
)


# ============================================================
# 31. FINAL ERROR STATISTICS
# ============================================================

validation_error_mask = (
    validation_decisions
    !=
    validation_targets
)


validation_errors = int(
    np.sum(
        validation_error_mask
    )
)


validation_observed_ser = (
    validation_errors
    /
    len(
        validation_targets
    )
)


longest_validation_burst = 0

current_burst = 0


for error in validation_error_mask:

    if error:

        current_burst += 1


        longest_validation_burst = max(
            longest_validation_burst,
            current_burst
        )


    else:

        current_burst = 0


# ============================================================
# 32. FINAL PAM4 CLUSTER STATISTICS
# ============================================================

cluster_means = []

cluster_stds = []


for level in levels:

    values = (
        validation_output[
            validation_targets
            ==
            level
        ]
    )


    cluster_means.append(
        np.mean(
            values
        )
    )


    cluster_stds.append(
        np.std(
            values
        )
    )


cluster_means = np.array(
    cluster_means
)


cluster_stds = np.array(
    cluster_stds
)


eye_quality = []


for i in range(
    3
):

    separation = (
        cluster_means[
            i + 1
        ]
        -
        cluster_means[
            i
        ]
    )


    spread = (
        cluster_stds[i]
        +
        cluster_stds[
            i + 1
        ]
    )


    eye_quality.append(
        separation
        /
        max(
            spread,
            1e-12
        )
    )


eye_quality = np.array(
    eye_quality
)


worst_eye_quality = np.min(
    eye_quality
)


# ============================================================
# 33. FINAL CDR STATISTICS
# ============================================================

validation_timing = (
    residual_timing_history[
        validation_start:
        validation_end
    ]
)


validation_frequency = (
    freq_ppm_history[
        validation_start:
        validation_end
    ]
)


timing_bias_UI = np.mean(
    validation_timing
)


timing_jitter_rms_UI = np.std(
    validation_timing
)


frequency_mean_ppm = np.mean(
    validation_frequency
)


frequency_std_ppm = np.std(
    validation_frequency
)


# ============================================================
# 34. JITTER STATISTICS
# ============================================================

validation_RJ = (
    rj_history[
        validation_start:
        validation_end
    ]
)


validation_SJ = (
    sj_history[
        validation_start:
        validation_end
    ]
)


measured_RJ_UI = np.std(
    validation_RJ
)


if (
    SJ_frequency_Hz > 0
    and
    SJ_UIpp > 0
):

    input_sj_amplitude = estimate_sine_amplitude(
        validation_SJ,
        SJ_frequency_Hz
    )


    residual_sj_amplitude = estimate_sine_amplitude(
        validation_timing,
        SJ_frequency_Hz
    )


    H_res = (
        residual_sj_amplitude
        /
        max(
            input_sj_amplitude,
            1e-12
        )
    )


    H_res_dB = (
        20.0
        *
        np.log10(
            max(
                H_res,
                1e-12
            )
        )
    )


else:

    input_sj_amplitude = 0.0

    residual_sj_amplitude = 0.0

    H_res = 0.0

    H_res_dB = 0.0


# ============================================================
# 35. UI SLIP DIAGNOSTIC
# ============================================================

ui_slip_samples = int(
    np.sum(
        np.abs(
            validation_timing
            -
            timing_bias_UI
        )
        >=
        0.5
    )
)


# ============================================================
# 36. DD COEFFICIENT STABILITY
# ============================================================

late_window = min(
    10000,
    dd_length
)


ffe_late_mean = np.mean(
    ffe_dd_history[
        -late_window:
    ]
)


ffe_late_std = np.std(
    ffe_dd_history[
        -late_window:
    ]
)


dfe_late_mean = np.mean(
    dfe_dd_history[
        -late_window:
    ],
    axis=0
)


dfe_late_std = np.std(
    dfe_dd_history[
        -late_window:
    ],
    axis=0
)


ffe_limit_hit_rate = np.mean(
    ffe_limit_hit
)


# ============================================================
# 37. TRAINING MSE
# ============================================================

mse_window = 2000


ffe_early_mse = np.mean(
    ffe_training_error[
        :mse_window
    ] ** 2
)


ffe_late_mse = np.mean(
    ffe_training_error[
        -mse_window:
    ] ** 2
)


dfe_early_mse = np.mean(
    dfe_training_error[
        :mse_window
    ] ** 2
)


dfe_late_mse = np.mean(
    dfe_training_error[
        -mse_window:
    ] ** 2
)


# ============================================================
# 38. PRINT FINAL PROJECT SUMMARY
# ============================================================

print()

print(
    "=" * 116
)

print(
    "FINAL 56-GBd PAM4 CDR + ADAPTIVE EQ RECEIVER"
)

print(
    "=" * 116
)

print()


print(
    "---------------- TEST SCENARIO ----------------"
)

print()

print(
    "Scenario =",
    SCENARIO
)

print(
    "Frequency offset =",
    frequency_offset_ppm,
    "ppm"
)

print(
    "AWGN sigma =",
    noise_sigma
)

print(
    "RJ =",
    RJ_UI_rms,
    "UI RMS"
)

print(
    "SJ frequency =",
    SJ_frequency_Hz / 1e6,
    "MHz"
)

print(
    "SJ amplitude =",
    SJ_UIpp,
    "UIpp"
)

print()


print(
    "---------------- FINAL CDR ----------------"
)

print()

print(
    "Kp =",
    Kp
)

print(
    "Ki =",
    Ki
)

print(
    "TED block =",
    block_size,
    "UI"
)

print(
    "Feedback latency =",
    feedback_latency,
    "UI"
)

print(
    "Phase resolution =",
    phase_step / sps,
    "UI"
)

print()

print(
    "Detected lock time =",
    lock_time_ns,
    "ns"
)

print(
    "Steady timing equilibrium =",
    timing_reference_UI,
    "UI"
)

print()

print(
    "Frequency mean =",
    frequency_mean_ppm,
    "ppm"
)

print(
    "Expected correction =",
    -frequency_offset_ppm,
    "ppm"
)

print(
    "Frequency std =",
    frequency_std_ppm,
    "ppm"
)

print()

print(
    "Timing bias =",
    timing_bias_UI,
    "UI"
)

print(
    "Timing jitter RMS around steady point =",
    timing_jitter_rms_UI,
    "UI"
)

print()

print(
    "Measured RJ =",
    measured_RJ_UI,
    "UI RMS"
)

if SJ_UIpp > 0:

    print(
        "SJ residual Hres =",
        H_res
    )

    print(
        "SJ residual =",
        H_res_dB,
        "dB"
    )

print()

print(
    "UI slip samples =",
    ui_slip_samples
)

print()


print(
    "---------------- FFE TRAINING ----------------"
)

print()

print(
    "Hardware noise budget =",
    ffe_noise_budget_db,
    "dB"
)

print(
    "w1 hardware limit =",
    ffe_w1_limit
)

print()

print(
    "FFE after training =",
    np.array([
        1.0,
        ffe_w1_after_training
    ])
)

print(
    "FFE early MSE =",
    ffe_early_mse
)

print(
    "FFE late MSE =",
    ffe_late_mse
)

print()


print(
    "---------------- DFE TRAINING ----------------"
)

print()

print(
    "DFE after training =",
    dfe_after_training
)

print(
    "DFE early MSE =",
    dfe_early_mse
)

print(
    "DFE late MSE =",
    dfe_late_mse
)

print()


print(
    "---------------- JOINT DD ----------------"
)

print()

print(
    "FFE final =",
    np.array([
        1.0,
        ffe_w1_final
    ])
)

print(
    "FFE shape-noise penalty =",
    ffe_noise_penalty_db,
    "dB"
)

print(
    "FFE hardware-limit hit rate =",
    ffe_limit_hit_rate
)

print()

print(
    "DFE final =",
    dfe_taps_final
)

print(
    "DFE tap magnitude sum =",
    np.sum(
        np.abs(
            dfe_taps_final
        )
    )
)

print()

print(
    "FFE late DD mean =",
    ffe_late_mean
)

print(
    "FFE late DD std =",
    ffe_late_std
)

print()

print(
    "DFE late DD mean =",
    dfe_late_mean
)

print(
    "DFE late DD std =",
    dfe_late_std
)

print()

print(
    "DD observed errors =",
    dd_errors,
    "/",
    dd_length
)

print(
    "DD observed SER =",
    dd_observed_ser
)

print(
    "Longest DD error burst =",
    longest_dd_burst
)

print()


print(
    "---------------- FINAL VALIDATION ----------------"
)

print()

print(
    "Validation symbols =",
    len(
        validation_targets
    )
)

print()

print(
    "Cluster means =",
    cluster_means
)

print(
    "Cluster std =",
    cluster_stds
)

print()

print(
    "Eye quality =",
    eye_quality
)

print(
    "Worst eye quality =",
    worst_eye_quality
)

print()

print(
    "Observed errors =",
    validation_errors,
    "/",
    len(
        validation_targets
    )
)

print(
    "Observed SER =",
    validation_observed_ser
)

print(
    "Longest validation error burst =",
    longest_validation_burst
)

print()

print(
    "=" * 116
)

print()

print(
    "NOTE:"
)

print(
    "Zero observed errors means zero errors were observed"
)

print(
    "in this finite simulation run."
)

print(
    "It does NOT imply true SER = 0."
)

print()


# ============================================================
# 39. PLOT - CHANNEL FREQUENCY RESPONSE
# ============================================================

positive_frequency = (
    (freq >= 0)
    &
    (freq <= 40e9)
)


plt.figure()


plt.plot(
    freq[
        positive_frequency
    ]
    /
    1e9,
    20.0
    *
    np.log10(
        H_mag[
            positive_frequency
        ]
    )
)


plt.axvline(
    baud_rate / 2 / 1e9,
    linestyle="--",
    label="Nyquist"
)


plt.xlabel(
    "Frequency (GHz)"
)

plt.ylabel(
    "Magnitude (dB)"
)

plt.title(
    "Final Project - Realistic Channel"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# 40. PLOT - CDR FREQUENCY TRACKING
# ============================================================

time_ns = (
    np.arange(
        len(
            freq_ppm_history
        )
    )
    /
    baud_rate
    *
    1e9
)


plt.figure()


plt.plot(
    time_ns,
    freq_ppm_history
)


plt.axhline(
    -frequency_offset_ppm,
    linestyle="--",
    label="Expected correction"
)


plt.xlabel(
    "Time (ns)"
)

plt.ylabel(
    "Frequency state (ppm)"
)

plt.title(
    "Final Project - Second-Order CDR Frequency Tracking"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# 41. PLOT - CDR TIMING FULL RUN
# ============================================================

plt.figure()


plt.plot(
    time_ns,
    residual_timing_history
)


plt.axhline(
    timing_reference_UI,
    linestyle="--",
    label="Steady timing equilibrium"
)


plt.xlabel(
    "Time (ns)"
)

plt.ylabel(
    "Residual timing (UI)"
)

plt.title(
    "Final Project - Residual Timing"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# 42. PLOT - ACQUISITION ZOOM
# ============================================================

zoom_ns = 120.0


zoom_mask = (
    time_ns
    <=
    zoom_ns
)


plt.figure()


plt.plot(
    time_ns[
        zoom_mask
    ],
    residual_timing_history[
        zoom_mask
    ]
)


plt.axhline(
    timing_reference_UI,
    linestyle="--",
    label="Steady timing equilibrium"
)


plt.axvline(
    lock_time_ns,
    linestyle="--",
    label="Detected lock"
)


plt.xlabel(
    "Time (ns)"
)

plt.ylabel(
    "Residual timing (UI)"
)

plt.title(
    "Final Project - CDR Acquisition Zoom"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# 43. PLOT - FFE TRAINING
# ============================================================

plt.figure()


plt.plot(
    ffe_training_history
)


plt.axhline(
    -ffe_w1_limit,
    linestyle="--",
    label="Hardware limit"
)


plt.xlabel(
    "FFE training symbol"
)

plt.ylabel(
    "FFE w1"
)

plt.title(
    "Final Project - FFE Training"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# 44. PLOT - DFE TRAINING
# ============================================================

plt.figure()


plt.plot(
    dfe_training_history[:, 0],
    label="b1"
)


plt.plot(
    dfe_training_history[:, 1],
    label="b2"
)


plt.plot(
    dfe_training_history[:, 2],
    label="b3"
)


plt.axvline(
    dfe_switch,
    linestyle="--",
    label="Fast -> Slow"
)


plt.xlabel(
    "DFE training symbol"
)

plt.ylabel(
    "DFE coefficient"
)

plt.title(
    "Final Project - DFE Training"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# 45. PLOT - JOINT DD FFE
# ============================================================

plt.figure()


plt.plot(
    ffe_dd_history
)


plt.axhline(
    -ffe_w1_limit,
    linestyle="--",
    label="Hardware limit"
)


plt.xlabel(
    "DD symbol"
)

plt.ylabel(
    "FFE w1"
)

plt.title(
    "Final Project - FFE Decision-Directed Tracking"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# 46. PLOT - JOINT DD DFE
# ============================================================

plt.figure()


plt.plot(
    dfe_dd_history[:, 0],
    label="b1"
)


plt.plot(
    dfe_dd_history[:, 1],
    label="b2"
)


plt.plot(
    dfe_dd_history[:, 2],
    label="b3"
)


plt.xlabel(
    "DD symbol"
)

plt.ylabel(
    "DFE coefficient"
)

plt.title(
    "Final Project - DFE Decision-Directed Tracking"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# 47. PLOT - FINAL PAM4 CLUSTERS
# ============================================================

plt.figure()


for level in levels:

    values = (
        validation_output[
            validation_targets
            ==
            level
        ]
    )


    plt.hist(
        values,
        bins=120,
        alpha=0.4,
        density=True,
        label=(
            "TX "
            +
            str(
                int(
                    level
                )
            )
        )
    )


plt.axvline(
    -2.0,
    linestyle="--"
)


plt.axvline(
    0.0,
    linestyle="--"
)


plt.axvline(
    2.0,
    linestyle="--"
)


plt.xlabel(
    "Final receiver output"
)

plt.ylabel(
    "Density"
)

plt.title(
    "Final Project - PAM4 After CDR + Adaptive FFE/DFE"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()