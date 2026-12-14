"""Re-run original baseline/combined cases and optional reconstructed corners.
Original file remains byte-identical. Corner experiments are explicitly new.
"""
import argparse
import contextlib
import csv
import json
import platform
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

FIG_NAMES = ['channel_frequency_response', 'cdr_frequency_tracking', 'cdr_timing_full_run', 'acquisition_zoom', 'ffe_training', 'dfe_training', 'joint_dd_ffe', 'joint_dd_dfe', 'final_pam4_clusters']
ORIGINAL = ['baseline', 'combined']
CORNERS = ['reflection', 'deep_notch', 'package', 'crosstalk']
KEYS = ['lock_index','lock_time_ns','lock_average_window','lock_window','timing_reference_UI','frequency_reference_ppm','frequency_mean_ppm','frequency_std_ppm','timing_bias_UI','timing_jitter_rms_UI','measured_RJ_UI','H_res','H_res_dB','ui_slip_samples','ffe_w1_limit','ffe_w1_after_training','ffe_early_mse','ffe_late_mse','ffe_gain','dfe_after_training','dfe_early_mse','dfe_late_mse','ffe_w1_final','ffe_noise_penalty_db','ffe_limit_hit_rate','dfe_taps_final','ffe_late_std','dfe_late_std','dd_errors','dd_length','dd_observed_ser','longest_dd_burst','N_validation','validation_errors','validation_observed_ser','longest_validation_burst','cluster_means','cluster_stds','eye_quality','worst_eye_quality','ffe_start','ffe_end','dfe_start','dfe_end','dd_start','dd_end','validation_start','validation_end','main_cursor_index','main_cursor_value']

def insert_before(source, marker, code):
    if source.count(marker) != 1:
        raise ValueError('Unexpected source layout: '+marker)
    return source.replace(marker, code+'\n\n'+marker, 1)

def make_source(case):
    source = Path(__file__).with_name('channel_equalization.py').read_text(encoding='utf-8')
    assert source.count('SCENARIO = "baseline"') == 1
    if case in ORIGINAL:
        return source.replace('SCENARIO = "baseline"', f'SCENARIO = "{case}"', 1)
    # New corner reconstructions: original loop and adaptation untouched.
    if case == 'reflection':
        source = insert_before(source, 'tx_pulse = np.ones(', '''# Supplemental reflection: 12% delayed copy, +3 UI, DC renormalized.
h_channel = np.convolve(h_channel, np.r_[1.0, np.zeros(3*sps-1), 0.12])
h_channel /= h_channel.sum()
''')
    elif case == 'deep_notch':
        source = insert_before(source, 'H_mag = (', '''# Supplemental notch: 12 dB Gaussian dip in loss, center 18 GHz, sigma 2 GHz.
IL_db += 12.0 * np.exp(-0.5*((freq_ghz-18.0)/2.0)**2)
''')
    elif case == 'package':
        source = insert_before(source, 'H_mag = (', '''# Supplemental package proxy: assumed linear extra roll-off, 4 dB at 28 GHz;
# 4 dB Gaussian resonance dip at 24 GHz, sigma 1.5 GHz.
IL_db += 4.0*freq_ghz/28.0 + 4.0*np.exp(-0.5*((freq_ghz-24.0)/1.5)**2)
''')
    elif case == 'crosstalk':
        source = insert_before(source, 'np.random.seed(2)', '''# Supplemental independent aggressor: seed 41, same channel,
# sample-spaced transition weighting [1,-1], +0.5 UI delay, -20 dB RMS.
aggressor_symbols = np.random.default_rng(41).choice(levels, size=N_symbols)
aggressor_wave = np.convolve(np.repeat(aggressor_symbols,sps), h_channel, mode='full')
aggressor_wave = np.convolve(aggressor_wave,[1.0,-1.0],mode='full')[:len(rx_channel)]
xt = np.r_[np.zeros(sps//2),aggressor_wave][:len(rx_channel)]
xt *= 0.1*np.sqrt(np.mean(rx_channel**2))/np.sqrt(np.mean(xt**2))
xt_measured_db = 20*np.log10(np.sqrt(np.mean(xt**2))/np.sqrt(np.mean(rx_channel**2)))
rx_channel = rx_channel + xt
''')
    else:
        raise ValueError(case)
    return source

def run(case, out):
    dest = out/case
    dest.mkdir(parents=True,exist_ok=True)
    source = make_source(case)
    idx=0
    orig_show=plt.show
    def show(*args,**kwargs):
        nonlocal idx
        name=FIG_NAMES[idx]
        # Original frequency plot does not represent reflection/crosstalk changes.
        # Save only relevant original plots for supplemental experiments.
        if case in ORIGINAL or (idx in (1,2,8)):
            plt.gcf().savefig(dest/(name+'.png'),dpi=150,bbox_inches='tight')
        plt.close('all')
        idx+=1
    plt.show=show
    ns={'__name__':'__main__'}
    try:
        with (dest/'run.log').open('w',encoding='utf-8') as f, contextlib.redirect_stdout(f):
            print('Runner case:',case)
            print('Evidence:', 'original scenario' if case in ORIGINAL else 'supplemental reconstructed channel; original log scenario field is baseline')
            exec(compile(source,'channel_equalization.py','exec'),ns)
    finally:
        plt.show=orig_show
        plt.close('all')
    metrics={k:np.asarray(ns[k]).tolist() for k in KEYS}
    metrics['total_timing_rms_UI']=float(np.sqrt(np.mean(ns['validation_timing']**2)))
    metrics['independent_error_count']=int(np.count_nonzero(ns['validation_targets']!=ns['validation_decisions']))
    metrics['dfe_magnitude_sum']=float(np.sum(np.abs(ns['dfe_taps_final'])))
    metrics['scenario']=case
    metrics['evidence']='original' if case in ORIGINAL else 'supplemental'
    metrics['nyquist_loss_db']=float(np.interp(28.0,ns['freq_ghz'][:len(ns['freq_ghz'])//2],ns['IL_db'][:len(ns['freq_ghz'])//2]))
    metrics['zero_error_upper_95_iid']=float(-np.expm1(np.log(0.05)/metrics['N_validation'])) if not metrics['validation_errors'] else None
    if case=='crosstalk': metrics['crosstalk_measured_db']=float(ns['xt_measured_db'])
    if case != 'combined':
        metrics['H_res']=None; metrics['H_res_dB']=None
    # Independent count consistency, shape constraint and frozen interval.
    assert metrics['independent_error_count']==metrics['validation_errors']
    assert metrics['ffe_noise_penalty_db']<=0.3+1e-10
    assert idx==len(FIG_NAMES)
    (dest/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n',encoding='utf-8')
    print(case,metrics['N_validation'],metrics['validation_errors'],metrics['worst_eye_quality'])
    return metrics

def summarize(rows,out):
    fields=['scenario','evidence','lock_time_ns','lock_average_window','frequency_mean_ppm','frequency_std_ppm','timing_bias_UI','timing_jitter_rms_UI','total_timing_rms_UI','H_res_dB','ui_slip_samples','ffe_w1_final','ffe_noise_penalty_db','ffe_limit_hit_rate','dfe_magnitude_sum','dd_errors','dd_length','N_validation','validation_errors','validation_observed_ser','worst_eye_quality','longest_validation_burst','zero_error_upper_95_iid']
    with (out/'scenario_summary.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
    (out/'environment.json').write_text(json.dumps({'python':platform.python_version(),'numpy':np.__version__,'matplotlib':matplotlib.__version__},indent=2)+'\n')
    if len(rows)>1:
        for key,ylabel in [('worst_eye_quality','Worst normalized eye quality'),('dfe_magnitude_sum','DFE coefficient L1 norm'),('timing_jitter_rms_UI','Centered timing standard deviation (UI)')]:
            plt.figure(figsize=(8,4));plt.bar([r['scenario'] for r in rows],[r[key] for r in rows]);plt.ylabel(ylabel);plt.xticks(rotation=25,ha='right');plt.grid(axis='y',alpha=.25);plt.tight_layout();plt.savefig(out/(key+'.png'),dpi=150);plt.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case',choices=['all','original']+ORIGINAL+CORNERS,default='original')
    p.add_argument('--output',type=Path,default=Path('reproduced_output'))
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    cases=ORIGINAL+CORNERS if args.case=='all' else ORIGINAL if args.case=='original' else [args.case]
    summarize([run(c,args.output) for c in cases],args.output)
