"""Reproduce representative cases and measure the existing MLP's training-set fit."""
import argparse, csv
import numpy as np
import matplotlib.pyplot as plt
from receiver import run_one_case, DeployedIroncladBrain, MODEL_DIR, DATA_DIR, PROJECT_ROOT

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all',action='store_true',help='include three contrast cases')
    parser.add_argument('--save',action='store_true',help='save CSV results and plots')
    args=parser.parse_args()
    data=np.loadtxt(DATA_DIR/'serdes_ml_database.csv',delimiter=',',skiprows=1)
    x,y=data[:,:6],data[:,6]
    brain=DeployedIroncladBrain()
    with np.load(MODEL_DIR/'normalization_params.npz',allow_pickle=False) as n:
        xn=(x-n['X_mean'])/(n['X_std']+1e-12)
        pred=(np.maximum(0,xn@brain.W1+brain.b1)@brain.W2+brain.b2).ravel()*n['Y_std']+n['Y_mean']
    e=pred-y
    metrics={'samples':len(y),'mae_ppm':np.mean(abs(e)),'rmse_ppm':np.sqrt(np.mean(e**2)),'r2':1-np.sum(e**2)/np.sum((y-y.mean())**2),'pearson_r':np.corrcoef(y,pred)[0,1],'mean_baseline_rmse_ppm':np.std(y)}
    print('Training-set fit:',metrics,flush=True)
    if args.save:
        with open(PROJECT_ROOT/'results'/'mlp_training_fit.csv','w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(metrics)); w.writeheader(); w.writerow(metrics)
        plt.figure(figsize=(6.4,5.2)); plt.scatter(y,pred,s=10,alpha=.45); plt.plot([-100,100],[-100,100],'k--',label='Ideal prediction'); plt.xlabel('Target offset (ppm)'); plt.ylabel('Predicted offset (ppm)'); plt.title('Existing MLP: training-set fit'); plt.legend(); plt.grid(alpha=.25); plt.tight_layout(); plt.savefig(PROJECT_ROOT/'figures'/'20_mlp_training_fit.png',dpi=150); plt.close()
    cases=[('default',20,9487,1.05)]
    if args.all: cases.extend([('changed_seed',20,9488,1.05),('negative_offset',-20,9487,1.05),('no_ml_prior',20,9487,0)])
    rows=[]; levels=np.array([-3,-1,1,3])
    for label,ppm,seed,gain in cases:
        r=run_one_case(target_ppm=ppm,seed=seed,ml_gain=gain,plot=False)
        # Output starts at TX index 1, anchored main tap delays by one symbol.
        # Fixed-alignment diagnostic does not realign after slips.
        tx=levels[np.random.RandomState(seed).randint(0,4,75000)]
        out=r['histories']['out_signals'][10000:74000]
        dec=levels[np.argmin(abs(out[:,None]-levels[None,:]),axis=1)]
        errors=int(np.count_nonzero(dec!=tx[10000:74000]))
        row={'case':label,'target_ppm':ppm,'seed':seed,'ml_gain':gain,'predicted_ppm':r['predicted_ppm'],'effective_predicted_ppm':r['effective_predicted_ppm'],'final_drift_samples':r['final_drift'],'final_compensation_samples':r['final_compensation'],'final_residual_samples':r['final_residual'],'final_slicer_mse_db':r['final_mse_db'],'fixed_alignment_errors':errors,'diagnostic_symbols':len(out),'diagnostic_ser':errors/len(out)}
        print(row,flush=True); rows.append(row)
        if args.save and label=='default':
            h=r['histories']; plt.figure(figsize=(8,4.4)); plt.plot(h['drift'],label='Physical drift'); plt.plot(h['freq_corr'],label='ML + residual CDR compensation'); plt.axvline(2000,ls='--',color='gray',label='ML inference'); plt.xlabel('Symbol index'); plt.ylabel('Samples'); plt.title('Default case: +20 ppm, seed 9487'); plt.legend(); plt.grid(alpha=.25); plt.tight_layout(); plt.savefig(PROJECT_ROOT/'figures'/'21_reproduced_default_drift.png',dpi=150); plt.close()
    if args.save:
        name='receiver_case_results.csv' if args.all else 'receiver_default_result.csv'
        with open(PROJECT_ROOT/'results'/name,'w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
if __name__=='__main__': main()
