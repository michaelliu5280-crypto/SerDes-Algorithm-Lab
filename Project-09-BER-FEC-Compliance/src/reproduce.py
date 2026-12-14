"""Re-run the original closure report, export its historical arrays and derived metrics.
Does not re-simulate the source of those arrays. Run from any working directory.
"""
from pathlib import Path
import contextlib
import csv
import io
import json
import runpy
import sys
import platform
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results'
FIG = ROOT / 'figures' / 'reproduced'
OUT.mkdir(exist_ok=True, parents=True)
FIG.mkdir(exist_ok=True, parents=True)

def write_csv(name, header, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

if __name__ == '__main__':
    names = iter(['closure_bathtub', 'closure_jtol', 'closure_fec_cliff'])
    show = plt.show
    def save_show(*args, **kwargs):
        plt.gcf().savefig(FIG / (next(names)+'.png'), dpi=160, bbox_inches='tight')
        plt.close('all')
    plt.show = save_show
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer):
            d = runpy.run_path(str(ROOT / 'src' / 'closure_report.py'))
    finally:
        plt.show = show
    (OUT / 'closure_run.log').write_text(buffer.getvalue(), encoding='utf-8')
    rows = d['vertical_results']; write_csv('vertical_margin.csv', list(rows[0]), [list(r.values()) for r in rows])
    write_csv('historical_bathtub.csv', ['phase_ui','ber_display','point_type'], [(round(float(x), 3), y, 'zero_error_upper_bound_display' if y == d['zero_error_display'] else 'observed_ber') for x,y in zip(d['bathtub_phase'], d['bathtub_BER'])])
    # Last PASS and first FAIL transcribed from the original report, Phase 9.4C.
    lp = [4,.75,.20,.10,.05,.05]; ff = ['',.80,.25,.15,.10,.10]
    write_csv('historical_jtol.csv', ['frequency_mhz','ber_boundary_estimate_or_lower_bound_ui_pp','right_censored','last_tested_pass_ui_pp','first_tested_fail_ui_pp','slip_proxy_boundary_estimate_or_lower_bound_ui_pp','slip_proxy_right_censored','teaching_mask_ui_pp','last_pass_meets_mask'], [(f,b,c,l,h,s,i<2,m,l>=m) for i,(f,b,c,l,h,s,m) in enumerate(zip(d['jtol_frequency_mhz'],d['ber_jtol_ui_pp'],d['jtol_lower_bound'],lp,ff,d['slip_jtol_ui_pp'],d['jtol_required_ui_pp']))])
    write_csv('historical_fec_cliff.csv',['pre_ber','post_ber','codeword_failure_rate'],zip(d['fec_pre_ber'],d['fec_post_ber'],d['fec_cw_fail']))
    write_csv('signoff.csv',['item','requirement','result','status'],d['signoff_rows'])
    summary = {k:float(d[k]) for k in ['zero_error_upper_exact','zero_error_upper_rule3','vertical_worst_Q','horizontal_left','horizontal_right','horizontal_opening','horizontal_opening_ps','cliff_pre_ber','iid_fec_post','burst_fec_post']}
    summary.update(overall_status=d['overall_status'], vertical_worst_eye=str(d['vertical_worst_eye']), evidence_scope='Recalculated from original closure inputs; historical arrays are not re-simulated.')
    (OUT/'closure_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (OUT/'environment.json').write_text(json.dumps({'python':platform.python_version(),'numpy':np.__version__,'matplotlib':matplotlib.__version__},indent=2)+'\n')
    print(buffer.getvalue())
