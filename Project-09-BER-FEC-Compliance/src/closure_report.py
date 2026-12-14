import numpy as np
import matplotlib.pyplot as plt
from math import log


# ============================================================
# ============================================================
#
# SIDE PROJECT 9
#
# BER / FEC / COMPLIANCE ENGINEERING
#
# FINAL REFERENCE / CLOSURE CODE
#
# ============================================================
# ============================================================
#
# Project 9 scope:
#
#   9.1 BER / SER Statistics & Confidence
#   9.2 Eye Margin Engineering
#   9.3 Bathtub Curve
#   9.4 JTOL
#   9.5 Pre-FEC / Post-FEC
#   9.6 Compliance-Style Sign-Off
#
#
# IMPORTANT:
#
# This is a behavioral / system-level engineering project.
#
# The requirements used below are PROJECT-SPECIFIC teaching
# requirements and are NOT official PCIe / Ethernet / CXL masks.
#
# ============================================================


# ============================================================
# 1. GENERAL LINK INFORMATION
# ============================================================

baud_rate = 56e9

UI = 1.0 / baud_rate

bits_per_pam4_symbol = 2


print()

print(
    "=" * 110
)

print(
    "SIDE PROJECT 9 - FINAL BER / FEC / COMPLIANCE REPORT"
)

print(
    "=" * 110
)

print()

print(
    f"Baud rate                 = {baud_rate / 1e9:.1f} GBd"
)

print(
    f"Unit Interval             = {UI * 1e12:.4f} ps"
)

print(
    f"PAM4 bits / symbol        = {bits_per_pam4_symbol}"
)

print()


# ============================================================
# ============================================================
# PHASE 9.1
# BER / SER STATISTICS & CONFIDENCE
# ============================================================
# ============================================================


# ============================================================
# 2. ZERO-ERROR CONFIDENCE
# ============================================================

confidence = 0.95

N_symbols_example = 100000

N_bits_example = (
    bits_per_pam4_symbol
    *
    N_symbols_example
)


# Exact one-sided upper bound:
#
#   (1-p)^N = 1-confidence

zero_error_upper_exact = (

    1.0

    -

    (1.0 - confidence)
    **
    (
        1.0
        /
        N_symbols_example
    )

)


# Rule of Three approximation

zero_error_upper_rule3 = (

    3.0
    /
    N_symbols_example

)


print(
    "=" * 110
)

print(
    "PHASE 9.1 - BER / SER STATISTICS"
)

print(
    "=" * 110
)

print()

print(
    f"Example observation length      = {N_symbols_example:,} symbols"
)

print(
    f"Observed symbol errors          = 0"
)

print(
    f"Observed SER                    = 0 observed errors"
)

print(
    f"95% SER upper bound (exact)     = {zero_error_upper_exact:.6e}"
)

print(
    f"95% SER upper bound (3/N)       = {zero_error_upper_rule3:.6e}"
)

print()


print(
    "Engineering rule:"
)

print(
    "  Zero observed errors DOES NOT imply true BER/SER = 0."
)

print()


# ============================================================
# 3. PAM4 SER -> BER
# ============================================================

print(
    "Gray-coded PAM4:"
)

print(
    "  -3 -> 00"
)

print(
    "  -1 -> 01"
)

print(
    "  +1 -> 11"
)

print(
    "  +3 -> 10"
)

print()

print(
    "Nearest-neighbor high-SNR approximation:"
)

print(
    "  BER ~= SER / 2"
)

print()


# ============================================================
# ============================================================
# PHASE 9.2
# VERTICAL / HORIZONTAL EYE MARGIN
# ============================================================
# ============================================================


# ============================================================
# 4. FINAL PROJECT 8 REALISTIC SLICER STATISTICS
# ============================================================

cluster_means = np.array([
    -3.04548,
    -0.89823,
     0.80487,
     2.95629
])


cluster_stds = np.array([
    0.13753,
    0.13838,
    0.13666,
    0.13645
])


thresholds = np.array([
    -1.97136,
    -0.04452,
     1.88242
])


eye_names = np.array([
    "Lower",
    "Middle",
    "Upper"
])


vertical_results = []


for eye_index in range(3):

    mu_low = cluster_means[
        eye_index
    ]

    mu_high = cluster_means[
        eye_index + 1
    ]


    sigma_low = cluster_stds[
        eye_index
    ]

    sigma_high = cluster_stds[
        eye_index + 1
    ]


    threshold = thresholds[
        eye_index
    ]


    low_margin = (
        threshold
        -
        mu_low
    )


    high_margin = (
        mu_high
        -
        threshold
    )


    low_Q = (
        low_margin
        /
        sigma_low
    )


    high_Q = (
        high_margin
        /
        sigma_high
    )


    worst_Q = min(
        low_Q,
        high_Q
    )


    vertical_results.append({

        "eye":
            eye_names[
                eye_index
            ],

        "spacing":
            mu_high
            -
            mu_low,

        "low_margin":
            low_margin,

        "high_margin":
            high_margin,

        "low_Q":
            low_Q,

        "high_Q":
            high_Q,

        "worst_Q":
            worst_Q

    })


vertical_worst_Q = min(
    r[
        "worst_Q"
    ]
    for r in vertical_results
)


vertical_worst_eye = min(
    vertical_results,
    key=lambda r: r[
        "worst_Q"
    ]
)[
    "eye"
]


print(
    "=" * 110
)

print(
    "PHASE 9.2 - EYE MARGIN ENGINEERING"
)

print(
    "=" * 110
)

print()

print(
    "VERTICAL MARGIN"
)

print(
    "-" * 95
)

print(
    f"{'Eye':>12}"
    f"{'Spacing':>14}"
    f"{'Low Margin':>16}"
    f"{'High Margin':>16}"
    f"{'Low Q':>12}"
    f"{'High Q':>12}"
    f"{'Worst Q':>12}"
)


for r in vertical_results:

    print(
        f"{r['eye']:>12}"
        f"{r['spacing']:>14.6f}"
        f"{r['low_margin']:>16.6f}"
        f"{r['high_margin']:>16.6f}"
        f"{r['low_Q']:>12.4f}"
        f"{r['high_Q']:>12.4f}"
        f"{r['worst_Q']:>12.4f}"
    )


print()

print(
    f"Worst vertical eye        = {vertical_worst_eye}"
)

print(
    f"Worst normalized margin   = {vertical_worst_Q:.4f} sigma"
)

print()


# ============================================================
# ============================================================
# PHASE 9.3
# MEASURED BATHTUB CURVE
# ============================================================
# ============================================================


# ============================================================
# 5. MEASURED BATHTUB
#
# Values from Phase 9.3B.
#
# Zero-error regions use the confidence-bound display value
# rather than BER = 0.
# ============================================================

bathtub_phase = np.arange(
    -0.25,
     0.151,
     0.01
)


zero_error_display = 3.001e-6


bathtub_BER = np.array([

    5.090636e-02,
    4.462885e-02,
    3.941277e-02,
    3.168067e-02,
    2.497799e-02,
    1.675470e-02,
    1.176571e-02,
    9.887955e-03,
    3.787515e-03,
    2.135854e-03,
    2.832133e-03,
    4.361745e-04,
    1.730692e-04,
    4.611845e-04,
    3.401361e-05,
    5.002001e-06,
    4.201681e-05,
    1.000400e-06,
    1.000400e-06,
    1.000400e-06,

    zero_error_display,
    zero_error_display,
    zero_error_display,
    zero_error_display,
    zero_error_display,
    zero_error_display,
    zero_error_display,
    zero_error_display,

    5.812325e-04,
    7.935174e-03,
    1.850640e-02,
    3.451381e-02,
    5.240496e-02,
    7.039016e-02,
    9.441577e-02,
    1.117367e-01,
    1.255332e-01,
    1.404572e-01,
    1.569338e-01,
    1.712585e-01,
    1.830582e-01
])


# ============================================================
# 6. HORIZONTAL MARGIN AT TARGET BER
# ============================================================

ber_target = 1e-3


def find_log_ber_crossings(
    phase,
    ber,
    target
):

    log_ber = np.log10(
        ber
    )


    log_target = np.log10(
        target
    )


    crossings = []


    for i in range(
        len(
            phase
        )
        -
        1
    ):

        y1 = (
            log_ber[i]
            -
            log_target
        )


        y2 = (
            log_ber[i + 1]
            -
            log_target
        )


        if (
            y1
            *
            y2
            <
            0
        ):

            x1 = phase[i]

            x2 = phase[i + 1]


            x_cross = (

                x1

                -

                y1
                *
                (
                    x2
                    -
                    x1
                )
                /
                (
                    y2
                    -
                    y1
                )

            )


            crossings.append(
                x_cross
            )


    return crossings


crossings = find_log_ber_crossings(
    bathtub_phase,
    bathtub_BER,
    ber_target
)


left_crossings = [
    x
    for x in crossings
    if x < 0
]


right_crossings = [
    x
    for x in crossings
    if x > 0
]


horizontal_left = max(
    left_crossings
)


horizontal_right = min(
    right_crossings
)


horizontal_opening = (

    horizontal_right
    -
    horizontal_left

)


horizontal_opening_ps = (

    horizontal_opening
    *
    UI
    *
    1e12

)


print(
    "=" * 110
)

print(
    "PHASE 9.3 - BATHTUB CURVE"
)

print(
    "=" * 110
)

print()

print(
    f"BER target                 = {ber_target:.1e}"
)

print(
    f"Left BER edge              = {horizontal_left:.6f} UI"
)

print(
    f"Right BER edge             = {horizontal_right:.6f} UI"
)

print(
    f"Horizontal opening         = {horizontal_opening:.6f} UI"
)

print(
    f"Horizontal opening         = {horizontal_opening_ps:.4f} ps"
)

print()

print(
    "Important finding:"
)

print(
    "  Aggregate-Gaussian bathtub was rejected because"
)

print(
    "  deterministic data-dependent ISI inflated aggregate sigma."
)

print()

print(
    "  Transition-conditioned statistics provided the better"
)

print(
    "  physical interpretation."
)

print()


# ============================================================
# 7. BATHTUB PLOT
# ============================================================

plt.figure(
    figsize=(10, 6)
)


plt.semilogy(
    bathtub_phase,
    bathtub_BER,
    marker="o",
    label="Measured BER / confidence-bound points"
)


plt.axhline(
    ber_target,
    linestyle="--",
    label="BER requirement"
)


plt.axvline(
    horizontal_left,
    linestyle=":"
)


plt.axvline(
    horizontal_right,
    linestyle=":"
)


plt.xlabel(
    "Sampling Phase [UI]"
)


plt.ylabel(
    "BER"
)


plt.title(
    "Project 9 Final - Measured Bathtub Curve"
)


plt.grid(
    True
)


plt.legend()


plt.tight_layout()


plt.show()


# ============================================================
# ============================================================
# PHASE 9.4
# BER-QUALIFIED JTOL
# ============================================================
# ============================================================


# ============================================================
# 8. LOCKED CDR
# ============================================================

Kp = 0.02

Ki = 2.5e-5


# ============================================================
# 9. FINAL BER-QUALIFIED JTOL RESULTS
# ============================================================

jtol_frequency_mhz = np.array([
    4.0,
    20.0,
    73.5,
    200.0,
    500.0,
    1000.0
])


ber_jtol_ui_pp = np.array([
    4.0,
    0.775,
    0.225,
    0.125,
    0.075,
    0.075
])


jtol_lower_bound = np.array([
    True,
    False,
    False,
    False,
    False,
    False
])


# Previous severe-failure / slip-proxy boundary

slip_jtol_ui_pp = np.array([
    4.0,
    4.0,
    2.525,
    1.275,
    1.025,
    1.025
])


# Project teaching JTOL mask

jtol_required_ui_pp = np.array([
    4.0,
    0.50,
    0.20,
    0.10,
    0.05,
    0.05
])


jtol_pass = (

    ber_jtol_ui_pp
    >=
    jtol_required_ui_pp

)


print(
    "=" * 110
)

print(
    "PHASE 9.4 - BER-QUALIFIED JTOL"
)

print(
    "=" * 110
)

print()

print(
    f"Locked CDR Kp              = {Kp}"
)

print(
    f"Locked CDR Ki              = {Ki}"
)

print()


print(
    f"{'Freq(MHz)':>12}"
    f"{'BER JTOL':>14}"
    f"{'Slip JTOL':>14}"
    f"{'Required':>14}"
    f"{'Status':>12}"
)


print(
    "-" * 70
)


for i in range(
    len(
        jtol_frequency_mhz
    )
):

    if jtol_lower_bound[i]:

        ber_text = (
            f">{ber_jtol_ui_pp[i]:.3f}"
        )

    else:

        ber_text = (
            f"{ber_jtol_ui_pp[i]:.3f}"
        )


    status = (
        "PASS"
        if jtol_pass[i]
        else
        "FAIL"
    )


    print(
        f"{jtol_frequency_mhz[i]:>12.1f}"
        f"{ber_text:>14}"
        f"{slip_jtol_ui_pp[i]:>14.3f}"
        f"{jtol_required_ui_pp[i]:>14.3f}"
        f"{status:>12}"
    )


print()

print(
    "Key JTOL conclusion:"
)

print(
    "  CDR locked / Slip=False does NOT guarantee link BER compliance."
)

print()

print(
    "  BER can fail long before a 0.5 UI cycle-slip proxy is reached."
)

print()


# ============================================================
# 10. JTOL PLOT
# ============================================================

plt.figure(
    figsize=(10, 6)
)


plt.semilogx(
    jtol_frequency_mhz * 1e6,
    slip_jtol_ui_pp,
    marker="o",
    label="0.5 UI Slip-Proxy JTOL"
)


plt.semilogx(
    jtol_frequency_mhz * 1e6,
    ber_jtol_ui_pp,
    marker="o",
    label="BER-Qualified JTOL"
)


plt.semilogx(
    jtol_frequency_mhz * 1e6,
    jtol_required_ui_pp,
    marker="o",
    linestyle="--",
    label="Project JTOL Requirement"
)


plt.xlabel(
    "SJ Frequency [Hz]"
)


plt.ylabel(
    "Maximum Tolerable SJ [UIpp]"
)


plt.title(
    "Project 9 Final - JTOL"
)


plt.grid(
    True
)


plt.legend()


plt.tight_layout()


plt.show()


# ============================================================
# ============================================================
# PHASE 9.5
# FEC
# ============================================================
# ============================================================


# ============================================================
# 11. BEHAVIORAL FEC DEFINITION
# ============================================================

fec_n = 544

fec_t = 15


print(
    "=" * 110
)

print(
    "PHASE 9.5 - PRE-FEC / POST-FEC"
)

print(
    "=" * 110
)

print()

print(
    f"Behavioral codeword length = {fec_n} bits"
)

print(
    f"Correction capability      = {fec_t} bit errors / codeword"
)

print()

print(
    "IID assumption:"
)

print(
    "  K ~ Binomial(n, p)"
)

print()

print(
    "Decoder:"
)

print(
    f"  K <= {fec_t} -> corrected"
)

print(
    f"  K >  {fec_t} -> codeword failure"
)

print()


# ============================================================
# 12. FEC CLIFF DATA
# ============================================================

fec_pre_ber = np.array([
    0.00500,
    0.00601,
    0.00700,
    0.00799,
    0.00900,
    0.01001,
    0.01100,
    0.01202,
    0.01301,
    0.01399,
    0.01498,
    0.01699,
    0.02002,
    0.02299,
    0.02602,
    0.03001
])


fec_post_ber = np.array([
    0.000000e+00,
    0.000000e+00,
    9.809322e-08,
    0.000000e+00,
    1.188725e-06,
    4.332108e-06,
    1.512868e-05,
    3.457108e-05,
    7.352941e-05,
    1.535554e-04,
    2.864828e-04,
    8.150613e-04,
    2.692488e-03,
    6.243640e-03,
    1.154024e-02,
    1.987841e-02
])


fec_cw_fail = np.array([
    0.000000e+00,
    0.000000e+00,
    3.333333e-06,
    0.000000e+00,
    4.000000e-05,
    1.433333e-04,
    5.000000e-04,
    1.140000e-03,
    2.406667e-03,
    5.063333e-03,
    9.286667e-03,
    2.615333e-02,
    8.467667e-02,
    1.929367e-01,
    3.448767e-01,
    5.671167e-01
])


fec_plot_floor = 1e-8


plt.figure(
    figsize=(9, 6)
)


plt.loglog(
    fec_pre_ber,
    fec_pre_ber,
    linestyle="--",
    label="No FEC"
)


plt.loglog(
    fec_pre_ber,
    np.maximum(
        fec_post_ber,
        fec_plot_floor
    ),
    marker="o",
    label="Post-FEC BER"
)


plt.xlabel(
    "Pre-FEC BER"
)


plt.ylabel(
    "Post-FEC BER"
)


plt.title(
    "Project 9 Final - Behavioral FEC Cliff"
)


plt.grid(
    True
)


plt.legend()


plt.tight_layout()


plt.show()


# ============================================================
# 13. FEC CLIFF INDICATOR
# ============================================================

cw_fail_teaching_threshold = 1e-3


indices = np.where(
    fec_cw_fail
    >=
    cw_fail_teaching_threshold
)[0]


if len(
    indices
) > 0:

    cliff_index = indices[0]

    cliff_pre_ber = fec_pre_ber[
        cliff_index
    ]

else:

    cliff_pre_ber = np.nan


print(
    f"Teaching FEC-cliff indicator = CW fail >= {cw_fail_teaching_threshold:.0e}"
)

print(
    f"Approximate cliff begins     = Pre-FEC BER ~ {cliff_pre_ber:.3e}"
)

print()


# ============================================================
# 14. IID VS BURST RESULT
# ============================================================

iid_pre_at_1e3 = 1.001808e-3

iid_post_at_1e3 = 0.0


burst_pre_at_1e3 = 1.002451e-3

burst_post_at_1e3 = 1.002451e-3


print(
    "Same ~1e-3 Pre-FEC BER:"
)

print()

print(
    f"IID:"
)

print(
    f"  Pre-FEC BER              = {iid_pre_at_1e3:.6e}"
)

print(
    f"  Post-FEC BER             = 0 observed errors"
)

print()

print(
    f"Burst:"
)

print(
    f"  Pre-FEC BER              = {burst_pre_at_1e3:.6e}"
)

print(
    f"  Post-FEC BER             = {burst_post_at_1e3:.6e}"
)

print()

print(
    "Therefore:"
)

print(
    "  Same Pre-FEC BER does NOT imply same FEC performance."
)

print()

print(
    "FEC performance depends on:"
)

print(
    "  n, t, Pre-FEC BER, and error correlation / burstiness."
)

print()


# ============================================================
# ============================================================
# PHASE 9.6
# FINAL COMPLIANCE-STYLE SIGN-OFF
# ============================================================
# ============================================================


# ============================================================
# 15. PROJECT-SPECIFIC REQUIREMENTS
# ============================================================

required_vertical_Q = 3.0

required_horizontal_opening = 0.150

required_post_fec_ber = 1e-5

required_burst_post_fec_ber = 1e-5


# ============================================================
# 16. FINAL STATUS
# ============================================================

vertical_status = (
    "PASS"
    if vertical_worst_Q
    >=
    required_vertical_Q
    else
    "FAIL"
)


horizontal_status = (
    "PASS"
    if horizontal_opening
    >=
    required_horizontal_opening
    else
    "FAIL"
)


jtol_status = (
    "PASS"
    if np.all(
        jtol_pass
    )
    else
    "FAIL"
)


# Phase 9.5A/B result near Pre-FEC = 1e-2

iid_fec_post = 4.33e-6


iid_fec_status = (
    "PASS"
    if iid_fec_post
    <=
    required_post_fec_ber
    else
    "FAIL"
)


burst_fec_post = 1.002e-3


burst_status = (
    "PASS"
    if burst_fec_post
    <=
    required_burst_post_fec_ber
    else
    "FAIL"
)


# ============================================================
# 17. SIGN-OFF MATRIX
# ============================================================

signoff_rows = [

    (
        "Vertical Margin",
        f"Q >= {required_vertical_Q:.1f}",
        f"{vertical_worst_Q:.4f}",
        vertical_status
    ),

    (
        "Horizontal Margin",
        f">= {required_horizontal_opening:.3f} UI @ BER=1e-3",
        f"{horizontal_opening:.4f} UI",
        horizontal_status
    ),

    (
        "BER-qualified JTOL",
        "Meet project JTOL mask",
        "All frequency points",
        jtol_status
    ),

    (
        "IID FEC",
        "Post-FEC BER <= 1e-5",
        f"{iid_fec_post:.3e}",
        iid_fec_status
    ),

    (
        "Burst FEC",
        "Post-FEC BER <= 1e-5",
        f"{burst_fec_post:.3e}",
        burst_status
    )

]


print(
    "=" * 110
)

print(
    "PHASE 9.6 - FINAL SIGN-OFF MATRIX"
)

print(
    "=" * 110
)

print()


print(
    f"{'Item':<26}"
    f"{'Requirement':<40}"
    f"{'Result':<24}"
    f"{'Status':<12}"
)


print(
    "-" * 102
)


for row in signoff_rows:

    print(
        f"{row[0]:<26}"
        f"{row[1]:<40}"
        f"{row[2]:<24}"
        f"{row[3]:<12}"
    )


print()


# ============================================================
# 18. OVERALL STATUS
# ============================================================

mandatory_status = [
    vertical_status,
    horizontal_status,
    jtol_status,
    iid_fec_status
]


mandatory_pass = all(
    status == "PASS"
    for status in mandatory_status
)


if (
    mandatory_pass
    and
    burst_status
    ==
    "PASS"
):

    overall_status = (
        "PASS"
    )


elif (
    mandatory_pass
    and
    burst_status
    ==
    "FAIL"
):

    overall_status = (
        "PASS WITH OPEN RISK"
    )


else:

    overall_status = (
        "FAIL"
    )


print(
    "=" * 110
)

print(
    f"PROJECT 9 OVERALL STATUS = {overall_status}"
)

print(
    "=" * 110
)

print()


# ============================================================
# 19. OPEN-RISK SUMMARY
# ============================================================

if burst_status == "FAIL":

    print(
        "OPEN RISK:"
    )

    print()

    print(
        "Burst-error robustness is insufficient for the"
    )

    print(
        "current simple bounded-distance FEC model."
    )

    print()

    print(
        "Root cause:"
    )

    print(
        "  Burst errors concentrate many bit errors"
    )

    print(
        f"  into one codeword and can exceed t = {fec_t}."
    )

    print()

    print(
        "Potential mitigation:"
    )

    print(
        "  1. Interleaving"
    )

    print(
        "  2. Stronger FEC"
    )

    print(
        "  3. Reduce burst-error source in the link"
    )

    print()


# ============================================================
# 20. FINAL ENGINEERING CONCLUSIONS
# ============================================================

print(
    "=" * 110
)

print(
    "PROJECT 9 - FINAL ENGINEERING CONCLUSIONS"
)

print(
    "=" * 110
)

print()


print(
    "1. Finite zero-error simulation does not prove BER = 0."
)


print(
    "   Confidence bounds must be reported."
)

print()


print(
    "2. Vertical margin must be normalized relative to"
)

print(
    "   statistical cluster spread."
)

print()


print(
    "3. Horizontal margin is BER-dependent."
)

print(
    "   Geometric eye opening alone is insufficient."
)

print()


print(
    "4. A bathtub curve is BER versus sampling phase."
)

print()


print(
    "5. Aggregate Gaussian modeling can fail when"
)

print(
    "   deterministic data-dependent ISI dominates cluster spread."
)

print()


print(
    "6. Conditional statistics expose transition-dependent"
)

print(
    "   sub-clusters and provide better physical insight."
)

print()


print(
    "7. CDR lock does not guarantee BER compliance."
)

print(
    "   BER can fail long before cycle slip."
)

print()


print(
    "8. JTOL must be evaluated versus jitter frequency."
)

print()


print(
    "9. FEC creates a cliff because the error-count"
)

print(
    "   distribution tail crosses the correction capability."
)

print()


print(
    "10. Pre-FEC BER alone does not fully determine FEC performance."
)

print(
    "    Error correlation and burstiness also matter."
)

print()


print(
    "=" * 110
)

print(
    "SIDE PROJECT 9 COMPLETE"
)

print(
    "=" * 110
)

print()

print(
    "Final status:"
)

print(
    f"    {overall_status}"
)

print()

print(
    "Next:"
)

print(
    "    SIDE PROJECT 10"
)

print(
    "    FULL SERDES LINK DESIGN & SIGN-OFF CAPSTONE"
)

print()