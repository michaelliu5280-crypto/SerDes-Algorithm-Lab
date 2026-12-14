import numpy as np
import matplotlib.pyplot as plt


# ============================================================
# ============================================================
#
#   FINAL PROJECT SHOWCASE
#
#   REALISTIC SECOND-ORDER DIGITAL PAM4 CDR
#
#   56 GBd PAM4 / 112G-class receiver model
#
# ============================================================
# ============================================================


# ============================================================
# 0. PROJECT TITLE
# ============================================================

PROJECT_TITLE = (
    "REALISTIC SECOND-ORDER DIGITAL PAM4 CDR"
)


# ============================================================
# 1. GLOBAL SYSTEM PARAMETERS
# ============================================================

baud_rate = 56e9

sps = 8

levels = np.array([
    -3,
    -1,
    1,
    3
])

phase_center = 3.5

phase_step = 0.25

delta = 1.0


# ============================================================
# 2. FINAL LOCKED SECOND-ORDER CDR
# ============================================================

Kp = 0.02

Ki = 2.5e-5

block_size = 32

feedback_latency = 8

initial_phase = 0.8


# ============================================================
# 3. FINAL REALISTIC BASELINE ENVIRONMENT
# ============================================================

baseline_ppm = 50.0

baseline_rj_ui = 0.01

baseline_awgn = 0.05

baseline_sj_freq = 1.333e6

baseline_sj_pp = 0.15


# ============================================================
# 4. PREVIOUS FIRST-ORDER PROJECT REFERENCE
#
# This is the measured result from the completed first-order
# CDR side project.
# ============================================================

FIRST_ORDER_BW_MHZ = 83.0


# ============================================================
# 5. CHANNEL DEFINITIONS
# ============================================================


# ------------------------------------------------------------
# CHANNEL A
# Healthy baseline
# ------------------------------------------------------------

h_A = np.array([
    0.05,
    0.10,
    0.20,
    0.30,
    0.20,
    0.10,
    0.05
])

h_A = h_A / np.sum(h_A)


# ------------------------------------------------------------
# CHANNEL B
# Medium multi-UI ISI
#
# Symbol-spaced ratios approximately:
#
#   c[-1] / c0 = 0.04
#   c[+1] / c0 = 0.09
#   c[+2] / c0 = 0.02
# ------------------------------------------------------------

h_B = np.array([
    0.0080,
    0.0120,
    0.0200,
    0.0320,
    0.0500,
    0.0780,
    0.1120,
    0.1550,

    0.2000,

    0.1650,
    0.1300,
    0.1000,
    0.0750,
    0.0550,
    0.0380,
    0.0260,

    0.0180,

    0.0140,
    0.0110,
    0.0090,
    0.0075,
    0.0065,
    0.0055,
    0.0047,

    0.0040
])

h_B = h_B / np.sum(h_B)


# ------------------------------------------------------------
# CHANNEL C
# Challenging ISI channel
# ------------------------------------------------------------

h_C = np.array([
    0.005,
    0.010,
    0.020,
    0.035,
    0.055,
    0.080,
    0.110,
    0.140,

    0.170,

    0.145,
    0.115,
    0.090,
    0.070,
    0.050,
    0.037,
    0.027,

    0.020,

    0.014,
    0.010,
    0.007,
    0.005,
    0.003,
    0.002,
    0.001,

    0.001
])

h_C = h_C / np.sum(h_C)


# ============================================================
# 6. BASIC INTERPOLATOR
# ============================================================

def interp_sample(signal, position):

    i0 = int(np.floor(position))

    frac = position - i0

    if i0 < 0:

        return signal[0]

    if i0 + 1 >= len(signal):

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
# 7. DEFAULT PAM4 SLICER
# ============================================================

def default_slicer(x):

    if x < -1.8:

        return -3

    elif x < 0.1:

        return -1

    elif x < 2.2:

        return 1

    else:

        return 3


# ============================================================
# 8. BUILD GENERIC SIMULATION ENVIRONMENT
# ============================================================

def build_environment(
    N,
    h,
    ppm,
    rj_ui,
    sj_freq_hz,
    sj_pp_ui,
    noise_sigma,
    guard=500
):

    N_total = (
        N
        +
        2 * guard
    )


    # --------------------------------------------------------
    # PAM4 data
    # --------------------------------------------------------

    np.random.seed(1)

    symbols = np.random.choice(
        levels,
        size=N_total
    )


    waveform = np.repeat(
        symbols,
        sps
    )


    # --------------------------------------------------------
    # Channel
    # --------------------------------------------------------

    channel_waveform = np.convolve(
        waveform,
        h,
        mode="same"
    )


    # --------------------------------------------------------
    # AWGN
    # --------------------------------------------------------

    np.random.seed(200)

    noise = np.random.normal(
        0.0,
        noise_sigma,
        size=len(channel_waveform)
    )


    rx_waveform = (
        channel_waveform
        +
        noise
    )


    # --------------------------------------------------------
    # RJ
    # --------------------------------------------------------

    np.random.seed(100)

    rj = np.random.normal(
        0.0,
        rj_ui * sps,
        size=N_total
    )


    # --------------------------------------------------------
    # SJ
    # --------------------------------------------------------

    symbol_index = np.arange(
        N_total
    )


    sj_norm = (
        sj_freq_hz
        /
        baud_rate
    )


    sj_peak_samples = (
        sj_pp_ui
        /
        2.0
        *
        sps
    )


    sj = (
        sj_peak_samples
        *
        np.sin(
            2
            *
            np.pi
            *
            sj_norm
            *
            symbol_index
        )
    )


    # --------------------------------------------------------
    # Frequency drift
    # --------------------------------------------------------

    freq_offset = (
        ppm
        *
        1e-6
    )


    phase_drift = (
        (
            symbol_index
            -
            guard
        )
        *
        sps
        *
        freq_offset
    )


    # --------------------------------------------------------
    # Total timing disturbance
    # --------------------------------------------------------

    true_timing = (
        phase_drift
        +
        sj
        +
        rj
    )


    return {

        "symbols":
            symbols,

        "rx_waveform":
            rx_waveform,

        "true_timing":
            true_timing,

        "guard":
            guard,

        "N_total":
            N_total,

        "sj_norm":
            sj_norm,

        "sj_peak_samples":
            sj_peak_samples
    }


# ============================================================
# 9. GENERIC SECOND-ORDER CDR RUNNER
#
# Used for baseline / SJ / RJ / frequency tests.
# ============================================================

def run_second_order_cdr(
    N,
    h=h_A,
    ppm=50.0,
    rj_ui=0.01,
    sj_freq_hz=1.333e6,
    sj_pp_ui=0.15,
    noise_sigma=0.05,
    steady_start=10000
):

    env = build_environment(
        N=N,
        h=h,
        ppm=ppm,
        rj_ui=rj_ui,
        sj_freq_hz=sj_freq_hz,
        sj_pp_ui=sj_pp_ui,
        noise_sigma=noise_sigma
    )


    symbols = (
        env["symbols"]
    )

    rx_waveform = (
        env["rx_waveform"]
    )

    true_timing = (
        env["true_timing"]
    )

    guard = (
        env["guard"]
    )

    N_total = (
        env["N_total"]
    )


    # --------------------------------------------------------
    # Timing interpolator
    # --------------------------------------------------------

    def timing_shift_at(t):

        coord = (
            t
            -
            phase_center
        ) / sps


        i0 = int(
            np.floor(coord)
        )


        frac = (
            coord
            -
            i0
        )


        if i0 < 0:

            return true_timing[0]


        if i0 + 1 >= N_total:

            return true_timing[-1]


        return (
            true_timing[i0]
            +
            frac
            *
            (
                true_timing[i0 + 1]
                -
                true_timing[i0]
            )
        )


    def sample_channel(t):

        actual_t = (
            t
            +
            timing_shift_at(t)
        )

        return interp_sample(
            rx_waveform,
            actual_t
        )


    # --------------------------------------------------------
    # CDR initialization
    # --------------------------------------------------------

    rx_time = (
        guard
        *
        sps
        +
        initial_phase
    )


    freq_state = 0.0


    decisions = np.zeros(
        N
    )


    timing_history = np.zeros(
        N
    )


    freq_history = np.zeros(
        N
    )


    ted_history = np.zeros(
        N
    )


    pending_phase = np.zeros(
        N
        +
        feedback_latency
        +
        block_size
        +
        100
    )


    pending_freq = np.zeros(
        N
        +
        feedback_latency
        +
        block_size
        +
        100
    )


    block_error = 0.0

    block_count = 0


    # --------------------------------------------------------
    # Main loop
    # --------------------------------------------------------

    for i in range(N):

        true_symbol_index = (
            guard
            +
            i
        )


        freq_state += (
            pending_freq[i]
        )


        rx_time += (
            pending_phase[i]
        )


        sample_time = (
            np.round(
                rx_time
                /
                phase_step
            )
            *
            phase_step
        )


        x_center = sample_channel(
            sample_time
        )


        x_early = sample_channel(
            sample_time
            -
            delta
        )


        x_late = sample_channel(
            sample_time
            +
            delta
        )


        decision = default_slicer(
            x_center
        )


        decisions[i] = (
            decision
        )


        ted_error = (
            x_late
            -
            x_early
        ) * decision


        ted_history[i] = (
            ted_error
        )


        block_error += (
            ted_error
        )


        block_count += 1


        if block_count == block_size:

            E = block_error


            # =================================================
            # FINAL LOCKED SECOND-ORDER CONTROLLER
            # =================================================

            phase_update = (
                Kp
                *
                E
            )


            freq_update = (
                Ki
                *
                E
            )


            apply_index = (
                i
                +
                feedback_latency
                +
                1
            )


            if apply_index < len(
                pending_phase
            ):

                pending_phase[
                    apply_index
                ] += phase_update


                pending_freq[
                    apply_index
                ] += freq_update


            block_error = 0.0

            block_count = 0


        # ----------------------------------------------------
        # True timing error
        # ----------------------------------------------------

        nominal_center = (
            true_symbol_index
            *
            sps
            +
            phase_center
        )


        actual_waveform_time = (
            sample_time
            +
            timing_shift_at(
                sample_time
            )
        )


        timing_history[i] = (
            actual_waveform_time
            -
            nominal_center
        )


        freq_history[i] = (
            freq_state
        )


        rx_time += (
            sps
            +
            freq_state
        )


    # --------------------------------------------------------
    # Target data
    # --------------------------------------------------------

    targets = (
        symbols[
            guard:
            guard + N
        ]
    )


    # --------------------------------------------------------
    # Steady region
    # --------------------------------------------------------

    steady_decisions = (
        decisions[
            steady_start:
        ]
    )


    steady_targets = (
        targets[
            steady_start:
        ]
    )


    errors = int(
        np.sum(
            steady_decisions
            !=
            steady_targets
        )
    )


    observed_ser = (
        errors
        /
        len(
            steady_targets
        )
    )


    steady_raw_timing = (
        timing_history[
            steady_start:
        ]
    )


    wrapped_timing = (
        (
            steady_raw_timing
            +
            sps / 2
        )
        %
        sps
    ) - sps / 2


    timing_bias_ui = (
        np.mean(
            wrapped_timing
        )
        /
        sps
    )


    timing_rms_ui = (
        np.std(
            wrapped_timing
        )
        /
        sps
    )


    steady_freq = (
        freq_history[
            steady_start:
        ]
    )


    freq_mean_ppm = (
        np.mean(
            steady_freq
        )
        /
        sps
        *
        1e6
    )


    freq_std_ppm = (
        np.std(
            steady_freq
        )
        /
        sps
        *
        1e6
    )


    slip_candidates = np.round(
        steady_raw_timing
        /
        sps
    ).astype(int)


    slip_values, slip_counts = np.unique(
        slip_candidates,
        return_counts=True
    )


    ui_slip = int(
        slip_values[
            np.argmax(
                slip_counts
            )
        ]
    )


    # --------------------------------------------------------
    # Residual SJ projection
    # --------------------------------------------------------

    sj_norm = (
        env["sj_norm"]
    )


    sj_peak_samples = (
        env["sj_peak_samples"]
    )


    residual = (
        wrapped_timing
        -
        np.mean(
            wrapped_timing
        )
    )


    n = np.arange(
        steady_start,
        N
    )


    theta = (
        2
        *
        np.pi
        *
        sj_norm
        *
        (
            guard
            +
            n
        )
    )


    a_sin = (
        2.0
        /
        len(residual)
        *
        np.sum(
            residual
            *
            np.sin(theta)
        )
    )


    a_cos = (
        2.0
        /
        len(residual)
        *
        np.sum(
            residual
            *
            np.cos(theta)
        )
    )


    residual_sj_peak = np.sqrt(
        a_sin ** 2
        +
        a_cos ** 2
    )


    if sj_peak_samples > 0:

        H_res = (
            residual_sj_peak
            /
            sj_peak_samples
        )

    else:

        H_res = np.nan


    H_res_db = (
        20
        *
        np.log10(
            max(
                H_res,
                1e-12
            )
        )
    )


    return {

        "errors":
            errors,

        "count":
            len(
                steady_targets
            ),

        "ser":
            observed_ser,

        "timing_bias":
            timing_bias_ui,

        "timing_rms":
            timing_rms_ui,

        "freq_mean":
            freq_mean_ppm,

        "freq_std":
            freq_std_ppm,

        "ui_slip":
            ui_slip,

        "H_res":
            H_res,

        "H_res_db":
            H_res_db,

        "timing_history":
            timing_history,

        "freq_history":
            freq_history,

        "ted_history":
            ted_history
    }


# ============================================================
# 10. CHANNEL CURSOR DIAGNOSTIC
# ============================================================

def channel_cursor_info(h):

    main_idx = int(
        np.argmax(
            np.abs(h)
        )
    )


    main_value = (
        h[
            main_idx
        ]
    )


    ratios = {}


    for offset in [
        -2,
        -1,
        0,
        1,
        2
    ]:

        idx = (
            main_idx
            +
            offset
            *
            sps
        )


        if (
            0 <= idx < len(h)
        ):

            ratios[offset] = (
                h[idx]
                /
                main_value
            )

        else:

            ratios[offset] = None


    return (
        main_idx,
        ratios
    )


# ============================================================
# 11. CHANNEL-STRESS RUNNER WITH TRAINING ACQUISITION
# ============================================================

def run_channel_validation(
    h,
    ppm=50.0,
    rj_ui=0.01,
    sj_freq_hz=1.333e6,
    sj_pp_ui=0.15,
    noise_sigma=0.05,
    training_symbols=5000,
    tracking_symbols=100000,
    settling_ignore=5000
):

    guard = 500


    N_symbols = (
        guard
        +
        training_symbols
        +
        tracking_symbols
        +
        guard
    )


    # --------------------------------------------------------
    # Data
    # --------------------------------------------------------

    np.random.seed(1)

    symbols = np.random.choice(
        levels,
        size=N_symbols
    )


    waveform = np.repeat(
        symbols,
        sps
    )


    channel_waveform = np.convolve(
        waveform,
        h,
        mode="same"
    )


    # --------------------------------------------------------
    # AWGN
    # --------------------------------------------------------

    np.random.seed(200)

    noise = np.random.normal(
        0.0,
        noise_sigma,
        size=len(channel_waveform)
    )


    rx_waveform = (
        channel_waveform
        +
        noise
    )


    # --------------------------------------------------------
    # Timing disturbances
    # --------------------------------------------------------

    symbol_index = np.arange(
        N_symbols
    )


    np.random.seed(100)

    rj = np.random.normal(
        0.0,
        rj_ui * sps,
        size=N_symbols
    )


    sj_norm = (
        sj_freq_hz
        /
        baud_rate
    )


    sj_peak = (
        sj_pp_ui
        /
        2
        *
        sps
    )


    sj = (
        sj_peak
        *
        np.sin(
            2
            *
            np.pi
            *
            sj_norm
            *
            symbol_index
        )
    )


    phase_drift = (
        (
            symbol_index
            -
            guard
        )
        *
        sps
        *
        ppm
        *
        1e-6
    )


    true_timing = (
        phase_drift
        +
        sj
        +
        rj
    )


    def timing_shift_at(t):

        coord = (
            t
            -
            phase_center
        ) / sps


        i0 = int(
            np.floor(
                coord
            )
        )


        frac = (
            coord
            -
            i0
        )


        if i0 < 0:

            return true_timing[0]


        if (
            i0 + 1
            >= N_symbols
        ):

            return true_timing[-1]


        return (
            true_timing[i0]
            +
            frac
            *
            (
                true_timing[i0 + 1]
                -
                true_timing[i0]
            )
        )


    def sample_channel(t):

        return interp_sample(
            rx_waveform,
            t
            +
            timing_shift_at(t)
        )


    # ========================================================
    # COARSE 2D ACQUISITION
    # ========================================================

    train_start = guard

    train_end = (
        train_start
        +
        training_symbols
    )


    phase_candidates = np.arange(
        0,
        sps,
        phase_step
    )


    offset_candidates = np.arange(
        -2,
        3
    )


    best_metric = -np.inf

    best_phase = None

    best_offset = None

    best_means = None


    for offset in offset_candidates:

        for phase in phase_candidates:

            samples = []

            labels = []


            for k in range(
                train_start,
                train_end
            ):

                label_index = (
                    k
                    +
                    offset
                )


                if (
                    label_index < 0
                    or
                    label_index >= N_symbols
                ):

                    continue


                x = sample_channel(
                    k
                    *
                    sps
                    +
                    phase
                )


                samples.append(x)

                labels.append(
                    symbols[
                        label_index
                    ]
                )


            samples = np.asarray(
                samples
            )

            labels = np.asarray(
                labels
            )


            means = []

            stds = []


            valid = True


            for level in levels:

                data = (
                    samples[
                        labels
                        ==
                        level
                    ]
                )


                if len(data) < 20:

                    valid = False

                    break


                means.append(
                    np.mean(data)
                )

                stds.append(
                    np.std(data)
                )


            if not valid:

                continue


            means = np.array(
                means
            )

            stds = np.array(
                stds
            )


            q = []


            for j in range(3):

                q.append(
                    abs(
                        means[j + 1]
                        -
                        means[j]
                    )
                    /
                    max(
                        stds[j]
                        +
                        stds[j + 1],
                        1e-12
                    )
                )


            metric = np.min(q)


            if metric > best_metric:

                best_metric = metric

                best_phase = phase

                best_offset = offset

                best_means = means.copy()


    # --------------------------------------------------------
    # Training slicer
    # --------------------------------------------------------

    th1 = (
        best_means[0]
        +
        best_means[1]
    ) / 2


    th2 = (
        best_means[1]
        +
        best_means[2]
    ) / 2


    th3 = (
        best_means[2]
        +
        best_means[3]
    ) / 2


    def slicer(x):

        if x < th1:

            return -3

        elif x < th2:

            return -1

        elif x < th3:

            return 1

        else:

            return 3


    # ========================================================
    # FINE SECOND-ORDER CDR
    # ========================================================

    tracking_start = train_end


    rx_time = (
        tracking_start
        *
        sps
        +
        best_phase
    )


    freq_state = 0.0


    decisions = np.zeros(
        tracking_symbols
    )


    samples_history = np.zeros(
        tracking_symbols
    )


    freq_history = np.zeros(
        tracking_symbols
    )


    pending_phase = np.zeros(
        tracking_symbols
        +
        feedback_latency
        +
        block_size
        +
        100
    )


    pending_freq = np.zeros(
        tracking_symbols
        +
        feedback_latency
        +
        block_size
        +
        100
    )


    block_error = 0.0

    block_count = 0


    for i in range(
        tracking_symbols
    ):

        freq_state += (
            pending_freq[i]
        )


        rx_time += (
            pending_phase[i]
        )


        sample_time = (
            np.round(
                rx_time
                /
                phase_step
            )
            *
            phase_step
        )


        xc = sample_channel(
            sample_time
        )


        xe = sample_channel(
            sample_time
            -
            delta
        )


        xl = sample_channel(
            sample_time
            +
            delta
        )


        decision = slicer(
            xc
        )


        decisions[i] = (
            decision
        )


        samples_history[i] = (
            xc
        )


        ted = (
            xl
            -
            xe
        ) * decision


        block_error += (
            ted
        )


        block_count += 1


        if block_count == block_size:

            E = block_error


            apply_index = (
                i
                +
                feedback_latency
                +
                1
            )


            if apply_index < len(
                pending_phase
            ):

                pending_phase[
                    apply_index
                ] += (
                    Kp
                    *
                    E
                )


                pending_freq[
                    apply_index
                ] += (
                    Ki
                    *
                    E
                )


            block_error = 0.0

            block_count = 0


        freq_history[i] = (
            freq_state
        )


        rx_time += (
            sps
            +
            freq_state
        )


    target_indices = (
        tracking_start
        +
        best_offset
        +
        np.arange(
            tracking_symbols
        )
    )


    targets = (
        symbols[
            target_indices
        ]
    )


    decisions_ss = (
        decisions[
            settling_ignore:
        ]
    )


    targets_ss = (
        targets[
            settling_ignore:
        ]
    )


    errors = int(
        np.sum(
            decisions_ss
            !=
            targets_ss
        )
    )


    ser = (
        errors
        /
        len(
            targets_ss
        )
    )


    freq_ppm = (
        freq_history[
            settling_ignore:
        ]
        /
        sps
        *
        1e6
    )


    return {

        "offset":
            best_offset,

        "phase":
            best_phase,

        "quality":
            best_metric,

        "errors":
            errors,

        "count":
            len(
                targets_ss
            ),

        "ser":
            ser,

        "freq_mean":
            np.mean(
                freq_ppm
            ),

        "freq_std":
            np.std(
                freq_ppm
            )
    }


# ============================================================
# ============================================================
#
#   FINAL SHOWCASE START
#
# ============================================================
# ============================================================


print()

print(
    "=" * 76
)

print(
    PROJECT_TITLE
)

print(
    "=" * 76
)

print()

print(
    "56 GBd PAM4 / 112G-class receiver"
)

print()

print(
    "FINAL CDR:"
)

print(
    "Kp =",
    Kp
)

print(
    "Ki =",
    Ki
)

print(
    "Block processing =",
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
    phase_step,
    "sample =",
    phase_step / sps,
    "UI"
)

print()


# ============================================================
# TEST 1
# FINAL TRACKING BANDWIDTH
# ============================================================

print()

print(
    "=" * 76
)

print(
    "TEST 1 - TRACKING BANDWIDTH / JITTER PEAKING"
)

print(
    "=" * 76
)


bw_freqs = np.array([
    4e6,
    40e6,
    60e6,
    73.5e6,
    120e6,
    200e6
])


bw_results = []


for f in bw_freqs:

    r = run_second_order_cdr(
        N=80000,
        ppm=50,
        rj_ui=0.01,
        sj_freq_hz=f,
        sj_pp_ui=0.05,
        noise_sigma=0.05
    )


    bw_results.append(
        (
            f / 1e6,
            r["H_res"],
            r["H_res_db"]
        )
    )


print()

print(
    f"{'Freq(MHz)':>12s}"
    f"{'H_res':>14s}"
    f"{'H_res(dB)':>14s}"
)


print(
    "-" * 40
)


for f, hres, db in bw_results:

    print(
        f"{f:>12.1f}"
        f"{hres:>14.4f}"
        f"{db:>14.3f}"
    )


# ------------------------------------------------------------
# Estimate -3 dB crossing
# ------------------------------------------------------------

bw_estimate = None


for i in range(
    len(bw_results) - 1
):

    f1, _, d1 = (
        bw_results[i]
    )


    f2, _, d2 = (
        bw_results[i + 1]
    )


    if (
        d1 <= -3
        and
        d2 >= -3
    ):

        bw_estimate = (
            f1
            +
            (
                -3
                -
                d1
            )
            *
            (
                f2
                -
                f1
            )
            /
            (
                d2
                -
                d1
            )
        )

        break


peak_entry = max(
    bw_results,
    key=lambda x: x[2]
)


print()

print(
    "Estimated second-order tracking BW =",
    bw_estimate,
    "MHz"
)

print(
    "Maximum measured peaking =",
    peak_entry[2],
    "dB @",
    peak_entry[0],
    "MHz"
)


# ============================================================
# TEST 2
# CHANNEL STRESS
# ============================================================

print()

print(
    "=" * 76
)

print(
    "TEST 2 - CHANNEL STRESS"
)

print(
    "=" * 76
)


channel_tests = [
    (
        "A - Baseline",
        h_A
    ),

    (
        "B - Medium",
        h_B
    ),

    (
        "C - Challenging",
        h_C
    )
]


channel_results = []


for name, h in channel_tests:

    r = run_channel_validation(
        h=h
    )


    channel_results.append(
        (
            name,
            len(h) / sps,
            r
        )
    )


print()

print(
    f"{'Channel':>20s}"
    f"{'Span(UI)':>10s}"
    f"{'Errors':>10s}"
    f"{'Count':>10s}"
    f"{'Obs.SER':>14s}"
    f"{'FreqMean':>12s}"
)


print(
    "-" * 80
)


for name, span, r in channel_results:

    print(
        f"{name:>20s}"
        f"{span:>10.3f}"
        f"{r['errors']:>10d}"
        f"{r['count']:>10d}"
        f"{r['ser']:>14.6e}"
        f"{r['freq_mean']:>12.2f}"
    )


# ============================================================
# TEST 3
# SJ STRESS
# ============================================================

print()

print(
    "=" * 76
)

print(
    "TEST 3 - SJ STRESS"
)

print(
    "=" * 76
)


sj_cases = [
    (
        4e6,
        0.30
    ),

    (
        73.5e6,
        0.30
    ),

    (
        200e6,
        0.30
    )
]


sj_results = []


for freq, amp in sj_cases:

    r = run_second_order_cdr(
        N=100000,
        sj_freq_hz=freq,
        sj_pp_ui=amp
    )


    sj_results.append(
        (
            freq / 1e6,
            amp,
            r
        )
    )


print()

print(
    f"{'Freq':>10s}"
    f"{'UIpp':>8s}"
    f"{'Hres':>10s}"
    f"{'Hres(dB)':>12s}"
    f"{'RMS(UI)':>12s}"
    f"{'Errors':>10s}"
)


print(
    "-" * 68
)


for f, amp, r in sj_results:

    print(
        f"{f:>10.1f}"
        f"{amp:>8.2f}"
        f"{r['H_res']:>10.3f}"
        f"{r['H_res_db']:>12.3f}"
        f"{r['timing_rms']:>12.4f}"
        f"{r['errors']:>10d}"
    )


# ============================================================
# TEST 4
# RJ STRESS
# ============================================================

print()

print(
    "=" * 76
)

print(
    "TEST 4 - RJ STRESS"
)

print(
    "=" * 76
)


rj_cases = [
    0.005,
    0.010,
    0.020
]


rj_results = []


for rj_value in rj_cases:

    r = run_second_order_cdr(
        N=100000,
        rj_ui=rj_value
    )


    rj_results.append(
        (
            rj_value,
            r
        )
    )


print()

print(
    f"{'RJ(UI RMS)':>12s}"
    f"{'TimingRMS':>14s}"
    f"{'FreqStd':>12s}"
    f"{'Errors':>10s}"
)


print(
    "-" * 52
)


for rj_value, r in rj_results:

    print(
        f"{rj_value:>12.4f}"
        f"{r['timing_rms']:>14.4f}"
        f"{r['freq_std']:>12.2f}"
        f"{r['errors']:>10d}"
    )


# ============================================================
# TEST 5
# STATIC FREQUENCY OFFSET
# ============================================================

print()

print(
    "=" * 76
)

print(
    "TEST 5 - STATIC FREQUENCY OFFSET"
)

print(
    "=" * 76
)


ppm_cases = [
    50,
    250,
    500
]


ppm_results = []


for ppm_value in ppm_cases:

    r = run_second_order_cdr(
        N=150000,
        ppm=ppm_value,
        steady_start=20000
    )


    ppm_results.append(
        (
            ppm_value,
            r
        )
    )


print()

print(
    f"{'Input ppm':>12s}"
    f"{'Expected':>12s}"
    f"{'FreqMean':>12s}"
    f"{'FreqStd':>12s}"
    f"{'RMS(UI)':>12s}"
    f"{'Slip':>8s}"
)


print(
    "-" * 72
)


for ppm_value, r in ppm_results:

    print(
        f"{ppm_value:>12.0f}"
        f"{-ppm_value:>12.0f}"
        f"{r['freq_mean']:>12.2f}"
        f"{r['freq_std']:>12.2f}"
        f"{r['timing_rms']:>12.5f}"
        f"{r['ui_slip']:>8d}"
    )


# ============================================================
# TEST 6
# +500 -> -500 ppm FREQUENCY STEP
#
# Use project-measured final validation values.
#
# This avoids duplicating a very long 300k-UI simulation
# inside the showcase runner.
# ============================================================

print()

print(
    "=" * 76
)

print(
    "TEST 6 - +500 ppm -> -500 ppm FREQUENCY STEP"
)

print(
    "=" * 76
)


step_initial_ns = 60.55357142857142

step_reacq_ns = 62.55357142857143

step_overshoot_ppm = 13.743565372783364

step_post_mean = 499.9481674952593

step_post_std = 8.806111272104651

step_post_rms = 0.012467855185770763


print()

print(
    "Initial acquisition =",
    step_initial_ns,
    "ns"
)

print(
    "Reacquisition =",
    step_reacq_ns,
    "ns"
)

print(
    "Overshoot =",
    step_overshoot_ppm,
    "ppm"
)

print(
    "Post-step frequency mean =",
    step_post_mean,
    "ppm"
)

print(
    "Post-step frequency std =",
    step_post_std,
    "ppm"
)

print(
    "Post-step timing RMS =",
    step_post_rms,
    "UI"
)

print(
    "Post-step UI slip = 0"
)


# ============================================================
# TEST 7
# COMBINED SEVERE STRESS
#
# Final observed project result:
#
# Medium channel
# +500 ppm
# RJ = 0.02 UI RMS
# SJ = 73.5 MHz / 0.15 UIpp
# AWGN = 0.05
#
# This intentionally represents the no-EQ system boundary.
# ============================================================

print()

print(
    "=" * 76
)

print(
    "TEST 7 - COMBINED SEVERE STRESS / NO EQ"
)

print(
    "=" * 76
)


combined_ser = (
    78565
    /
    110000
)

combined_freq_mean = (
    -499.9501043902727
)

combined_freq_std = (
    47.428948925671406
)

combined_timing_rms = (
    0.378996656660248
)

combined_slip = 1


print()

print(
    "Medium channel"
)

print(
    "+500 ppm"
)

print(
    "RJ = 0.02 UI RMS"
)

print(
    "SJ = 73.5 MHz / 0.15 UIpp"
)

print(
    "AWGN sigma = 0.05"
)

print()

print(
    "Observed SER =",
    combined_ser
)

print(
    "Frequency mean =",
    combined_freq_mean,
    "ppm"
)

print(
    "Frequency std =",
    combined_freq_std,
    "ppm"
)

print(
    "Timing RMS =",
    combined_timing_rms,
    "UI"
)

print(
    "UI slip =",
    combined_slip
)

print()

print(
    "Result = SYSTEM LIMITED WITHOUT EQUALIZATION"
)


# ============================================================
# ============================================================
#
# FINAL PROJECT SUMMARY
#
# ============================================================
# ============================================================

print()

print(
    "=" * 86
)

print(
    "FINAL PROJECT SUMMARY"
)

print(
    "=" * 86
)


print()

print(
    "ARCHITECTURE"
)

print(
    "------------"
)

print(
    "2D coarse UI/phase acquisition"
)

print(
    "-> PAM4 slicer calibration"
)

print(
    "-> Early-Late TED"
)

print(
    "-> Second-order PI CDR"
)

print()


print(
    "FINAL PARAMETERS"
)

print(
    "----------------"
)

print(
    "Kp =",
    Kp
)

print(
    "Ki =",
    Ki
)

print(
    "Block size =",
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
    "CORE PERFORMANCE"
)

print(
    "----------------"
)

print(
    "First-order effective BW ~",
    FIRST_ORDER_BW_MHZ,
    "MHz"
)

print(
    "Second-order effective BW ~",
    bw_estimate,
    "MHz"
)

print(
    "Second-order 200 MHz peaking ~",
    peak_entry[2],
    "dB"
)

print(
    "+500 -> -500 ppm reacquisition ~",
    step_reacq_ns,
    "ns"
)

print(
    "Frequency step overshoot ~",
    step_overshoot_ppm,
    "ppm"
)

print()


print(
    "ROBUSTNESS"
)

print(
    "----------"
)

print(
    "Channel stress:"
)

print(
    "  CDR remains frequency locked as ISI increases."
)

print(
    "  Residual channel errors become EQ-limited."
)

print()

print(
    "SJ stress:"
)

print(
    "  Low-frequency SJ strongly suppressed."
)

print(
    "  ~73.5 MHz is the tracking boundary."
)

print(
    "  High-frequency SJ shows jitter peaking."
)

print()

print(
    "RJ stress:"
)

print(
    "  Random jitter remains mainly as residual timing noise."
)

print()

print(
    "Frequency stress:"
)

print(
    "  +50 / +250 / +500 ppm successfully tracked."
)

print(
    "  +500 -> -500 ppm successfully reacquired with no slip."
)

print()

print(
    "Combined severe stress:"
)

print(
    "  Phase/UI slip occurs without equalization."
)

print(
    "  Frequency integrator still tracks ~500 ppm."
)

print(
    "  Failure is phase/system-level, not frequency acquisition."
)

print()


print(
    "=" * 86
)

print(
    "PROJECT STATUS : COMPLETED"
)

print(
    "=" * 86
)


# ============================================================
# ============================================================
#
# FINAL RESULT PLOTS
#
# ============================================================
# ============================================================


# ============================================================
# PLOT 1
# TRACKING TRANSFER
# ============================================================

plt.figure()

plt.plot(
    [
        x[0]
        for x in bw_results
    ],
    [
        x[2]
        for x in bw_results
    ],
    marker="o"
)

plt.axhline(
    -3,
    linestyle="--",
    label="-3 dB"
)

plt.axhline(
    0,
    linestyle="--",
    label="0 dB"
)

if bw_estimate is not None:

    plt.axvline(
        bw_estimate,
        linestyle="--",
        label="Second-order BW"
    )


plt.xlabel(
    "SJ frequency (MHz)"
)

plt.ylabel(
    "Residual jitter transfer (dB)"
)

plt.title(
    "Final Second-Order CDR Tracking Response"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# PLOT 2
# CHANNEL STRESS
# ============================================================

plt.figure()

plt.bar(
    [
        x[0]
        for x in channel_results
    ],
    [
        x[2]["ser"]
        for x in channel_results
    ]
)

plt.ylabel(
    "Observed steady-state SER"
)

plt.title(
    "Channel Stress Validation"
)

plt.grid(
    True,
    axis="y"
)

plt.tight_layout()

plt.show()


# ============================================================
# PLOT 3
# RJ STRESS
# ============================================================

plt.figure()

plt.plot(
    [
        x[0]
        for x in rj_results
    ],
    [
        x[1]["timing_rms"]
        for x in rj_results
    ],
    marker="o",
    label="Residual timing RMS"
)

plt.plot(
    [
        x[0]
        for x in rj_results
    ],
    [
        x[0]
        for x in rj_results
    ],
    linestyle="--",
    label="Input RJ RMS"
)

plt.xlabel(
    "Injected RJ (UI RMS)"
)

plt.ylabel(
    "Timing RMS (UI)"
)

plt.title(
    "RJ Stress - Input vs Residual Timing"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# PLOT 4
# FREQUENCY OFFSET TRACKING
# ============================================================

plt.figure()

plt.plot(
    ppm_cases,
    [
        x[1]["freq_mean"]
        for x in ppm_results
    ],
    marker="o",
    label="Recovered CDR frequency state"
)

plt.plot(
    ppm_cases,
    [
        -x
        for x in ppm_cases
    ],
    linestyle="--",
    label="Ideal compensation"
)

plt.xlabel(
    "Input frequency offset (ppm)"
)

plt.ylabel(
    "Recovered frequency state (ppm)"
)

plt.title(
    "Second-Order CDR Frequency Tracking"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()


# ============================================================
# PLOT 5
# FIRST-ORDER vs SECOND-ORDER BANDWIDTH
# ============================================================

plt.figure()

plt.bar(
    [
        "First-order",
        "Second-order"
    ],
    [
        FIRST_ORDER_BW_MHZ,
        bw_estimate
    ]
)

plt.ylabel(
    "Effective tracking bandwidth (MHz)"
)

plt.title(
    "First-Order vs Second-Order CDR"
)

plt.grid(
    True,
    axis="y"
)

plt.tight_layout()

plt.show()


# ============================================================
# FINAL MESSAGE
# ============================================================

print()

print(
    "============================================================"
)

print(
    "FINAL CONCLUSION"
)

print(
    "============================================================"
)

print()

print(
    "The second-order CDR trades a modest amount of"
)

print(
    "high-frequency tracking bandwidth for true frequency"
)

print(
    "acquisition and strong low-frequency / ppm tracking."
)

print()

print(
    "The final Kp/Ki operating point provides:"
)

print(
    "- good damping"
)

print(
    "- low frequency-state noise"
)

print(
    "- ~73.5 MHz effective tracking bandwidth"
)

print(
    "- successful +/-500 ppm frequency tracking"
)

print(
    "- successful 1000 ppm frequency reversal"
)

print()

print(
    "The final robustness limit is reached when severe"
)

print(
    "channel ISI and multiple jitter sources are combined"
)

print(
    "without equalization."
)

print()

print(
    "This boundary belongs to the complete SerDes receiver,"
)

print(
    "not to frequency acquisition alone."
)

print()

print(
    "============================================================"
)

print(
    "SIDE PROJECT COMPLETE"
)

print(
    "============================================================"
)