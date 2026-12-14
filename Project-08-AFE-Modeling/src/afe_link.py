import numpy as np
import matplotlib.pyplot as plt
from collections import deque


# ============================================================
# SIDE PROJECT 8
#
# FINAL REFERENCE CODE
#
# TX / RX ANALOG FRONT-END REALISM
#
# Final architecture:
#
# PAM4
# -> RLM
# -> TX FIR
# -> TX finite bandwidth
# -> realistic lossy channel
# -> RX finite bandwidth
# -> CTLE
# -> RX offset
# -> offset calibration
# -> AGC
# -> ADC quantization
# -> ENOB proxy
# -> second-order CDR
# -> 3-tap Pre/Main/Post FFE
# -> 3-tap DFE
# -> threshold calibration
# -> PAM4 slicer
#
# Includes:
#
# 1. Integrated nominal verification
# 2. Single-factor AFE sensitivity
# 3. Moderate combined stress
#
# ============================================================


# ============================================================
# 1. GLOBAL SYSTEM PARAMETERS
# ============================================================

BAUD_RATE = 56e9

UI = 1.0 / BAUD_RATE

SPS = 8

SAMPLE_RATE = BAUD_RATE * SPS

TS = 1.0 / SAMPLE_RATE


LOGICAL_LEVELS = np.array([
    -3.0,
    -1.0,
     1.0,
     3.0
])


N_SYMBOLS = 240000

GUARD_SYMBOLS = 3000


# ============================================================
# 2. LOCKED TX PARAMETERS
# ============================================================

TX_FIR = np.array([
     0.82,
    -0.18
])


TX_BW_HZ = 35e9


# ============================================================
# 3. LOCKED RX / AFE PARAMETERS
# ============================================================

FRONT_END_NOISE_SIGMA = 0.02


CTLE_BOOST_DB = 4.0

CTLE_POLE_HZ = 28e9


RX_OFFSET = 0.35


OFFSET_CAL_START = 10000

OFFSET_CAL_SAMPLES = 50000


AGC_START = 10000

AGC_SAMPLES = 50000


# ============================================================
# 4. ADC
# ============================================================

ADC_BITS = 6


# ============================================================
# 5. LOCKED CDR
# ============================================================

FREQUENCY_OFFSET_PPM = 50.0


KP = 0.02

KI = 2.5e-5


TED_DELTA = 1.0

TED_BLOCK_SIZE = 32

FEEDBACK_LATENCY = 8


PHASE_STEP = 0.25

INITIAL_PHASE_ERROR_SAMPLES = 0.8


# ============================================================
# 6. EQ
# ============================================================

EQ_SETTLE_AFTER_LOCK = 2000


FFE_TRAINING_LENGTH = 20000

DFE_TRAINING_LENGTH = 20000

DD_LENGTH = 50000


MU_FFE_TRAIN = 5e-4

MU_FFE_DD = 5e-5


MU_DFE_FAST = 1e-3

MU_DFE_SLOW = 2e-4

MU_DFE_DD = 5e-5


DFE_SWITCH = 5000


# ============================================================
# 7. FFE HARDWARE BUDGET
# ============================================================

FFE_NOISE_BUDGET_DB = 0.3


FFE_SIDE_RADIUS = np.sqrt(
    10.0 ** (
        FFE_NOISE_BUDGET_DB / 10.0
    )
    - 1.0
)


# ============================================================
# 8. THRESHOLD CALIBRATION
# ============================================================

IDEAL_THRESHOLDS = np.array([
    -2.0,
     0.0,
     2.0
])


THRESHOLD_CAL_LENGTH = 20000

VALIDATION_GUARD = 100


# ============================================================
# 9. TEST CASES
# ============================================================

TEST_CASES = [

    # --------------------------------------------------------
    # FINAL NOMINAL
    # --------------------------------------------------------

    {
        "name": "NOMINAL",

        "rlm_inner": 0.85,

        "rx_bw_GHz": 32.0,

        "enob": 5.0,

        "adc_fs_mult": 0.85,

        "threshold_residual": 0.0
    },


    # --------------------------------------------------------
    # SINGLE-FACTOR SENSITIVITY
    # --------------------------------------------------------

    {
        "name": "RLM_0.75",

        "rlm_inner": 0.75,

        "rx_bw_GHz": 32.0,

        "enob": 5.0,

        "adc_fs_mult": 0.85,

        "threshold_residual": 0.0
    },

    {
        "name": "RX_BW_26G",

        "rlm_inner": 0.85,

        "rx_bw_GHz": 26.0,

        "enob": 5.0,

        "adc_fs_mult": 0.85,

        "threshold_residual": 0.0
    },

    {
        "name": "ENOB_4",

        "rlm_inner": 0.85,

        "rx_bw_GHz": 32.0,

        "enob": 4.0,

        "adc_fs_mult": 0.85,

        "threshold_residual": 0.0
    },

    {
        "name": "ADC_FS_0.75",

        "rlm_inner": 0.85,

        "rx_bw_GHz": 32.0,

        "enob": 5.0,

        "adc_fs_mult": 0.75,

        "threshold_residual": 0.0
    },

    {
        "name": "TH_RES_0.70",

        "rlm_inner": 0.85,

        "rx_bw_GHz": 32.0,

        "enob": 5.0,

        "adc_fs_mult": 0.85,

        "threshold_residual": 0.70
    },


    # --------------------------------------------------------
    # MODERATE COMBINED STRESS
    # --------------------------------------------------------

    {
        "name": "COMBINED",

        "rlm_inner": 0.80,

        "rx_bw_GHz": 29.0,

        "enob": 4.5,

        "adc_fs_mult": 0.80,

        "threshold_residual": 0.30
    }
]


# ============================================================
# 10. BASIC DSP HELPERS
# ============================================================

def apply_one_pole(x, a):

    y = np.zeros(len(x))

    y[0] = x[0]

    for n in range(1, len(x)):

        y[n] = (
            (1.0 - a) * x[n]
            +
            a * y[n - 1]
        )

    return y


def interp_sample(signal, position):

    i0 = int(
        np.floor(position)
    )


    frac = (
        position
        -
        i0
    )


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


def slicer(x, thresholds):

    if x < thresholds[0]:

        return -3.0

    elif x < thresholds[1]:

        return -1.0

    elif x < thresholds[2]:

        return 1.0

    else:

        return 3.0


def constrain_ffe(
    w_pre,
    w_post
):

    magnitude = np.sqrt(
        w_pre ** 2
        +
        w_post ** 2
    )


    if magnitude <= FFE_SIDE_RADIUS:

        return (
            w_pre,
            w_post,
            False
        )


    scale = (
        FFE_SIDE_RADIUS
        /
        magnitude
    )


    return (
        w_pre * scale,
        w_post * scale,
        True
    )


# ============================================================
# 11. CHANNEL MODEL
#
# Physics-informed synthetic channel:
#
# IL[dB] =
# 1.1*sqrt(f_GHz) + 0.22*f_GHz
#
# Approximately ~12 dB at Nyquist.
#
# Not measurement-derived S-parameter sign-off model.
# ============================================================

CHANNEL_A = 1.1

CHANNEL_B = 0.22


N_FFT = 65536


frequency = np.fft.fftfreq(
    N_FFT,
    d=TS
)


frequency_GHz = (
    np.abs(frequency)
    /
    1e9
)


IL_dB = (
    CHANNEL_A
    *
    np.sqrt(
        frequency_GHz
    )
    +
    CHANNEL_B
    *
    frequency_GHz
)


H_mag = (
    10.0 ** (
        -IL_dB / 20.0
    )
)


H_mag = np.maximum(
    H_mag,
    1e-12
)


def analytic_signal(x):

    N = len(x)

    X = np.fft.fft(x)


    multiplier = np.zeros(N)


    if N % 2 == 0:

        multiplier[0] = 1.0

        multiplier[N // 2] = 1.0

        multiplier[1:N // 2] = 2.0

    else:

        multiplier[0] = 1.0

        multiplier[1:(N + 1) // 2] = 2.0


    return np.fft.ifft(
        X
        *
        multiplier
    )


log_mag_shifted = np.fft.fftshift(
    np.log(
        H_mag
    )
)


analytic_log = analytic_signal(
    log_mag_shifted
)


phase_min_shifted = (
    -np.imag(
        analytic_log
    )
)


phase_min = np.fft.ifftshift(
    phase_min_shifted
)


PROPAGATION_DELAY = 1e-9


phase_delay = (
    -2.0
    *
    np.pi
    *
    frequency
    *
    PROPAGATION_DELAY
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


pre_samples = 4 * SPS

post_samples = 28 * SPS


h_channel = h_time[
    max(
        0,
        impulse_peak_index
        -
        pre_samples
    )
    :
    min(
        len(h_time),
        impulse_peak_index
        +
        post_samples
    )
].copy()


h_channel /= np.sum(
    h_channel
)


# ============================================================
# 12. CTLE
# ============================================================

CTLE_ZERO_HZ = (
    CTLE_POLE_HZ
    /
    (
        10.0 ** (
            CTLE_BOOST_DB
            /
            20.0
        )
    )
)


def design_ctle(
    fs,
    f_zero,
    f_pole
):

    wz = (
        2.0
        *
        np.pi
        *
        f_zero
    )


    wp = (
        2.0
        *
        np.pi
        *
        f_pole
    )


    K = (
        2.0
        *
        fs
    )


    n0 = (
        1.0
        +
        K / wz
    )


    n1 = (
        1.0
        -
        K / wz
    )


    d0 = (
        1.0
        +
        K / wp
    )


    d1 = (
        1.0
        -
        K / wp
    )


    b0 = (
        n0 / d0
    )


    b1 = (
        n1 / d0
    )


    a1 = (
        d1 / d0
    )


    return (
        b0,
        b1,
        a1
    )


def apply_ctle(
    x,
    b0,
    b1,
    a1
):

    y = np.zeros(
        len(x)
    )


    y[0] = (
        b0 * x[0]
    )


    for n in range(
        1,
        len(x)
    ):

        y[n] = (
            b0 * x[n]
            +
            b1 * x[n - 1]
            -
            a1 * y[n - 1]
        )


    return y


(
    CTLE_B0,
    CTLE_B1,
    CTLE_A1
) = design_ctle(
    SAMPLE_RATE,
    CTLE_ZERO_HZ,
    CTLE_POLE_HZ
)


# ============================================================
# 13. ADC
# ============================================================

def adc_quantize(
    x,
    bits,
    full_scale
):

    vmin = (
        -full_scale
    )


    vmax = (
        full_scale
    )


    number_codes = (
        2 ** bits
    )


    step = (
        vmax
        -
        vmin
    ) / number_codes


    clipping_mask = (
        (x < vmin)
        |
        (x >= vmax)
    )


    limited = np.clip(
        x,
        vmin,
        np.nextafter(
            vmax,
            vmin
        )
    )


    code = np.floor(
        (
            limited
            -
            vmin
        )
        /
        step
    ).astype(int)


    code = np.clip(
        code,
        0,
        number_codes - 1
    )


    quantized = (
        vmin
        +
        (
            code
            +
            0.5
        )
        *
        step
    )


    return (
        quantized,
        step,
        clipping_mask
    )


# ============================================================
# 14. SAME RANDOM DATA FOR ALL CASES
# ============================================================

np.random.seed(1)


symbol_index = np.random.randint(
    0,
    4,
    size=N_SYMBOLS
)


tx_truth = (
    LOGICAL_LEVELS[
        symbol_index
    ]
)


# ============================================================
# 15. SAME RANDOM NOISE FOR FAIR COMPARISON
# ============================================================

noise_array_length = (
    N_SYMBOLS
    *
    SPS
    +
    len(
        h_channel
    )
    +
    1000
)


np.random.seed(2)


front_end_noise_unit = np.random.normal(
    0.0,
    1.0,
    size=noise_array_length
)


np.random.seed(3)


adc_noise_unit = np.random.normal(
    0.0,
    1.0,
    size=noise_array_length
)


# ============================================================
# 16. MAIN LINK SIMULATION
# ============================================================

def run_link(config):

    # ========================================================
    # A. CASE PARAMETERS
    # ========================================================

    inner_level = (
        config[
            "rlm_inner"
        ]
    )


    tx_levels = np.array([
        -3.0,
        -inner_level,
         inner_level,
         3.0
    ])


    rx_bw_Hz = (
        config[
            "rx_bw_GHz"
        ]
        *
        1e9
    )


    adc_enob = (
        config[
            "enob"
        ]
    )


    adc_fs_mult = (
        config[
            "adc_fs_mult"
        ]
    )


    threshold_residual = (
        config[
            "threshold_residual"
        ]
    )


    # ========================================================
    # B. RLM
    # ========================================================

    tx_voltage = (
        tx_levels[
            symbol_index
        ]
    )


    # ========================================================
    # C. TX FIR
    # ========================================================

    tx_fir_symbol = np.zeros(
        N_SYMBOLS
    )


    tx_fir_symbol[0] = (
        TX_FIR[0]
        *
        tx_voltage[0]
    )


    for n in range(
        1,
        N_SYMBOLS
    ):

        tx_fir_symbol[n] = (
            TX_FIR[0]
            *
            tx_voltage[n]
            +
            TX_FIR[1]
            *
            tx_voltage[n - 1]
        )


    # ========================================================
    # D. TX BANDWIDTH
    # ========================================================

    a_tx = np.exp(
        -2.0
        *
        np.pi
        *
        TX_BW_HZ
        *
        TS
    )


    tx_oversampled = np.repeat(
        tx_fir_symbol,
        SPS
    )


    tx_waveform = apply_one_pole(
        tx_oversampled,
        a_tx
    )


    # ========================================================
    # E. CHANNEL
    # ========================================================

    channel_output = np.convolve(
        tx_waveform,
        h_channel,
        mode="full"
    )


    # ========================================================
    # F. RX BANDWIDTH
    # ========================================================

    a_rx = np.exp(
        -2.0
        *
        np.pi
        *
        rx_bw_Hz
        *
        TS
    )


    rx_bw_output = apply_one_pole(
        channel_output,
        a_rx
    )


    # ========================================================
    # G. FRONT-END NOISE
    # ========================================================

    front_end_noise = (
        FRONT_END_NOISE_SIGMA
        *
        front_end_noise_unit[
            :len(
                rx_bw_output
            )
        ]
    )


    rx_before_ctle = (
        rx_bw_output
        +
        front_end_noise
    )


    # ========================================================
    # H. CTLE
    # ========================================================

    rx_after_ctle = apply_ctle(
        rx_before_ctle,
        CTLE_B0,
        CTLE_B1,
        CTLE_A1
    )


    # ========================================================
    # I. RX OFFSET
    # ========================================================

    rx_with_offset = (
        rx_after_ctle
        +
        RX_OFFSET
    )


    # ========================================================
    # J. RX OFFSET CALIBRATION
    # ========================================================

    offset_cal_end = (
        OFFSET_CAL_START
        +
        OFFSET_CAL_SAMPLES
    )


    estimated_rx_offset = np.mean(
        rx_with_offset[
            OFFSET_CAL_START:
            offset_cal_end
        ]
    )


    rx_offset_corrected = (
        rx_with_offset
        -
        estimated_rx_offset
    )


    # ========================================================
    # K. AGC
    # ========================================================

    agc_end = (
        AGC_START
        +
        AGC_SAMPLES
    )


    agc_target_rms = np.sqrt(
        np.mean(
            rx_before_ctle[
                AGC_START:
                agc_end
            ] ** 2
        )
    )


    current_rms = np.sqrt(
        np.mean(
            rx_offset_corrected[
                AGC_START:
                agc_end
            ] ** 2
        )
    )


    agc_gain = (
        agc_target_rms
        /
        current_rms
    )


    rx_after_agc = (
        agc_gain
        *
        rx_offset_corrected
    )


    # ========================================================
    # L. ADC FULL SCALE
    # ========================================================

    adc_input_peak = np.max(
        np.abs(
            rx_after_agc
        )
    )


    adc_full_scale = (
        adc_fs_mult
        *
        adc_input_peak
    )


    adc_step = (
        2.0
        *
        adc_full_scale
        /
        (
            2 ** ADC_BITS
        )
    )


    ideal_quant_rms = (
        adc_step
        /
        np.sqrt(
            12.0
        )
    )


    # ========================================================
    # M. ENOB PROXY
    # ========================================================

    enob_loss = (
        ADC_BITS
        -
        adc_enob
    )


    error_ratio = (
        2.0
        **
        enob_loss
    )


    adc_internal_noise_sigma = (
        ideal_quant_rms
        *
        np.sqrt(
            max(
                error_ratio ** 2
                -
                1.0,
                0.0
            )
        )
    )


    adc_internal_noise = (
        adc_internal_noise_sigma
        *
        adc_noise_unit[
            :len(
                rx_after_agc
            )
        ]
    )


    adc_input = (
        rx_after_agc
        +
        adc_internal_noise
    )


    (
        rx_adc,
        adc_step,
        clipping_mask
    ) = adc_quantize(
        adc_input,
        ADC_BITS,
        adc_full_scale
    )


    clipping_rate = (
        np.sum(
            clipping_mask
        )
        /
        len(
            clipping_mask
        )
    )


    # ========================================================
    # N. MAIN CURSOR MODEL
    # ========================================================

    filter_length = 80


    n_filter = np.arange(
        filter_length
    )


    h_tx_lpf = (
        (1.0 - a_tx)
        *
        (
            a_tx ** n_filter
        )
    )


    h_tx_lpf /= np.sum(
        h_tx_lpf
    )


    h_rx_lpf = (
        (1.0 - a_rx)
        *
        (
            a_rx ** n_filter
        )
    )


    h_rx_lpf /= np.sum(
        h_rx_lpf
    )


    h_tx_fir = np.zeros(
        2 * SPS + 1
    )


    h_tx_fir[0] = (
        TX_FIR[0]
    )


    h_tx_fir[SPS] = (
        TX_FIR[1]
    )


    h_effective = np.convolve(
        h_tx_fir,
        h_tx_lpf
    )


    h_effective = np.convolve(
        h_effective,
        h_channel
    )


    h_effective = np.convolve(
        h_effective,
        h_rx_lpf
    )


    pulse = np.convolve(
        h_effective,
        np.ones(
            SPS
        )
    )


    main_cursor_index = int(
        np.argmax(
            np.abs(
                pulse
            )
        )
    )


    nominal_main_cursor = (
        pulse[
            main_cursor_index
        ]
    )


    # ========================================================
    # O. SECOND-ORDER CDR
    # ========================================================

    phase_state = 0.0

    freq_state = 0.0


    injected_frequency_step = (
        SPS
        *
        FREQUENCY_OFFSET_PPM
        *
        1e-6
    )


    feedback_queue = deque()


    ted_accumulator = 0.0

    ted_count = 0


    center_history = []

    target_history = []

    frequency_history = []

    timing_history = []


    for local_n, k in enumerate(
        range(
            GUARD_SYMBOLS,
            N_SYMBOLS
            -
            GUARD_SYMBOLS
        )
    ):

        phase_state += (
            freq_state
        )


        updated_queue = deque()


        while feedback_queue:

            delay_left, error_block = (
                feedback_queue.popleft()
            )


            delay_left -= 1


            if delay_left <= 0:

                freq_state -= (
                    KI
                    *
                    error_block
                )


                phase_state -= (
                    KP
                    *
                    error_block
                )


            else:

                updated_queue.append(
                    (
                        delay_left,
                        error_block
                    )
                )


        feedback_queue = (
            updated_queue
        )


        quantized_phase = (
            np.round(
                phase_state
                /
                PHASE_STEP
            )
            *
            PHASE_STEP
        )


        injected_phase = (
            INITIAL_PHASE_ERROR_SAMPLES
            +
            local_n
            *
            injected_frequency_step
        )


        residual_samples = (
            injected_phase
            +
            quantized_phase
        )


        sample_position = (
            k
            *
            SPS
            +
            main_cursor_index
            +
            1.0
            +
            residual_samples
        )


        early = interp_sample(
            rx_adc,
            sample_position
            -
            TED_DELTA
        )


        center = interp_sample(
            rx_adc,
            sample_position
        )


        late = interp_sample(
            rx_adc,
            sample_position
            +
            TED_DELTA
        )


        early /= (
            nominal_main_cursor
        )


        center /= (
            nominal_main_cursor
        )


        late /= (
            nominal_main_cursor
        )


        ted_decision = slicer(
            center,
            IDEAL_THRESHOLDS
        )


        ted_error = (
            ted_decision
            *
            (
                early
                -
                late
            )
        )


        ted_accumulator += (
            ted_error
        )


        ted_count += 1


        if ted_count >= TED_BLOCK_SIZE:

            feedback_queue.append(
                (
                    FEEDBACK_LATENCY,
                    ted_accumulator
                )
            )


            ted_accumulator = 0.0

            ted_count = 0


        center_history.append(
            center
        )


        target_history.append(
            tx_truth[k]
        )


        frequency_history.append(
            (
                freq_state
                /
                SPS
            )
            *
            1e6
        )


        timing_history.append(
            residual_samples
            /
            SPS
        )


    center_history = np.array(
        center_history
    )


    target_history = np.array(
        target_history
    )


    frequency_history = np.array(
        frequency_history
    )


    timing_history = np.array(
        timing_history
    )


    # ========================================================
    # P. LOCK DETECTION
    # ========================================================

    reference_window = min(
        20000,
        len(
            timing_history
        )
    )


    timing_reference = np.mean(
        timing_history[
            -reference_window:
        ]
    )


    frequency_reference = np.mean(
        frequency_history[
            -reference_window:
        ]
    )


    inside_lock = (
        (
            np.abs(
                timing_history
                -
                timing_reference
            )
            <
            0.05
        )
        &
        (
            np.abs(
                frequency_history
                -
                frequency_reference
            )
            <
            10.0
        )
    )


    lock_index = None

    run_length = 0

    lock_window = 256


    for i in range(
        len(
            inside_lock
        )
    ):

        if inside_lock[i]:

            run_length += 1


            if run_length >= lock_window:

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
            config[
                "name"
            ]
            +
            ": CDR lock not detected."
        )


    lock_time_ns = (
        lock_index
        /
        BAUD_RATE
        *
        1e9
    )


    # ========================================================
    # Q. EQ TIMELINE
    # ========================================================

    ffe_start = (
        lock_index
        +
        EQ_SETTLE_AFTER_LOCK
    )


    ffe_end = (
        ffe_start
        +
        FFE_TRAINING_LENGTH
    )


    dfe_start = (
        ffe_end
    )


    dfe_end = (
        dfe_start
        +
        DFE_TRAINING_LENGTH
    )


    dd_start = (
        dfe_end
    )


    dd_end = (
        dd_start
        +
        DD_LENGTH
    )


    # ========================================================
    # R. 3-TAP FFE TRAINING
    # ========================================================

    w_pre = 0.0

    w_post = 0.0


    ffe_train_hits = 0


    for n in range(
        ffe_start,
        ffe_end
    ):

        x_pre = (
            center_history[
                n + 1
            ]
        )


        x_main = (
            center_history[n]
        )


        x_post = (
            center_history[
                n - 1
            ]
        )


        y = (
            w_pre
            *
            x_pre
            +
            x_main
            +
            w_post
            *
            x_post
        )


        error = (
            target_history[n]
            -
            y
        )


        w_pre += (
            MU_FFE_TRAIN
            *
            error
            *
            x_pre
        )


        w_post += (
            MU_FFE_TRAIN
            *
            error
            *
            x_post
        )


        (
            w_pre,
            w_post,
            hit
        ) = constrain_ffe(
            w_pre,
            w_post
        )


        if hit:

            ffe_train_hits += 1


    # ========================================================
    # S. FFE OUTPUT
    # ========================================================

    ffe_output = np.zeros(
        len(
            center_history
        )
    )


    for n in range(
        1,
        len(
            center_history
        )
        -
        1
    ):

        ffe_output[n] = (
            w_pre
            *
            center_history[
                n + 1
            ]
            +
            center_history[n]
            +
            w_post
            *
            center_history[
                n - 1
            ]
        )


    # ========================================================
    # T. FFE GAIN CALIBRATION
    # ========================================================

    train_means = []


    for level in LOGICAL_LEVELS:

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
            ][mask]
        )


        train_means.append(
            np.mean(
                values
            )
        )


    train_means = np.array(
        train_means
    )


    ffe_gain = (
        (
            train_means[3]
            -
            train_means[0]
        )
        /
        6.0
    )


    ffe_output_norm = (
        ffe_output
        /
        ffe_gain
    )


    # ========================================================
    # U. 3-TAP DFE TRAINING
    # ========================================================

    dfe = np.zeros(
        3
    )


    for i, n in enumerate(
        range(
            dfe_start,
            dfe_end
        )
    ):

        mu_now = (
            MU_DFE_FAST
            if i < DFE_SWITCH
            else
            MU_DFE_SLOW
        )


        past_symbols = np.array([
            target_history[n - 1],
            target_history[n - 2],
            target_history[n - 3]
        ])


        y = (
            ffe_output_norm[n]
            -
            np.dot(
                dfe,
                past_symbols
            )
        )


        error = (
            target_history[n]
            -
            y
        )


        dfe = (
            dfe
            -
            mu_now
            *
            error
            *
            past_symbols
        )


    # ========================================================
    # V. JOINT DECISION-DIRECTED FFE / DFE
    # ========================================================

    w_pre_dd = (
        w_pre
    )


    w_post_dd = (
        w_post
    )


    dfe_dd = (
        dfe.copy()
    )


    ffe_dd_hits = 0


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


    for n in range(
        dd_start,
        dd_end
    ):

        x_pre = (
            center_history[
                n + 1
            ]
        )


        x_main = (
            center_history[n]
        )


        x_post = (
            center_history[
                n - 1
            ]
        )


        ffe_y = (
            w_pre_dd
            *
            x_pre
            +
            x_main
            +
            w_post_dd
            *
            x_post
        )


        ffe_y /= (
            ffe_gain
        )


        feedback_vector = np.array(
            decision_history
        )


        y = (
            ffe_y
            -
            np.dot(
                dfe_dd,
                feedback_vector
            )
        )


        decision = slicer(
            y,
            IDEAL_THRESHOLDS
        )


        error = (
            decision
            -
            y
        )


        pre_candidate = (
            w_pre_dd
            +
            MU_FFE_DD
            *
            error
            *
            (
                x_pre
                /
                ffe_gain
            )
        )


        post_candidate = (
            w_post_dd
            +
            MU_FFE_DD
            *
            error
            *
            (
                x_post
                /
                ffe_gain
            )
        )


        (
            w_pre_dd,
            w_post_dd,
            hit
        ) = constrain_ffe(
            pre_candidate,
            post_candidate
        )


        if hit:

            ffe_dd_hits += 1


        dfe_dd = (
            dfe_dd
            -
            MU_DFE_DD
            *
            error
            *
            feedback_vector
        )


        decision_history = [
            decision,
            decision_history[0],
            decision_history[1]
        ]


    # ========================================================
    # W. FINAL-SLICER-DOMAIN THRESHOLD CALIBRATION
    # ========================================================

    cal_start = (
        dd_end
        +
        VALIDATION_GUARD
    )


    cal_end = (
        cal_start
        +
        THRESHOLD_CAL_LENGTH
    )


    calibration_output = []

    calibration_targets = []


    for n in range(
        cal_start,
        cal_end
    ):

        ffe_y = (
            w_pre_dd
            *
            center_history[
                n + 1
            ]
            +
            center_history[n]
            +
            w_post_dd
            *
            center_history[
                n - 1
            ]
        )


        ffe_y /= (
            ffe_gain
        )


        feedback_vector = np.array([
            target_history[n - 1],
            target_history[n - 2],
            target_history[n - 3]
        ])


        y = (
            ffe_y
            -
            np.dot(
                dfe_dd,
                feedback_vector
            )
        )


        calibration_output.append(
            y
        )


        calibration_targets.append(
            target_history[n]
        )


    calibration_output = np.array(
        calibration_output
    )


    calibration_targets = np.array(
        calibration_targets
    )


    estimated_clusters = []


    for level in LOGICAL_LEVELS:

        values = (
            calibration_output[
                calibration_targets
                ==
                level
            ]
        )


        estimated_clusters.append(
            np.mean(
                values
            )
        )


    estimated_clusters = np.array(
        estimated_clusters
    )


    calibrated_thresholds = np.array([

        (
            estimated_clusters[0]
            +
            estimated_clusters[1]
        )
        /
        2.0,

        (
            estimated_clusters[1]
            +
            estimated_clusters[2]
        )
        /
        2.0,

        (
            estimated_clusters[2]
            +
            estimated_clusters[3]
        )
        /
        2.0

    ])


    # ========================================================
    # X. RESIDUAL THRESHOLD ERROR
    # ========================================================

    final_thresholds = (
        calibrated_thresholds
        +
        np.array([
            0.0,
            threshold_residual,
            0.0
        ])
    )


    # ========================================================
    # Y. FINAL VALIDATION
    # ========================================================

    validation_start = (
        cal_end
        +
        VALIDATION_GUARD
    )


    validation_end = (
        len(
            center_history
        )
        -
        101
    )


    decision_history = [
        target_history[
            validation_start - 1
        ],
        target_history[
            validation_start - 2
        ],
        target_history[
            validation_start - 3
        ]
    ]


    outputs = []

    decisions = []

    targets = []


    for n in range(
        validation_start,
        validation_end
    ):

        ffe_y = (
            w_pre_dd
            *
            center_history[
                n + 1
            ]
            +
            center_history[n]
            +
            w_post_dd
            *
            center_history[
                n - 1
            ]
        )


        ffe_y /= (
            ffe_gain
        )


        feedback_vector = np.array(
            decision_history
        )


        y = (
            ffe_y
            -
            np.dot(
                dfe_dd,
                feedback_vector
            )
        )


        decision = slicer(
            y,
            final_thresholds
        )


        outputs.append(
            y
        )


        decisions.append(
            decision
        )


        targets.append(
            target_history[n]
        )


        decision_history = [
            decision,
            decision_history[0],
            decision_history[1]
        ]


    outputs = np.array(
        outputs
    )


    decisions = np.array(
        decisions
    )


    targets = np.array(
        targets
    )


    # ========================================================
    # Z. ERROR METRICS
    # ========================================================

    errors = int(
        np.sum(
            decisions
            !=
            targets
        )
    )


    observed_ser = (
        errors
        /
        len(
            targets
        )
    )


    # ========================================================
    # AA. FINAL CLUSTER METRICS
    # ========================================================

    cluster_means = []

    cluster_stds = []


    for level in LOGICAL_LEVELS:

        values = (
            outputs[
                targets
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


    # ========================================================
    # AB. THRESHOLD-AWARE DECISION MARGINS
    # ========================================================

    T = (
        final_thresholds
    )


    decision_margins = np.array([

        T[0]
        -
        cluster_means[0],

        min(
            cluster_means[1]
            -
            T[0],

            T[1]
            -
            cluster_means[1]
        ),

        min(
            cluster_means[2]
            -
            T[1],

            T[2]
            -
            cluster_means[2]
        ),

        cluster_means[3]
        -
        T[2]

    ])


    normalized_margins = (
        decision_margins
        /
        np.maximum(
            cluster_stds,
            1e-12
        )
    )


    # ========================================================
    # AC. PER-LEVEL SER
    # ========================================================

    per_level_ser = []


    for level in LOGICAL_LEVELS:

        mask = (
            targets
            ==
            level
        )


        level_errors = np.sum(
            decisions[
                mask
            ]
            !=
            targets[
                mask
            ]
        )


        per_level_ser.append(
            level_errors
            /
            np.sum(
                mask
            )
        )


    per_level_ser = np.array(
        per_level_ser
    )


    # ========================================================
    # AD. EQ METRICS
    # ========================================================

    ffe_side_magnitude = np.sqrt(
        w_pre_dd ** 2
        +
        w_post_dd ** 2
    )


    ffe_penalty_dB = (
        10.0
        *
        np.log10(
            1.0
            +
            ffe_side_magnitude ** 2
        )
    )


    dfe_sum = np.sum(
        np.abs(
            dfe_dd
        )
    )


    # ========================================================
    # AE. CDR METRICS
    # ========================================================

    frequency_mean = np.mean(
        frequency_history[
            -20000:
        ]
    )


    timing_rms = np.std(
        timing_history[
            -20000:
        ]
    )


    # ========================================================
    # AF. RETURN
    # ========================================================

    return {

        "name":
            config[
                "name"
            ],

        "rlm_inner":
            inner_level,

        "rx_bw_GHz":
            config[
                "rx_bw_GHz"
            ],

        "enob":
            adc_enob,

        "adc_fs_mult":
            adc_fs_mult,

        "threshold_residual":
            threshold_residual,

        "estimated_rx_offset":
            estimated_rx_offset,

        "agc_gain":
            agc_gain,

        "adc_input_peak":
            adc_input_peak,

        "adc_full_scale":
            adc_full_scale,

        "adc_step":
            adc_step,

        "adc_internal_noise_sigma":
            adc_internal_noise_sigma,

        "clipping_rate":
            clipping_rate,

        "lock_time_ns":
            lock_time_ns,

        "frequency_mean":
            frequency_mean,

        "timing_rms":
            timing_rms,

        "ffe_pre":
            w_pre_dd,

        "ffe_post":
            w_post_dd,

        "ffe_side":
            ffe_side_magnitude,

        "ffe_penalty":
            ffe_penalty_dB,

        "ffe_train_hit":
            ffe_train_hits
            /
            FFE_TRAINING_LENGTH,

        "ffe_dd_hit":
            ffe_dd_hits
            /
            DD_LENGTH,

        "dfe":
            dfe_dd,

        "dfe_sum":
            dfe_sum,

        "estimated_clusters":
            estimated_clusters,

        "calibrated_thresholds":
            calibrated_thresholds,

        "final_thresholds":
            final_thresholds,

        "cluster_means":
            cluster_means,

        "cluster_stds":
            cluster_stds,

        "decision_margins":
            decision_margins,

        "normalized_margins":
            normalized_margins,

        "worst_margin":
            np.min(
                decision_margins
            ),

        "worst_norm_margin":
            np.min(
                normalized_margins
            ),

        "per_level_ser":
            per_level_ser,

        "errors":
            errors,

        "ser":
            observed_ser,

        "validation_symbols":
            len(
                targets
            )
    }


# ============================================================
# 17. RUN PROJECT-8 FINAL VERIFICATION
# ============================================================

results = []


print()

print(
    "=" * 100
)

print(
    "SIDE PROJECT 8 - FINAL REFERENCE SIMULATION"
)

print(
    "=" * 100
)

print()


for config in TEST_CASES:

    print(
        "Running:",
        config[
            "name"
        ]
    )


    result = run_link(
        config
    )


    results.append(
        result
    )


print()


# ============================================================
# 18. NOMINAL DETAILED REPORT
# ============================================================

nominal = results[0]


print(
    "=" * 110
)

print(
    "FINAL NOMINAL CONFIGURATION"
)

print(
    "=" * 110
)

print()


print(
    "TX FIR =",
    TX_FIR
)


print(
    f"TX BW = "
    f"{TX_BW_HZ / 1e9:.1f} GHz"
)


print(
    f"RLM inner level = "
    f"{nominal['rlm_inner']:.2f}"
)


print(
    f"RX BW = "
    f"{nominal['rx_bw_GHz']:.1f} GHz"
)


print(
    f"CTLE boost = "
    f"{CTLE_BOOST_DB:.1f} dB"
)


print(
    f"Injected RX offset = "
    f"{RX_OFFSET:.6f}"
)


print(
    f"Estimated RX offset = "
    f"{nominal['estimated_rx_offset']:.6f}"
)


print(
    f"AGC gain = "
    f"{nominal['agc_gain']:.6f}"
)


print()


print(
    f"ADC = {ADC_BITS}-bit nominal"
)


print(
    f"ADC ENOB = "
    f"{nominal['enob']:.1f}"
)


print(
    f"ADC FS / Peak = "
    f"{nominal['adc_fs_mult']:.2f}"
)


print(
    f"ADC full scale = +/- "
    f"{nominal['adc_full_scale']:.6f}"
)


print(
    f"ADC step = "
    f"{nominal['adc_step']:.6f}"
)


print(
    f"ADC internal-noise sigma = "
    f"{nominal['adc_internal_noise_sigma']:.6f}"
)


print(
    f"ADC clipping rate = "
    f"{nominal['clipping_rate']:.8f}"
)


print()


print(
    f"CDR lock time = "
    f"{nominal['lock_time_ns']:.3f} ns"
)


print(
    f"CDR frequency mean = "
    f"{nominal['frequency_mean']:.3f} ppm"
)


print(
    f"CDR timing RMS = "
    f"{nominal['timing_rms']:.6f} UI"
)


print()


print(
    "FFE =",
    np.array([
        nominal[
            "ffe_pre"
        ],
        1.0,
        nominal[
            "ffe_post"
        ]
    ])
)


print(
    f"FFE side magnitude = "
    f"{nominal['ffe_side']:.6f}"
)


print(
    f"FFE penalty = "
    f"{nominal['ffe_penalty']:.6f} dB"
)


print(
    f"FFE training constraint hit = "
    f"{nominal['ffe_train_hit']:.6f}"
)


print(
    f"FFE DD constraint hit = "
    f"{nominal['ffe_dd_hit']:.6f}"
)


print()


print(
    "DFE =",
    nominal[
        "dfe"
    ]
)


print(
    f"DFE |tap| sum = "
    f"{nominal['dfe_sum']:.6f}"
)


print()


print(
    "Estimated final clusters =",
    nominal[
        "estimated_clusters"
    ]
)


print(
    "Calibrated thresholds =",
    nominal[
        "calibrated_thresholds"
    ]
)


print(
    "Final thresholds =",
    nominal[
        "final_thresholds"
    ]
)


print()


print(
    "Final cluster means =",
    nominal[
        "cluster_means"
    ]
)


print(
    "Final cluster stds =",
    nominal[
        "cluster_stds"
    ]
)


print(
    "Decision margins =",
    nominal[
        "decision_margins"
    ]
)


print(
    "Normalized decision margins =",
    nominal[
        "normalized_margins"
    ]
)


print()


print(
    f"Worst normalized margin = "
    f"{nominal['worst_norm_margin']:.6f}"
)


print(
    "Per-level SER =",
    nominal[
        "per_level_ser"
    ]
)


print(
    f"Observed errors = "
    f"{nominal['errors']}"
)


print(
    f"Validation symbols = "
    f"{nominal['validation_symbols']}"
)


print(
    f"Observed SER = "
    f"{nominal['ser']:.8e}"
)


print()


# ============================================================
# 19. FINAL CROSS-CASE SUMMARY
# ============================================================

baseline_margin = (
    nominal[
        "worst_norm_margin"
    ]
)


print(
    "=" * 145
)

print(
    "PROJECT 8 - FINAL VERIFICATION SUMMARY"
)

print(
    "=" * 145
)

print()


print(
    f"{'Case':<18}"
    f"{'NormMargin':>12}"
    f"{'MarginLoss':>12}"
    f"{'ClipRate':>12}"
    f"{'Timing':>11}"
    f"{'FFEside':>11}"
    f"{'DFEsum':>11}"
    f"{'Errors':>10}"
    f"{'SER':>14}"
)


print(
    "-" * 112
)


for r in results:

    margin_loss = (
        baseline_margin
        -
        r[
            "worst_norm_margin"
        ]
    )


    print(
        f"{r['name']:<18}"
        f"{r['worst_norm_margin']:>12.4f}"
        f"{margin_loss:>12.4f}"
        f"{r['clipping_rate']:>12.6f}"
        f"{r['timing_rms']:>11.6f}"
        f"{r['ffe_side']:>11.6f}"
        f"{r['dfe_sum']:>11.6f}"
        f"{r['errors']:>10d}"
        f"{r['ser']:>14.6e}"
    )


print()


# ============================================================
# 20. SINGLE-FACTOR SENSITIVITY RANKING
# ============================================================

single_factor_results = [
    r
    for r in results
    if r[
        "name"
    ]
    not in (
        "NOMINAL",
        "COMBINED"
    )
]


single_factor_results = sorted(
    single_factor_results,
    key=lambda r:
    (
        baseline_margin
        -
        r[
            "worst_norm_margin"
        ]
    ),
    reverse=True
)


print(
    "=" * 100
)

print(
    "SINGLE-FACTOR SENSITIVITY RANKING"
)

print(
    "=" * 100
)

print()


for index, r in enumerate(
    single_factor_results,
    start=1
):

    margin_loss = (
        baseline_margin
        -
        r[
            "worst_norm_margin"
        ]
    )


    print(
        f"{index}. "
        f"{r['name']:<18}"
        f"Margin loss = "
        f"{margin_loss:.4f}"
        f"   Remaining margin = "
        f"{r['worst_norm_margin']:.4f}"
    )


print()


# ============================================================
# 21. COMBINED-STRESS RESULT
# ============================================================

combined = [
    r
    for r in results
    if r[
        "name"
    ]
    ==
    "COMBINED"
][0]


combined_margin_loss = (
    baseline_margin
    -
    combined[
        "worst_norm_margin"
    ]
)


combined_margin_ratio = (
    combined[
        "worst_norm_margin"
    ]
    /
    baseline_margin
)


print(
    "=" * 100
)

print(
    "MODERATE COMBINED-STRESS RESULT"
)

print(
    "=" * 100
)

print()


print(
    f"Nominal normalized margin = "
    f"{baseline_margin:.4f}"
)


print(
    f"Combined normalized margin = "
    f"{combined['worst_norm_margin']:.4f}"
)


print(
    f"Margin loss = "
    f"{combined_margin_loss:.4f}"
)


print(
    f"Remaining margin ratio = "
    f"{combined_margin_ratio:.4f}"
)


print(
    f"Combined observed errors = "
    f"{combined['errors']}"
)


print(
    f"Combined observed SER = "
    f"{combined['ser']:.8e}"
)


print()


# ============================================================
# 22. PLOTS
# ============================================================

names = [
    r[
        "name"
    ]
    for r in results
]


x_axis = np.arange(
    len(
        results
    )
)


# ------------------------------------------------------------
# Normalized margin
# ------------------------------------------------------------

margin_axis = np.array([
    r[
        "worst_norm_margin"
    ]
    for r in results
])


plt.figure(
    figsize=(
        11,
        5
    )
)


plt.plot(
    x_axis,
    margin_axis,
    marker="o"
)


plt.xticks(
    x_axis,
    names,
    rotation=30,
    ha="right"
)


plt.ylabel(
    "Worst normalized decision margin"
)


plt.title(
    "Side Project 8 - Final AFE Margin Summary"
)


plt.grid(
    True
)


plt.tight_layout()


plt.show()


# ------------------------------------------------------------
# Margin loss
# ------------------------------------------------------------

margin_loss_axis = (
    baseline_margin
    -
    margin_axis
)


plt.figure(
    figsize=(
        11,
        5
    )
)


plt.plot(
    x_axis,
    margin_loss_axis,
    marker="o"
)


plt.xticks(
    x_axis,
    names,
    rotation=30,
    ha="right"
)


plt.ylabel(
    "Normalized-margin loss vs nominal"
)


plt.title(
    "Side Project 8 - AFE Sensitivity"
)


plt.grid(
    True
)


plt.tight_layout()


plt.show()


# ------------------------------------------------------------
# EQ workload
# ------------------------------------------------------------

ffe_axis = np.array([
    r[
        "ffe_side"
    ]
    for r in results
])


dfe_axis = np.array([
    r[
        "dfe_sum"
    ]
    for r in results
])


plt.figure(
    figsize=(
        11,
        5
    )
)


plt.plot(
    x_axis,
    ffe_axis,
    marker="o",
    label="FFE side magnitude"
)


plt.plot(
    x_axis,
    dfe_axis,
    marker="o",
    label="DFE |tap| sum"
)


plt.xticks(
    x_axis,
    names,
    rotation=30,
    ha="right"
)


plt.ylabel(
    "EQ workload"
)


plt.title(
    "Side Project 8 - EQ Workload"
)


plt.grid(
    True
)


plt.legend()


plt.tight_layout()


plt.show()


# ------------------------------------------------------------
# Observed errors
# ------------------------------------------------------------

error_axis = np.array([
    r[
        "errors"
    ]
    for r in results
])


plt.figure(
    figsize=(
        11,
        5
    )
)


plt.plot(
    x_axis,
    error_axis,
    marker="o"
)


plt.xticks(
    x_axis,
    names,
    rotation=30,
    ha="right"
)


plt.ylabel(
    "Observed symbol errors"
)


plt.title(
    "Side Project 8 - Observed Errors"
)


plt.grid(
    True
)


plt.tight_layout()


plt.show()


# ============================================================
# 23. FINAL PROJECT-8 CONCLUSIONS
# ============================================================

print(
    "=" * 110
)

print(
    "SIDE PROJECT 8 - FINAL CONCLUSIONS"
)

print(
    "=" * 110
)

print()


print(
    "1. TX/RX finite bandwidth creates deterministic ISI."
)


print(
    "   CTLE + FFE + DFE can partially compensate it."
)


print()


print(
    "2. PAM4 RLM compression reduces vertical level spacing."
)


print(
    "   Threshold calibration can move the boundaries,"
)


print(
    "   but cannot restore lost level spacing."
)


print()


print(
    "3. RX offset is a common-mode level translation."
)


print(
    "   Offset calibration is the correct owner."
)


print()


print(
    "4. CTLE trades ISI reduction against noise enhancement."
)


print(
    "   The selected Project-8 nominal CTLE boost is 4 dB."
)


print()


print(
    "5. ADC quantization and ENOB loss create amplitude uncertainty."
)


print(
    "   Digital FFE/DFE cannot truly remove random ADC uncertainty."
)


print()


print(
    "6. ADC full-scale trades quantization resolution against clipping."
)


print(
    "   Zero clipping is not automatically the best system operating point."
)


print()


print(
    "7. ADC clipping is nonlinear information loss."
)


print(
    "   Once amplitude is clipped, downstream EQ cannot reconstruct"
)


print(
    "   the original information perfectly."
)


print()


print(
    "8. Slicer-threshold offset directly attacks decision margin."
)


print(
    "   Threshold calibration, not EQ, is the proper correction mechanism."
)


print()


print(
    "9. The FFE uses a shared 0.3-dB noise-enhancement budget."
)


print(
    "   Precursor and postcursor taps must share the same hardware resource."
)


print()


print(
    "10. Single impairments may individually appear acceptable,"
)


print(
    "    while combined moderate impairments can create real errors."
)


print()


print(
    "11. Observed SER = 0 means only zero observed errors"
)


print(
    "    in the finite simulation window."
)


print(
    "    It does NOT demonstrate true SER = 0."
)


print()


print(
    "12. This is a system/architecture-level behavioral model,"
)


print(
    "    not a transistor-level or measurement-derived silicon sign-off model."
)


print()


print(
    "=" * 110
)

print(
    "SIDE PROJECT 8 - COMPLETED"
)

print(
    "=" * 110
)

print()


print(
    "Next:"
)


print(
    "Side Project 9 - BER / FEC / Compliance Engineering"
)


print()