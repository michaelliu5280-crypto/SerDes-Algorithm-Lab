"""Supplemental tests using original functions; not a rerun of missing historical scripts.

Definitions are loaded without the top-level showcase. A continuous frequency
reversal is injected into the environment; combined cases use the supplied
channel runner. No CDR algorithm lines are changed.
"""
import argparse, csv, ast
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=Path('extended'));a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
source=Path(__file__).with_name('second_order_cdr.py'); tree=ast.parse(source.read_text())
# All definitions and system constants precede the first top-level print.
cut=next(i for i,n in enumerate(tree.body) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='print')
ns={'__name__':'cdr_definitions'};exec(compile(ast.Module(body=tree.body[:cut],type_ignores=[]),str(source),'exec'),ns)
base=ns['build_environment']; sps=ns['sps']; baud=ns['baud_rate']; N=300000; step=150000

def step_env(*args,**kwargs):
    env=base(*args,**kwargs);n=np.arange(env['N_total'])-env['guard'];
    # Before step +500 ppm; after step -500 ppm; continuous phase at step.
    env['true_timing']-=2*500e-6*sps*np.maximum(n-step,0)
    return env

def write(name,rows):
    with (a.output/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def lock_confirmation(f,start,end,target,window=1024,hold=1024,tol=5):
    # Trailing average is causal; all consecutive window endpoints must qualify.
    segment=f[start:end];avg=np.convolve(segment,np.ones(window)/window,'valid');ok=np.abs(avg-target)<=tol
    if len(ok)<hold:return None
    candidates=np.flatnonzero(np.convolve(ok.astype(int),np.ones(hold,dtype=int),'valid')==hold)
    return int(start+candidates[0]+window-1+hold-1) if len(candidates) else None

ns['build_environment']=step_env; rows=[]; traces={}
for order,ki in [('first_order_matched_model',0.0),('second_order',2.5e-5)]:
    ns['Ki']=ki
    r=ns['run_second_order_cdr'](N=N,ppm=500,steady_start=20000)
    f=r['freq_history']/sps*1e6;t=r['timing_history']/sps;wrapped=(t+.5)%1-.5
    pre=slice(20000,step);post=slice(step+20000,N)
    first=lock_confirmation(f,0,step,-500) if ki else None
    second=lock_confirmation(f,step,N,500) if ki else None
    off=np.rint(t[step:]).astype(int)
    rows.append(dict(model=order,Ki=ki,pre_freq_mean_ppm=np.mean(f[pre]),post_freq_mean_ppm=np.mean(f[post]),post_freq_std_ppm=np.std(f[post]),pre_wrapped_std_UI=np.std(wrapped[pre]),post_wrapped_std_UI=np.std(wrapped[post]),pre_wrapped_bias_UI=np.mean(wrapped[pre]),post_wrapped_bias_UI=np.mean(wrapped[post]),peak_post_step_abs_wrapped_UI=np.max(np.abs(wrapped[step:step+20000])),first_confirmation_index=first,reversal_confirmation_index=second,reversal_confirmation_ns=(second-step)/baud*1e9 if second is not None else None,post_nonzero_nearest_UI=int(np.count_nonzero(off)),post_nearest_UI_transitions=int(np.count_nonzero(np.diff(off))),errors_after_20000=r['errors'],symbols_after_20000=r['count']))
    traces[order]=(f,wrapped)
    print(rows[-1],flush=True)
write('supplemental_frequency_step.csv',rows)
fig,ax=plt.subplots();f=traces['second_order'][0];ax.plot(np.arange(0,N,32),f[::32],lw=.7,label='Second-order raw frequency state');ax.plot([0,step,step,N],[-500,-500,500,500],ls='--',label='Ideal compensation');ax.set(xlabel='Symbol index (UI)',ylabel='Frequency correction (ppm)',title='Supplemental continuous +500 to -500 ppm reversal');ax.legend();ax.grid(alpha=.3);fig.tight_layout();fig.savefig(a.output/'supplemental_frequency_step.png',dpi=160);plt.close(fig)
fig,ax=plt.subplots();
for name,(_,w) in traces.items():
    # Nonoverlapping 512-UI windows; RMS includes static phase bias.
    k=512;m=len(w)//k;v=np.sqrt(np.mean(w[:m*k].reshape(-1,k)**2,axis=1));ax.plot(np.arange(m)*k,v,label=name.replace('_',' '),lw=1)
ax.axvline(step,ls='--',color='gray');ax.set(xlabel='Symbol index (UI)',ylabel='Wrapped phase RMS (UI)',title='Matched-model first- vs second-order comparison');ax.legend();ax.grid(alpha=.3);fig.tight_layout();fig.savefig(a.output/'supplemental_matched_order_rms.png',dpi=160);plt.close(fig)
ns['build_environment']=base;ns['Ki']=2.5e-5;rows=[]
for amp in [.15,.30]:
    r=ns['run_channel_validation'](h=ns['h_B'],ppm=500,rj_ui=.02,sj_freq_hz=73.5e6,sj_pp_ui=amp,noise_sigma=.05,training_symbols=5000,tracking_symbols=120000,settling_ignore=10000)
    rows.append(dict(SJ_UIpp=amp,**r));print(rows[-1],flush=True)
write('supplemental_combined_stress.csv',rows)
