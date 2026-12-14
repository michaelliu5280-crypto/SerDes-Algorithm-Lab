"""Run unmodified reference, export raw metrics and supplemental matched diagnostic."""
import argparse
import csv
import json
import platform
import runpy
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, default=ROOT, help='Output root (results/ and figures/reproduced/)')
parser.add_argument('--supplemental', action='store_true', help='Run combined stress with residual threshold error removed')
args = parser.parse_args()
results_dir = args.output / 'results'
fig_dir = args.output / 'figures' / 'reproduced'
results_dir.mkdir(parents=True, exist_ok=True)
fig_dir.mkdir(parents=True, exist_ok=True)
original_names = iter(['margin_summary','margin_loss','eq_workload','observed_errors'])
def save_show(*_a, **_kw):
    plt.savefig(fig_dir / (next(original_names) + '.png'), dpi=160)
    plt.close('all')
plt.show = save_show
ns = runpy.run_path(str(ROOT / 'src' / 'afe_link.py'))
rows = ns['results']
def native(x):
    if isinstance(x,np.ndarray): return x.tolist()
    if isinstance(x,np.generic): return x.item()
    raise TypeError(type(x))
(results_dir/'scenario_details.json').write_text(json.dumps(rows, default=native, indent=2)+'\n')
fields = ['name','rlm_inner','rx_bw_GHz','enob','adc_fs_mult','threshold_residual','estimated_rx_offset','agc_gain','adc_input_peak','adc_full_scale','adc_step','adc_internal_noise_sigma','clipping_rate','lock_time_ns','frequency_mean','timing_rms','ffe_pre','ffe_post','ffe_side','ffe_penalty','ffe_train_hit','ffe_dd_hit','dfe_sum','worst_margin','worst_norm_margin','errors','validation_symbols','ser']
def write_summary(filename, data):
    with (results_dir/filename).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields+['margin_loss','margin_ratio']);writer.writeheader()
        for r in data:
            rec={k:r[k] for k in fields};rec['margin_loss']=rows[0]['worst_norm_margin']-r['worst_norm_margin'];rec['margin_ratio']=r['worst_norm_margin']/rows[0]['worst_norm_margin'];writer.writerow(rec)
write_summary('scenario_summary.csv',rows)
with (results_dir/'per_level_metrics.csv').open('w',newline='') as f:
    writer=csv.writer(f);writer.writerow(['case','logical_level','cluster_mean','cluster_std','decision_margin','normalized_margin','observed_ser'])
    for r in rows:
        for i,l in enumerate(ns['LOGICAL_LEVELS']):writer.writerow([r['name'],l,r['cluster_means'][i],r['cluster_stds'][i],r['decision_margins'][i],r['normalized_margins'][i],r['per_level_ser'][i]])
labels=['Nominal','RLM .75','RX BW 26G','ENOB 4','FS .75','Threshold +.70','Combined']
def save(name):
    plt.tight_layout();plt.savefig(fig_dir/(name+'.png'),dpi=160);plt.close()
plt.figure(figsize=(10,4.8));plt.bar(labels,[100*r['clipping_rate'] for r in rows]);plt.xticks(rotation=25,ha='right');plt.ylabel('Clipped oversampled waveform (%)');plt.title('ADC clipping — final reference cases');plt.grid(axis='y',alpha=.3);save('clipping_rate')
plt.figure(figsize=(10,4.8));plt.plot(labels,[r['timing_rms'] for r in rows],marker='o');plt.xticks(rotation=25,ha='right');plt.ylabel('Centered timing standard deviation (UI)');plt.title('CDR timing variation — final 20k UI');plt.grid(alpha=.3);save('timing_variation')
plt.figure(figsize=(10,4.8));plt.bar(labels,[r['ffe_penalty'] for r in rows]);plt.axhline(.3,ls='--',label='Shared shape-noise proxy budget');plt.xticks(rotation=25,ha='right');plt.ylabel('FFE shape penalty (dB)');plt.title('Constrained FFE operating points');plt.legend();save('ffe_budget')
plt.figure(figsize=(9,5));x=np.arange(4);width=.24
for i,j in enumerate([0,5,6]):plt.bar(x+(i-1)*width,rows[j]['normalized_margins'],width,label=labels[j])
plt.xticks(x,['-3','-1','+1','+3']);plt.ylabel('Nearest decision boundary / cluster std');plt.title('Threshold-aware margin by transmitted level');plt.legend();plt.grid(axis='y',alpha=.3);save('per_level_margin')
plt.figure(figsize=(9,5));
for i,j in enumerate([0,5,6]):plt.bar(x+(i-1)*width,100*np.asarray(rows[j]['per_level_ser']),width,label=labels[j])
plt.xticks(x,['-3','-1','+1','+3']);plt.ylabel('Observed per-level SER (%)');plt.title('Decision-boundary errors concentrate on affected levels');plt.legend();plt.grid(axis='y',alpha=.3);save('per_level_ser')
if args.supplemental:
    config=dict(ns['TEST_CASES'][-1], name='COMBINED_TH_CAL_IDEAL',threshold_residual=0.0)
    print('\nSupplemental matched threshold diagnostic:',config,flush=True)
    corrected=ns['run_link'](config)
    pair=[rows[-1],corrected]
    write_summary('supplemental_threshold.csv',pair)
    (results_dir/'supplemental_threshold_details.json').write_text(json.dumps(pair,default=native,indent=2)+'\n')
    print(json.dumps(pair,default=native,indent=2))
    plt.figure(figsize=(8,4.8));
    for i,r in enumerate(pair):plt.bar(x+(i-.5)*.34,r['normalized_margins'],.34,label=['Combined residual +0.30','Combined residual 0'][i])
    plt.xticks(x,['-3','-1','+1','+3']);plt.ylabel('Normalized decision margin');plt.title('Matched combined stress: threshold-residual ablation');plt.legend();plt.grid(axis='y',alpha=.3);save('supplemental_threshold_margin')
(results_dir/'environment.json').write_text(json.dumps({'python':platform.python_version(),'numpy':np.__version__,'matplotlib':matplotlib.__version__,'platform':platform.system()},indent=2)+'\n')
