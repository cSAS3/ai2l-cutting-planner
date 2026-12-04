from pathlib import Path
import csv,json,sys
import numpy as np
import scipy
from scipy.integrate import quad
from PIL import Image
from subpixel import X,METHODS,mass,expectation,estimate
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'; DATA.mkdir(exist_ok=True)
CASES=[('baseline',.9,3000,10,0,0),('few_photons',.9,100,10,0,0),('high_background',.9,3000,150,0,0),('bright',.9,30000,10,0,0),('narrow',.15,3000,10,0,0),('gradient',.9,3000,50,7,0),('neighbor',.9,3000,10,0,.2)]

def write(name,header,rows):
    with (DATA/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(header); w.writerows(rows)

def summarize(label,truth,est):
    out=[]
    for i,m in enumerate(METHODS):
        e=est[:,i]-truth; good=np.isfinite(e); v=e[good]
        out.append([label,m,len(e),int(good.sum()),float(v.mean()),float(v.std(ddof=0)),float(np.sqrt(np.mean(v*v))),float(np.mean(np.abs(v)>.1)),float(np.mean(np.abs(v)>.5))])
    return out

def main():
    rng=np.random.default_rng(20261203); raw=[]; sums=[]; sweep=[]; pair=[]; profiles=[]; pair_profiles=[]
    # Same uniformly distributed subpixel phases across conditions, same observations for all methods.
    truth=rng.uniform(-.5,.5,200)
    for label,s,n,b,g,q in CASES:
        obs=np.array([rng.poisson(expectation(mu,s,n,b,g,q)) for mu in truth]); profiles.append(obs); vals=np.array([estimate(y) for y in obs]); sums+=summarize(label,truth,vals)
        raw += [[label,j,mu,*v] for j,(mu,v) in enumerate(zip(truth,vals))]
    for s in (.9,.15):
        for mu in np.linspace(-.49,.49,99): sweep.append([s,mu,*estimate(expectation(mu,s,3000,10))])
    for j in range(200):
        ya=rng.poisson(expectation(.05)); yb=rng.poisson(expectation(.15)); pair_profiles.append([ya,yb]); a=estimate(ya); b=estimate(yb); pair.append([j,*a,*b,*(b-a)])
    np.savez_compressed(DATA/'benchmark_counts.npz',case_names=np.array([c[0] for c in CASES]),truth_px=truth,counts=np.array(profiles),pair_counts=np.array(pair_profiles),pair_truth_px=np.array([.05,.15]),x_px=X)
    pp=np.array(pair)[:,9:13]; displacement=summarize('0.1px shift',np.full(len(pp),.1),pp)
    write('trials.csv',['case','trial','truth_px',*METHODS],raw)
    write('summary.csv',['case','method','n','valid','bias_px','sd_px','rmse_px','abs_error_gt_0.1_fraction_valid','abs_error_gt_0.5_fraction_valid'],sums+displacement)
    write('noise_free.csv',['sigma_px','truth_px',*METHODS],sweep)
    write('paired_shift.csv',['trial',*[m+'_before' for m in METHODS],*[m+'_after' for m in METHODS],*[m+'_shift' for m in METHODS]],pair)
    # True two-dimensional 9x13 line image; each column's expected signal divided among 9 rows.
    t=np.arange(60)/20; mu=.4*np.sin(2*np.pi*t); frames=[]; vv=[]
    for u in mu:
        y=rng.poisson(np.broadcast_to(expectation(u)/9,(9,13))).astype(np.uint16); frames.append(y); vv.append(estimate(y.sum(axis=0)))
    frames=np.array(frames); vv=np.array(vv)
    np.savez_compressed(DATA/'line_video_raw.npz',frames=frames,time_s=t,truth_px=mu,estimates_px=vv,methods=np.array(METHODS),x_px=X)
    Image.fromarray(frames[0]).save(DATA/'frame000_counts.png')
    write('video_tracking.csv',['time_s','truth_px',*METHODS],[[a,b,*c] for a,b,c in zip(t,mu,vv)])
    # Independent numerical quadrature instead of CDF; validates forward image formation.
    for s in (.15,.9,1.8):
        for u in (-.49,.1,.49):
            other=np.array([quad(lambda z:np.exp(-.5*((z-u)/s)**2)/(s*np.sqrt(2*np.pi)),x-.5,x+.5,epsabs=1e-13)[0] for x in X])
            assert np.max(np.abs(other-mass(X,u,s)))<1e-11
    for u in np.linspace(-.49,.49,21):
        assert abs(estimate(expectation(u))[-1]-u)<1e-6
        # mirror symmetry except exact peak ties (not used)
        assert np.allclose(estimate(expectation(-u)), -estimate(expectation(u)),atol=1e-6)
    for u in (-.35,.1,.4):
        # Exact parabola near the peak: independent three-point formula check.
        assert abs(estimate(50-(X-u)**2)[2]-u)<1e-12
    assert np.array_equal(np.asarray(Image.open(DATA/'frame000_counts.png')),frames[0])
    assert np.allclose(np.array([estimate(f.sum(axis=0)) for f in frames]),vv,equal_nan=True)
    assert np.allclose(pp,np.array(pair)[:,5:9]-np.array(pair)[:,1:5],equal_nan=True)
    report={'seed':20261203,'n_per_condition':200,'cases':CASES,'numpy':np.__version__,'scipy':scipy.__version__,'python':sys.version,'checks':'9 quadrature comparisons, 21 center recovery, 21 mirror comparisons, 3 exact parabolas, PNG roundtrip, 60 frame recalculation, paired difference passed','video_rmse':dict(zip(METHODS,np.sqrt(np.nanmean((vv-mu[:,None])**2,axis=0)).tolist()))}
    (ROOT/'verification'/'python_results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    for row in sums+displacement: print(row[0],row[1],row[3],*(f'{x:.4f}' for x in row[4:7]))
if __name__=='__main__':main()
