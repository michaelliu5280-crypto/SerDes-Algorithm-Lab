"""Supplemental integral-gain comparison using the supplied generic runner."""
import argparse, ast, csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=Path('gain_sweep'));a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
source=Path(__file__).with_name('second_order_cdr.py');tree=ast.parse(source.read_text());cut=next(i for i,n in enumerate(tree.body) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='print');ns={'__name__':'cdr_definitions'};exec(compile(ast.Module(body=tree.body[:cut],type_ignores=[]),str(source),'exec'),ns)
rows=[];fig,ax=plt.subplots()
for ki in [2e-4,1e-4,5e-5,2.5e-5]:
    ns['Ki']=ki
    r=ns['run_second_order_cdr'](N=300000,ppm=50,steady_start=250000)
    p200=ns['run_second_order_cdr'](N=80000,ppm=50,sj_freq_hz=200e6,sj_pp_ui=.05,steady_start=10000)
    d=dict(Ki=ki,baseline_freq_mean_ppm=r['freq_mean'],baseline_freq_std_ppm=r['freq_std'],baseline_wrapped_std_UI=r['timing_rms'],baseline_errors=r['errors'],baseline_count=r['count'],baseline_dominant_ui_offset=r['ui_slip'],residual_200MHz_dB=p200['H_res_db'],residual_200MHz_ratio=p200['H_res'],freq_std_200MHz_ppm=p200['freq_std']);rows.append(d);print(d,flush=True)
    f=r['freq_history']/ns['sps']*1e6;ax.plot(np.arange(250000,300000,32),f[250000::32],lw=.7,label=f'Ki={ki:g}')
ax.axhline(-50,ls='--',color='gray');ax.set(xlabel='Symbol index (UI)',ylabel='Frequency correction (ppm)',title='Supplemental integral-gain steady-state comparison');ax.legend();ax.grid(alpha=.3);fig.tight_layout();fig.savefig(a.output/'supplemental_gain_state.png',dpi=160);plt.close(fig)
with (a.output/'supplemental_gain_sweep.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
fig,ax=plt.subplots();ax.semilogx([r['Ki'] for r in rows],[r['baseline_freq_std_ppm'] for r in rows],marker='o');ax.set(xlabel='Integral gain Ki',ylabel='Steady-state frequency-state std (ppm)',title='Integral gain vs frequency-estimate noise');ax.grid(alpha=.3);fig.tight_layout();fig.savefig(a.output/'supplemental_gain_noise.png',dpi=160);plt.close(fig)
