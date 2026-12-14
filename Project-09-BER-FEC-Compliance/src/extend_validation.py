"""Independent supplemental experiments, not recovery of missing historical scripts.
All random generators use explicit seeds. Outputs are behavioral, not compliance tests.
"""
from pathlib import Path
import csv
import json
import math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import scipy
from scipy.special import ndtr
from scipy.stats import binom
from scipy.signal import lfilter
from reproduce import write_csv, OUT, FIG

LEVEL = np.array([-3., -1., 1., 3.])
TH = np.array([-2., 0., 2.])
GRAY = np.array([[0,0],[0,1],[1,1],[1,0]])
HAM = np.sum(GRAY[:,None,:] != GRAY[None,:,:],axis=2)

def save(name):
    plt.grid(alpha=.25); plt.tight_layout(); plt.savefig(FIG/(name+'.png'),dpi=160); plt.close()

def counts(tx, y):
    rx = np.searchsorted(TH,y,side='right')
    mat = np.bincount(4*tx+rx,minlength=16).reshape(4,4)
    return int(mat.sum()-np.trace(mat)),int((mat*HAM).sum()),mat

def gaussian_bit_error(y, labels, groups):
    """Empirical group priors and normal tails, full Gray Hamming weights."""
    total = 0.0
    sizes=np.bincount(groups); sums=np.bincount(groups,weights=y); squares=np.bincount(groups,weights=y*y)
    # Map each group to its unique current-symbol label.
    label_sums=np.bincount(groups,weights=labels)
    for g in np.flatnonzero(sizes):
        j=int(round(label_sums[g]/sizes[g])); mu=sums[g]/sizes[g]; sd=math.sqrt(max(squares[g]/sizes[g]-mu*mu,0))
        z=(TH-mu)/max(sd,1e-15)
        # Avoid cancellation of tiny upper-tail probabilities.
        probs=np.array([ndtr(z[0]), *[(ndtr(-lo)-ndtr(-hi)) if lo>0 else (ndtr(hi)-ndtr(lo)) for lo,hi in zip(z[:-1],z[1:])], ndtr(-z[-1])])
        total += sizes[g]/len(y)*np.dot(probs,HAM[j])/2
    return float(total)

def confidence():
    ns=np.array([1000,10000,100000,1000000],dtype=float)
    write_csv('zero_error_confidence.csv',['symbols','exact_95_upper','rule_of_three'],zip(ns.astype(int),-np.expm1(np.log(.05)/ns),3/ns))
    write_csv('required_test_length.csv',['target_ser','required_zero_error_symbols'],[(p, math.ceil(math.log(.05)/math.log1p(-p))) for p in [1e-3,1e-4,1e-5,1e-6,1e-9,1e-12]])
    z=1.959963984540054
    rows=[]
    for n,k in [(100000,k) for k in (1,3,10,35,100,1000)]+[(117000,35),(117052,35)]:
        p=k/n; den=1+z*z/n; c=(p+z*z/(2*n))/den; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
        rows.append((n,k,p,c-h,c+h,h/p))
    write_csv('wilson_intervals.csv',['symbols','errors','ser','wilson_95_low','wilson_95_high','relative_half_width'],rows)
    n=np.logspace(2,7,300); plt.figure(figsize=(8,4.8))
    for p in [1e-3,1e-4,1e-5,1e-6]:plt.semilogx(n,np.exp(n*np.log1p(-p)),label=f'SER={p:g}')
    plt.xlabel('Tested symbols');plt.ylabel('Probability of zero errors');plt.title('IID finite-observation probability');plt.legend();save('zero_error_probability')

def awgn():
    rng=np.random.default_rng(901);tx=rng.integers(0,4,500000); noise=rng.normal(size=len(tx));rows=[]; mats=[]
    for s in [.35,.65,1.,1.5]:
        se,be,mat=counts(tx,LEVEL[tx]+s*noise)
        rows.append((s,len(tx),se,be,se/len(tx),be/(2*len(tx)),be/(2*se),10*np.log10(5/s**2),10*np.log10(5/(2*s*s)),10*np.log10(5/(4*s*s))))
        for i in range(4):
            for j in range(4):mats.append((s,LEVEL[i],LEVEL[j],int(mat[i,j]),mat[i,j]/mat[i].sum(),HAM[i,j]))
        if s==1.:
            plt.figure(figsize=(6,5)); a=mat/mat.sum(axis=1,keepdims=True);plt.imshow(a,vmin=0,vmax=1);plt.colorbar(label='Conditional probability');plt.xticks(range(4),LEVEL);plt.yticks(range(4),LEVEL);plt.xlabel('Detected level');plt.ylabel('Transmitted level');plt.title('Independent Gray PAM4 AWGN, sigma=1')
            for i in range(4):
                for j in range(4):plt.text(j,i,f'{a[i,j]:.3f}',ha='center',va='center',color='white' if a[i,j]<.5 else 'black')
            plt.tight_layout();plt.savefig(FIG/'awgn_transition_matrix.png',dpi=160);plt.close()
    write_csv('supplemental_awgn.csv',['sigma','symbols','symbol_errors','bit_errors','ser','ber','ber_over_ser','sample_snr_db','es_n0_db','eb_n0_db'],rows)
    write_csv('supplemental_transition_matrix.csv',['sigma','tx_level','rx_level','count','row_probability','hamming_distance'],mats)

def bathtub():
    # Independently constructed 20-GHz causal first-order channel, 56 GBd,
    # 32 samples/UI, white noise sigma .08 before interpolation.
    rng=np.random.default_rng(902); n=500000; sps=32; baud=56e9
    tx=rng.integers(0,4,n+4); a=np.exp(-2*np.pi*20e9/(baud*sps))
    x=lfilter([1-a],[1,-a],np.repeat(LEVEL[tx],sps));x+=rng.normal(0,.08,len(x))
    ix=np.arange(2,n+2); labels=tx[ix];prev=tx[ix-1];nxt=tx[ix+1]
    def samples(phase, indices=ix):
        pos=(indices+.5+phase)*sps; k=pos.astype(int);f=pos-k;return (1-f)*x[k]+f*x[k+1]
    def worstq(y, l):
        ms=np.array([y[l==j].mean() for j in range(4)]);ss=np.array([y[l==j].std() for j in range(4)])
        return min(np.min((TH-ms[:-1])/ss[:-1]),np.min((ms[1:]-TH)/ss[1:]))
    # Use disjoint prefix for reference selection; evaluation uses held-out symbols.
    train=20000; phases=np.linspace(-.5,.5,81)
    def trainq(ph):
        y=samples(ph,ix[:train]);l=labels[:train];ms=np.array([y[l==j].mean() for j in range(4)]);ss=np.array([y[l==j].std() for j in range(4)])
        return min(np.min((TH-ms[:-1])/ss[:-1]),np.min((ms[1:]-TH)/ss[1:]))
    best=float(phases[np.argmax([trainq(p) for p in phases])]);rows=[]; subrows=[]
    for rel in np.arange(-.25,.151,.01):
        y=samples(best+rel,ix[train:]);l=labels[train:];pr=prev[train:];ne=nxt[train:]
        se,be,_=counts(l,y);bits=2*len(l); q=worstq(y,l)
        # worst-Q proxy and exact Hamming-weighted conditional Gaussian predictions
        agg=.75*ndtr(-q); c2=gaussian_bit_error(y,l,4*pr+l);c3=gaussian_bit_error(y,l,16*pr+4*l+ne)
        rows.append((round(rel,3),best+rel,len(l),se,be,be/bits,-np.expm1(np.log(.05)/bits) if be==0 else '',q,agg,c2,c3))
        if abs(rel)<1e-8 or abs(rel+.1)<1e-8:
            for i in range(4):
                for j in range(4):
                    z=y[(pr==i)&(l==j)];subrows.append((round(rel,3),LEVEL[i],LEVEL[j],len(z),z.mean(),z.std()))
    write_csv('supplemental_bathtub.csv',['relative_phase_ui','absolute_offset_from_nominal_center_ui','validation_symbols','symbol_errors','bit_errors','observed_ber','iid_zero_error_95_upper_if_zero','worst_q_validation','aggregate_worst_q_ber_proxy','prev_current_conditional_ber','prev_current_next_conditional_ber'],rows)
    write_csv('supplemental_subclusters.csv',['relative_phase_ui','previous_level','current_level','samples','mean','std'],subrows)
    p=np.array([r[0] for r in rows]);obs=np.array([r[5] for r in rows]);ub=np.array([float(r[6]) if r[6]!='' else np.nan for r in rows]);plt.figure(figsize=(9,5))
    plt.semilogy(p,np.maximum([r[8] for r in rows],1e-18),label='Aggregate worst-Q proxy');plt.semilogy(p,np.maximum([r[9] for r in rows],1e-18),label='Previous/current Gaussian');plt.semilogy(p,np.maximum([r[10] for r in rows],1e-18),label='Previous/current/next Gaussian');plt.scatter(p[obs>0],obs[obs>0],s=20,label='Observed BER');plt.scatter(p[obs==0],ub[obs==0],marker='v',label='Zero-error IID upper display');plt.axhline(1e-3,ls=':',color='gray');plt.ylim(1e-13,1);plt.xlabel('Sampling offset relative to training best phase (UI)');plt.ylabel('BER or model prediction');plt.title('Independent low-pass bathtub: model assumptions matter');plt.legend(fontsize=8);save('supplemental_conditional_bathtub')
    return best

def fec():
    n,t=544,15; rng=np.random.default_rng(903); N=300000; rows=[]
    for p in [.001,.003,.005,.006,.007,.008,.009,.01,.011,.012,.013,.014,.015,.017,.02,.023,.026,.03]:
        k=rng.binomial(n,p,N); bad=k>t
        rows.append((p,N,k.sum()/(N*n),k[bad].sum()/(N*n),bad.mean(),int(bad.sum()),binom.sf(t,n,p),p*binom.sf(t-1,n-1,p)))
    write_csv('supplemental_fec_iid.csv',['target_pre_ber','codewords','observed_pre_ber','observed_post_ber','observed_cw_fail_rate','failed_codewords','analytic_cw_fail_probability','analytic_post_ber'],rows)
    plt.figure(figsize=(8,5));p=np.array([r[0] for r in rows]);post=np.array([r[3] for r in rows]);plt.loglog(p,[r[7] for r in rows],label='Exact binomial expectation');plt.loglog(p[post>0],post[post>0],'o',label='Monte Carlo nonzero post-BER');plt.loglog(p,p,'--',label='No correction');plt.axhline(1e-5,ls=':',color='gray',label='Teaching post-BER target');plt.xlabel('Input bit-error probability');plt.ylabel('Residual bit-error probability');plt.title('IID bounded-correction proxy');plt.legend();save('supplemental_fec_cliff')
    # Exact matched total error count; burst groups intentionally contained inside codewords.
    N=30000;L=20;groups=n//L;rows=[]
    plt.figure(figsize=(8,5))
    for p in [.001,.003,.01]:
        total=int(round(p*N*n/L))*L
        iid_positions=rng.choice(N*n,total,replace=False); iid=np.bincount(iid_positions//n,minlength=N)
        burst_groups=rng.choice(N*groups,total//L,replace=False);burst=L*np.bincount(burst_groups//groups,minlength=N)
        for mode,k in [('uniform_fixed_count',iid),('contained_20bit_bursts',burst)]:
            bad=k>t;rows.append((p,mode,N,int(k.sum()),k.sum()/(N*n),int(k[bad].sum()),k[bad].sum()/(N*n),int(bad.sum()),bad.mean(),int(k.max())))
            if p==.001:
                h=np.bincount(k)/N;plt.semilogy(np.flatnonzero(h),h[h>0],'o-',label=mode)
    write_csv('supplemental_matched_bursts.csv',['target_pre_ber','model','codewords','input_bit_errors','observed_pre_ber','residual_bit_errors','observed_post_ber','failed_codewords','cw_fail_rate','max_errors_per_word'],rows)
    plt.axvline(t,ls=':',color='gray',label='Correction capability');plt.xlabel('Errors per codeword');plt.ylabel('Empirical probability');plt.title('Exact matched error count: dispersed versus contained bursts');plt.legend();save('supplemental_burst_distribution')

def jtol():
    # Linear locked-loop toy model: v[n+1]=v[n]+Ki*e[n];
    # phase[n+1]=phase[n]+Kp*e[n]+v[n+1]. No TED/quantization/latency.
    # Use historical bathtub display values as an approximate log-domain lookup;
    # outside its phase support is unqualified, NOT clipped to an arbitrary BER.
    with (OUT/'historical_bathtub.csv').open() as f: data=list(csv.DictReader(f))
    phase=np.array([float(r['phase_ui']) for r in data]);logber=np.log10([float(r['ber_display']) for r in data]);theta=np.linspace(0,2*np.pi,4096,endpoint=False);rows=[];summary=[]
    for freq in [4,20,73.5,200,500,1000]:
        z=np.exp(2j*np.pi*freq*1e6/56e9); r=(z-1)**2/((z-1)**2+.02*(z-1)+2.5e-5*z);gain=abs(r);last=0;first=None
        for amp in np.arange(.05,4.001,.05):
            e=amp/2*gain*np.sin(theta);supported=e.min()>=phase[0] and e.max()<=phase[-1]; avg=float(np.mean(10**np.interp(e,phase,logber))) if supported else float('nan'); status='PASS' if supported and avg<=1e-3 else ('FAIL' if supported else 'OUTSIDE_LOOKUP')
            if first is None:
                if status=='PASS':last=amp
                else:first=amp
            rows.append((freq,gain,round(amp,3),max(abs(e)),avg,status,max(abs(e))<.5))
        summary.append((freq,gain,last,'' if first is None else first,1/gain))
    write_csv('supplemental_linear_jtol_sweep.csv',['frequency_mhz','residual_amplitude_ratio','input_sj_ui_pp','peak_residual_ui','mean_lookup_ber_proxy','lookup_status','half_ui_proxy_pass'],rows)
    write_csv('supplemental_linear_jtol_summary.csv',['frequency_mhz','residual_ratio','last_contiguous_pass_ui_pp','first_nonpass_ui_pp','analytic_half_ui_boundary_ui_pp'],summary)
    plt.figure(figsize=(8,5));plt.semilogx([r[0] for r in summary],[r[2] for r in summary],'o-',label='Linear-loop lookup last PASS');plt.semilogx([r[0] for r in summary],np.minimum([r[4] for r in summary],4),'s--',label='0.5 UI proxy (display capped at 4)');plt.xlabel('SJ frequency (MHz)');plt.ylabel('Input SJ (UIpp)');plt.title('Supplemental locked-loop model, not measured JTOL');plt.legend();save('supplemental_linear_jtol')

if __name__=='__main__':
    if not (OUT/'historical_bathtub.csv').exists(): raise SystemExit('Run reproduce.py first.')
    confidence();awgn();best=bathtub();fec();jtol()
    env={'seed_awgn':901,'seed_bathtub':902,'seed_fec':903,'training_best_phase_ui':best,'scipy':scipy.__version__,'note':'Supplemental models; no historical seed or original early-stage scripts available.'}
    (OUT/'supplemental_environment.json').write_text(json.dumps(env,indent=2)+'\n')
    print(json.dumps(env,indent=2))
