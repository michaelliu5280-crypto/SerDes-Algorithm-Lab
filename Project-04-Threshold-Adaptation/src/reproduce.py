"""Run both unchanged historical scripts headlessly and export reproducible evidence."""
import argparse
import contextlib
import csv
import io
import platform
import runpy
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def write_csv(path, header, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def run_source(source, names, figures, results):
    index = 0
    original_show = plt.show
    def save_show(*args, **kwargs):
        nonlocal index
        fig = plt.gcf()
        fig.tight_layout()
        fig.savefig(figures / (names[index] + '.png'), dpi=150)
        plt.close(fig)
        index += 1
    plt.show = save_show
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log):
            state = runpy.run_path(str(source), run_name='__main__')
    finally:
        plt.show = original_show
        plt.close('all')
    assert index == len(names), (source.name, index)
    (results / (source.stem + '.txt')).write_text(log.getvalue(), encoding='utf-8')
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('reproduction'))
    args = parser.parse_args()
    results, figures = args.output / 'results', args.output / 'figures'
    results.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    src = Path(__file__).resolve().parent
    b = run_source(src/'block_adaptive_alpha.py', ['block_ser','block_alpha'], figures, results)
    d = run_source(src/'adaptive_dd_map.py', ['dd_map_threshold_tracking','dd_map_mode_switching','dd_map_common_mode'], figures, results)
    write_csv(results/'block_history.csv', ['block','offset','T1','T2','T3','alpha','max_threshold_error','SER'],
              ((i,b['offset'][i*b['block_size']],*b['threshold_history'][i],b['alpha_history'][i],b['error_history'][i],b['ser_history'][i]) for i in range(b['num_blocks'])))
    n = d['N']; wrong = d['decisions'] != d['tx_index']
    # Full thresholds/mode traces permit independent checks of detection and settling.
    write_csv(results/'dd_map_trace.csv', ['sample','offset','T1','T2','T3','common_mode_innovation','mu','fast_mode','symbol_error'],
              ((i,d['offset'][i],d['T1_full'][i],d['T2_full'][i],d['T3_full'][i],d['cm_full'][i],d['mu_full'][i],int(d['mode_full'][i]),int(wrong[i])) for i in range(n)))
    regions = [('steady_1',10000,40000),('step_1_transient',40000,41000),('steady_2',50000,70000),('step_2_transient',70000,71000),('steady_3',80000,n)]
    write_csv(results/'dd_map_regions.csv', ['region','start_inclusive','end_exclusive','symbols','errors','SER','mean_T2_error','std_T2_error','fast_samples'],
              ((name,a,z,z-a,int(wrong[a:z].sum()),float(wrong[a:z].mean()),float(np.mean(d['T2_full'][a:z]-d['offset'][a:z])),float(np.std(d['T2_full'][a:z]-d['offset'][a:z])),int(d['mode_full'][a:z].sum())) for name,a,z in regions))
    write_csv(results/'dd_map_summary.csv', ['metric','value'], [(k,d[k]) for k in ['detection_delay1','detection_delay2','settle1','settle2','fast_count','N']]+[('fast_ratio',d['fast_count']/n),('overall_SER',wrong.mean())]+[(f'T{i+1}_final',v) for i,v in enumerate(d['thresholds'])])
    write_csv(results/'block_summary.csv', ['metric','value'], [(k,b[k]) for k in ['peak_ser_step1','peak_ser_step2','avg_steady_ser','std_T2','switch_count']]+[('steady_T2_residual_std',np.std(b['threshold_history'][b['steady_mask'],1]-b['offset'][::b['block_size']][b['steady_mask']]))])
    # Derived zoom view: no additional receiver or tuning experiment.
    for step in (d['step1'],d['step2']):
        a,z=step-200,step+2000
        x=np.arange(a,z)-step
        fig,ax=plt.subplots(figsize=(9,4.5))
        ax.plot(x,d['T2_full'][a:z],label='Estimated T2')
        ax.plot(x,d['offset'][a:z],'--',label='Ideal T2')
        ax.fill_between(x,0,1,where=d['mode_full'][a:z].astype(bool),transform=ax.get_xaxis_transform(),alpha=.15,label='FAST mode')
        ax.axvline(0,color='k',ls=':',lw=1)
        ax.set(xlabel='Samples relative to offset step',ylabel='Threshold (normalized amplitude)',title=f'T2 transition at sample {step:,}')
        ax.grid(alpha=.3);ax.legend();fig.tight_layout();fig.savefig(figures/f'dd_map_step_{step}.png',dpi=150);plt.close(fig)
    (results/'environment.txt').write_text(f'Python {platform.python_version()}\nNumPy {np.__version__}\nMatplotlib {matplotlib.__version__}\n',encoding='utf-8')
    print('Exported results to',args.output)


if __name__ == '__main__':
    main()
