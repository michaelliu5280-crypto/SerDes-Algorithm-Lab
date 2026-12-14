"""Reproduce final experiments with unchanged model; export diagnostics and figures."""
from pathlib import Path
import csv
import platform
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import first_order_cdr as model

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results'
FIG = ROOT / 'figures' / 'reproduced'
OUT.mkdir(exist_ok=True, parents=True)
FIG.mkdir(exist_ok=True, parents=True)


def save(name):
    plt.tight_layout()
    plt.savefig(FIG / (name + '.png'), dpi=160, bbox_inches='tight')
    plt.close()


def table(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    # Use original functions; capture the original plots instead of displaying them.
    plt.show = lambda: save('acquisition_original_style')
    results = model.final_jtol_validation()
    env = model.build_environment(model.N)
    rows = []
    for r in results:
        lock = r['lock_index']
        errors = np.flatnonzero(r['cdr_decisions'] != env['target_symbols'])
        err = r['relative_error_history']
        post = err[lock:] if lock is not None else err
        nearest_ui = np.rint(post / model.SPS).astype(int)
        count_out = int(np.sum(nearest_ui != 0))
        denom = model.N - lock if lock is not None else None
        rows.append(dict(case=r['name'],frequency_hz=r['sj_freq_hz'],sj_ui_pp=r['sj_amp_pp_ui'],symbols=model.N,lock_index=lock,lock_confirmation_index=lock+model.LOCK_WINDOW-1 if lock is not None else None,lock_ns=r['lock_time_ns'],total_errors=r['total_errors'],total_ser=r['total_ser'],post_lock_symbols=denom,post_lock_errors=r['post_lock_errors'],post_lock_ser=r['post_lock_ser'],wrapped_rms_ui=r['wrapped_rms_ui'],mean_ui_slip_proxy=r['ui_slip'],post_lock_nonzero_nearest_ui_samples=count_out,post_lock_nearest_ui_changes=int(np.count_nonzero(np.diff(nearest_ui))),post_lock_max_abs_unwrapped_ui=float(np.max(np.abs(post))/model.SPS),iid_zero_error_upper95=1-0.05**(1/denom) if denom and r['post_lock_errors']==0 else None,error_indices=';'.join(map(str,errors)),original_pass=r['passed']))
    table('validation.csv', rows)
    plt.figure(figsize=(8.4,4.5))
    for r in results:
        plt.plot(np.arange(700),r['relative_error_history'][:700]/model.SPS,label=r['name'],linewidth=1)
    plt.axhline(.25,ls='--',color='gray');plt.axhline(-.25,ls='--',color='gray');plt.axvline(results[0]['lock_index'],ls=':',color='black',label='Start of qualifying window')
    plt.xlabel('Symbol index');plt.ylabel('Unwrapped timing error (UI)');plt.title('Acquisition under three selected SJ cases');plt.legend(fontsize=8);plt.grid(alpha=.3);save('acquisition_comparison')
    plt.figure(figsize=(8.4,4.5))
    r=results[0];err=r['relative_error_history'];indices=np.flatnonzero(r['cdr_decisions']!=env['target_symbols']);plt.plot(np.arange(300),err[:300]/model.SPS,label='Timing error');plt.scatter(indices[indices<300],err[indices[indices<300]]/model.SPS,color='tab:red',label='Symbol error',zorder=5);plt.axvline(r['lock_index'],ls='--',label='Window start');plt.axvline(r['lock_index']+model.LOCK_WINDOW-1,ls=':',label='Window confirmed (truth-based)');plt.axhline(.25,color='gray',ls=':');plt.axhline(-.25,color='gray',ls=':');plt.xlabel('Symbol index');plt.ylabel('Unwrapped timing error (UI)');plt.title('Acquisition errors and retrospective lock criterion');plt.legend(fontsize=8);plt.grid(alpha=.3);save('acquisition_error_events')
    plt.figure(figsize=(8.4,4.5));plt.bar([r['name'].replace(' / ','\n') for r in results],[r['wrapped_rms_ui'] for r in results]);plt.ylabel('Post-lock wrapped RMS (UI)');plt.title('Residual timing RMS at tested SJ points');plt.grid(axis='y',alpha=.3);save('validation_rms')
    plt.show = lambda: save('residual_transfer_db')
    transfer,db=model.final_tracking_bandwidth()
    table('residual_transfer.csv',[dict(frequency_hz=f,sj_ui_pp=model.BW_SJ_PP_UI,symbols=80000,discard_symbols=5000,h_res=h,h_res_db=d) for f,h,d in zip(model.BW_FREQS_HZ,transfer,db)])
    plt.figure(figsize=(8.4,4.5));plt.semilogx(model.BW_FREQS_HZ/1e6,transfer,marker='o');plt.axhline(10**(-3/20),ls='--',label='-3 dB');plt.axhline(1,ls=':',label='No rejection');plt.xlabel('SJ frequency (MHz)');plt.ylabel('Residual / injected SJ amplitude');plt.title('Residual jitter transfer (original projection estimator)');plt.legend();plt.grid(alpha=.3);save('residual_transfer_linear')
    (OUT/'environment.json').write_text(json.dumps(dict(python=platform.python_version(),numpy=np.__version__,matplotlib=matplotlib.__version__,platform=platform.system()),indent=2)+'\n')
    print('\nDetailed diagnostics exported to results/.')

if __name__=='__main__':
    main()
