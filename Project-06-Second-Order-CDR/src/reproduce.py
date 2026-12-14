"""Run the unmodified showcase and export measured cases only (tests 1–5)."""
import argparse,csv,json,platform,runpy
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path('reproduced'));a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=True);figdir=a.output/'figures';figdir.mkdir(exist_ok=True)
names=iter(['residual_transfer','channel_stress','rj_stress','frequency_tracking','bandwidth_comparison'])
def save_show(*args,**kwargs):
    name=next(names)
    ax=plt.gca()
    if name=='rj_stress':
        ax.set_ylabel('Wrapped timing standard deviation (UI)')
        ax.set_title('RJ stress: input vs residual timing variation')
        ax.lines[0].set_label('Residual wrapped timing std')
        ax.legend()
    elif name=='bandwidth_comparison':
        ax.set_xticks([0,1],['First-order (Project 05 reference)','Second-order (live)'])
    plt.savefig(figdir/(name+'.png'),dpi=160,bbox_inches='tight');plt.close('all')
plt.show=save_show
s=runpy.run_path(str(Path(__file__).with_name('second_order_cdr.py')))
def save(name,rows):
    with (a.output/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def metrics(r,start):
    d={k:r[k] for k in ['errors','count','ser','timing_bias','timing_rms','freq_mean','freq_std','ui_slip','H_res','H_res_db']}
    offsets=np.rint(r['timing_history'][start:]/s['sps']).astype(int)
    d['nonzero_nearest_ui_count']=int(np.count_nonzero(offsets));d['nearest_ui_transitions']=int(np.count_nonzero(np.diff(offsets)));return d
save('residual_transfer',[dict(frequency_MHz=f,H_res=h,H_res_db=db) for f,h,db in s['bw_results']])
save('channel_stress',[dict(channel=n,span_UI=span,**r) for n,span,r in s['channel_results']])
save('sj_stress',[dict(frequency_MHz=f,SJ_UIpp=amp,**metrics(r,10000)) for f,amp,r in s['sj_results']])
save('rj_stress',[dict(RJ_UI_RMS=v,**metrics(r,10000)) for v,r in s['rj_results']])
save('static_ppm',[dict(input_ppm=v,**metrics(r,20000)) for v,r in s['ppm_results']])
(a.output/'environment.json').write_text(json.dumps(dict(python=platform.python_version(),numpy=np.__version__,matplotlib=matplotlib.__version__,bandwidth_MHz=s['bw_estimate'],peak_sampled_MHz=s['peak_entry'][0],peak_sampled_dB=s['peak_entry'][2]),indent=2)+'\n')
fig,ax=plt.subplots()
for v,r in s['ppm_results']:
    ax.plot(np.arange(0,len(r['freq_history']),32),r['freq_history'][::32]/s['sps']*1e6,label=f'{v} ppm input',lw=.9)
ax.set(xlabel='Symbol index (UI)',ylabel='Frequency correction (ppm)',title='Static frequency acquisition and correction');ax.legend();ax.grid(alpha=.3);fig.tight_layout();fig.savefig(figdir/'frequency_state_trace.png',dpi=160);plt.close(fig)
fig,ax=plt.subplots()
for f,amp,r in s['sj_results']:
    ax.scatter(f,r['H_res_db'])
ax.axhline(0,ls='--',color='gray');ax.set(xlabel='SJ frequency (MHz)',ylabel='Residual transfer (dB)',title='0.30 UIpp sinusoidal jitter stress');ax.grid(alpha=.3);fig.tight_layout();fig.savefig(figdir/'sj_stress.png',dpi=160);plt.close(fig)
