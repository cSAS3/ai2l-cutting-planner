"""Reproduce CSVs and original figures/GIF. Run from any directory."""
import csv, json, platform
from pathlib import Path
import numpy as np
import scipy
from scipy.stats import binom
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle, FancyArrowPatch
from PIL import Image, ImageDraw, ImageFont
import PIL
from model import theory_sd, draw_counts, draw_units, phase_probabilities
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'; FIG=ROOT/'figures'; VER=ROOT/'verification'
for p in (DATA,FIG,VER): p.mkdir(exist_ok=True)
SEED=20261204; B=50000
BLUE='#2469a1'; ORANGE='#bd5425'; GREEN='#177e73'; INK='#22334b'; MUTED='#607187'; GRID='#e3e9ef'; LIGHT='#eaf0f5'
matplotlib.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK,'text.color':INK,'axes.edgecolor':'#b8c4d0','axes.titleweight':'bold','axes.titlepad':9,'figure.facecolor':'white','savefig.facecolor':'white','axes.unicode_minus':False})
if 'Noto Sans CJK JP' not in {f.name for f in matplotlib.font_manager.fontManager.ttflist}:
    # Users on Windows can supply an installed Japanese family. Calculations unaffected.
    for family in ['Yu Gothic','Meiryo','Hiragino Sans','IPAexGothic']:
        if family in {f.name for f in matplotlib.font_manager.fontManager.ttflist}:
            matplotlib.rcParams['font.family']=family; break

def csv_write(name, records):
    with (DATA/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0])); w.writeheader(); w.writerows(records)

def save(fig,name):
    fig.savefig(FIG/name,dpi=170,bbox_inches='tight',pad_inches=.18); plt.close(fig)

def grid(ax):
    ax.grid(alpha=.65,color=GRID); ax.set_axisbelow(True)

# Exact finite mixture vs 50k Monte Carlo snapshots for each parameter condition.
rows=[]; checks=[]
for j,rho in enumerate([0.,.01,.1,1.]):
    for i,n in enumerate([1,10,100,1000,10000]):
        rng=np.random.default_rng(np.random.SeedSequence([SEED,1,j,i]))
        k,p=draw_counts(rng,n,rho,B); x=k/n
        grid_k=np.arange(n+1); z=grid_k/n
        lo,hi=.5*(1-np.sqrt(rho)),.5*(1+np.sqrt(rho))
        pmf=(binom.pmf(grid_k,n,lo)+binom.pmf(grid_k,n,hi))/2
        v=float(theory_sd(n,rho)**2); m4=np.dot(pmf,(z-.5)**4)
        exact_mean=np.dot(pmf,z); exact_v=np.dot(pmf,(z-.5)**2)
        checks.extend([abs(pmf.sum()-1)<1e-9,abs(exact_mean-.5)<1e-9,abs(exact_v-v)<1e-9])
        se_v=np.sqrt(max(0.,m4-v*v)/B); est_v=np.mean((x-.5)**2)
        checks.extend([abs(x.mean()-.5)<=6*np.sqrt(v/B)+1e-12,abs(est_v-v)<=6*se_v+1e-12])
        rows.append(dict(N=n,rho=rho,trials=B,mean=x.mean(),sd_theory=theory_sd(n,rho),sd_mc=x.std(ddof=1),variance_known_mean_mc=est_v,variance_exact=exact_v,variance_mc_se=se_v,neff=n/(1+(n-1)*rho)))
        if n==100 and rho in [0.,.01,.1]:
            np.savez_compressed(DATA/f'counts_N100_rho{rho:g}.npz',counts=k,conditional_p=p)
csv_write('scaling.csv',rows)

# Direct individual simulation: separate code path from binomial draws.
unit_rows=[]
for j,rho in enumerate([0.,.01,.1,1.]):
    mat,p=draw_units(np.random.default_rng(np.random.SeedSequence([SEED,2,j])),100,rho,40000)
    x=mat.mean(axis=1); r=float(np.corrcoef(mat[:,0],mat[:,1])[0,1]); m=float(mat[:,0].mean()); pair=float((mat[:,0]*mat[:,1]).mean())
    checks.extend([abs(m-.5)<.012,abs(r-rho)<.035,abs(pair-(1+rho)/4)<.012,abs(x.std(ddof=1)-theory_sd(100,rho))<.007])
    unit_rows.append(dict(N=100,rho=rho,trials=len(mat),unit1_on=m,pair11=pair,pair_corr=r,group_sd=x.std(ddof=1)))
csv_write('unit_checks.csv',unit_rows)

# Same per-unit stochastic law, different spatial phase offsets; fixed phase for illustrative trace.
n=100; t=np.arange(240)/60
aligned=phase_probabilities(t,n,True); staggered=phase_probabilities(t,n,False)
checks.extend([np.max(np.abs(aligned.mean(axis=1)-(.5+.25*np.cos(2*np.pi*t))))<1e-12,np.max(np.abs(staggered.mean(axis=1)-.5))<1e-12])
pa=(np.random.default_rng(np.random.SeedSequence([SEED,3,0])).random(aligned.shape)<aligned).astype(np.uint8)
ps=(np.random.default_rng(np.random.SeedSequence([SEED,3,1])).random(staggered.shape)<staggered).astype(np.uint8)
phase_rows=[]
for label,prob,obs in [('aligned',aligned,pa),('staggered',staggered,ps)]:
    # 300 independent repetitions with random initial global phase: evaluate residual and unit law.
    rng=np.random.default_rng(np.random.SeedSequence([SEED,4,int(label=='staggered')]))
    residual_sum=0.; total=0; amp=[]; unit_mean=[]
    # Fit constant, cos, sin to group fraction in each repetition.
    X=np.column_stack([np.ones(len(t)),np.cos(2*np.pi*t),np.sin(2*np.pi*t)])
    for rep in range(300):
        offset=rng.uniform(0,2*np.pi)
        q=phase_probabilities(t,n,label=='aligned',offset)
        b=(rng.random(q.shape)<q)
        y=b.mean(axis=1); residual_sum+=np.sum((y-q.mean(axis=1))**2); total+=len(y)
        coeff=np.linalg.lstsq(X,y,rcond=None)[0]; amp.append(np.hypot(coeff[1],coeff[2])); unit_mean.append(b[:,0].mean())
    rms=np.sqrt(residual_sum/total); expected_rms=np.sqrt((.25-.25**2/2)/n)
    checks.extend([abs(rms-expected_rms)<.001,abs(np.mean(unit_mean)-.5)<.01,abs(np.mean(amp)-(.25 if label=='aligned' else 0))<.012])
    phase_rows.append(dict(model=label,N=n,repeats=300,snapshots_per_repeat=len(t),amplitude_expected=.25 if label=='aligned' else 0.,amplitude_fit_mean=np.mean(amp),noise_rms_expected=expected_rms,noise_rms_mc=rms,unit1_on_mean=np.mean(unit_mean)))
csv_write('phase_summary.csv',phase_rows)
np.savez_compressed(DATA/'phase_trace.npz',time=t,aligned=pa,staggered=ps,p_aligned=aligned,p_staggered=staggered)

# A separate short trace of Bernoulli systems for figures and animation.
A,pA=draw_units(np.random.default_rng(np.random.SeedSequence([SEED,5,0])),100,0.,120)
Bmat,pB=draw_units(np.random.default_rng(np.random.SeedSequence([SEED,5,1])),100,.1,120)
np.savez_compressed(DATA/'snapshots_N100.npz',independent=A,correlated=Bmat,p_independent=pA,p_correlated=pB)

# FIG 01: direct comparison, same marginal probability, different collective variability.
fig,axs=plt.subplots(2,2,figsize=(10.8,6.5),gridspec_kw={'height_ratios':[1,1.08]},layout='constrained')
cmap=ListedColormap([LIGHT,GREEN])
for j,(arr,p,rho,label,col) in enumerate([(A,pA,0.,'A：独立',BLUE),(Bmat,pB,.1,'B：共通の影響あり',ORANGE)]):
    ax=axs[0,j]; ax.imshow(arr[:60,:16].T,aspect='auto',interpolation='nearest',cmap=cmap,vmin=0,vmax=1); ax.set_title(label+f'（相関 {rho:g}）'); ax.set_ylabel('部品の番号'); ax.set_xlabel('観測回'); ax.set_yticks([0,7,15],['1','8','16']); ax.set_xticks([0,29,59],['1','30','60'])
    ax=axs[1,j]; ax.plot(np.arange(1,121),100*arr.mean(axis=1),color=col,lw=1.4,label='100個中のON割合'); ax.axhline(50,color=MUTED,ls='--',lw=1); ax.set_ylim(0,100); ax.set_xlim(1,120); ax.set_xlabel('観測回'); ax.set_ylabel('ONの割合 [%]'); grid(ax); ax.legend(loc='upper right',fontsize=9)
fig.suptitle('どちらも1個ずつ見ればON確率50%。100個集めると？',fontsize=17,fontweight='bold'); save(fig,'01_same_parts.png')

# FIG 02: exact distribution and scaling, points are simulations.
fig,axs=plt.subplots(1,2,figsize=(11,4.7),layout='constrained')
ks=np.arange(101)
for rho,col in [(0.,BLUE),(.01,GREEN),(.1,ORANGE)]:
    p0,p1=.5*(1-np.sqrt(rho)),.5*(1+np.sqrt(rho)); m=(binom.pmf(ks,100,p0)+binom.pmf(ks,100,p1))/2
    axs[0].plot(ks,m*100,label=f'相関 {rho:g}',color=col,lw=2)
    nn=np.logspace(0,4,300); axs[1].plot(nn,theory_sd(nn,rho)*100,color=col,label=f'相関 {rho:g}',lw=2)
    rr=[r for r in rows if r['rho']==rho]; axs[1].scatter([r['N'] for r in rr],[100*r['sd_mc'] for r in rr],color=col,s=25,edgecolor='white',zorder=3)
axs[0].set(xlabel='100個中のON割合 [%]',ylabel='各割合の確率 [%]',title='同じ平均50%でも、分布が違う'); axs[1].set(xscale='log',yscale='log',xlabel='部品数 N',ylabel='ON割合の標準偏差 [ポイント]',title='数を増やしても消えないゆらぎ'); axs[1].set_xticks([1,10,100,1000,10000],['1','10','100','1,000','10,000']);
for ax in axs: grid(ax); ax.legend(fontsize=9)
fig.suptitle('実線：理論値　●：50,000回の乱数実験（右図）',fontsize=14,fontweight='bold'); save(fig,'02_distribution_scaling.png')

# FIG 03: controlled periodic probabilities and realized group values.
fig,axs=plt.subplots(2,2,figsize=(11,6.8),layout='constrained',gridspec_kw={'height_ratios':[1,1.1]})
for j,(prob,obs,label,col) in enumerate([(aligned,pa,'A：位相をそろえる',ORANGE),(staggered,ps,'B：位相を均等にずらす',BLUE)]):
    ax=axs[0,j]; im=ax.imshow(prob[:120].T,aspect='auto',origin='lower',extent=[0,2,1,100],cmap='viridis',vmin=.25,vmax=.75); ax.set(title=label,ylabel='部品番号',xlabel='時刻 [周期単位]'); ax.set_xticks([0,1,2]);
    ax=axs[1,j]; ax.plot(t,100*obs.mean(axis=1),color=col,lw=1,alpha=.6,label='実際の乱数標本'); ax.plot(t,100*prob.mean(axis=1),color=INK,lw=2.2,label='条件付き期待値'); ax.set(xlabel='時刻 [周期単位]',ylabel='ON割合 [%]',ylim=(0,100),xlim=(0,4)); grid(ax); ax.legend(loc='upper right',fontsize=9)
fig.colorbar(im,ax=axs[0,:],shrink=.85,label='各部品のON確率'); fig.suptitle('各部品の振幅は同じ。集団の周期運動は位相で変わる',fontsize=16,fontweight='bold'); save(fig,'03_phase.png')

# FIG 04: schematic of sarcomere chain and scale, no anatomy claims beyond diagram.
fig,ax=plt.subplots(figsize=(10.5,3.5)); ax.set_xlim(0,10); ax.set_ylim(0,3.6); ax.axis('off')
ax.text(.3,3.27,'分子モーター',fontsize=13,fontweight='bold'); ax.text(3.25,3.27,'サルコメア（筋節）',fontsize=13,fontweight='bold'); ax.text(7.3,3.27,'複数の筋節の連携',fontsize=13,fontweight='bold')
for i in range(5):
    x=.45+i*.35; ax.plot([x,x+.22],[2.1,2.38],color=ORANGE,lw=3); ax.scatter([x+.22],[2.38],s=40,color=ORANGE)
ax.plot([.35,2.25],[2.02,2.02],color=BLUE,lw=5); ax.text(1.3,1.45,'確率的な化学・力学過程',ha='center',fontsize=9.5)
for x in [3.45,5.85]: ax.plot([x,x],[1.8,2.8],color=INK,lw=4)
ax.plot([3.5,4.55],[2.33,2.33],color=BLUE,lw=5); ax.plot([4.75,5.8],[2.33,2.33],color=BLUE,lw=5); ax.plot([4.35,4.95],[2.15,2.15],color=ORANGE,lw=5)
ax.annotate('',(5.85,1.7),(3.45,1.7),arrowprops=dict(arrowstyle='<->',color=INK)); ax.text(4.65,1.35,'長さ・力の変化',ha='center',fontsize=10)
for i in range(6):
    x=7.25+i*.46; ax.plot([x,x],[1.9,2.7],lw=2.5,color=INK)
    if i<5: ax.add_patch(Rectangle((x+.05,2.07),.36,.45,facecolor=[BLUE,ORANGE,BLUE,BLUE,ORANGE][i],alpha=.48,edgecolor='none'))
ax.text(8.4,1.45,'隣接関係・長さの再配分',ha='center',fontsize=10)
for x in [2.55,6.3]: ax.add_patch(FancyArrowPatch((x,2.2),(x+.55,2.2),arrowstyle='-|>',mutation_scale=17,color=MUTED))
ax.text(5,.55,'教育モデルの平均化だけでは、力学結合・エネルギー消費・自励振動は説明できない',ha='center',fontsize=12,fontweight='bold',color=GREEN)
save(fig,'04_research_bridge.png')

# GIF: actual individual data and cumulative trace. Draw with Pillow for fast, legible rendering.
font_path='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
import os
if not os.path.exists(font_path):
    from matplotlib.font_manager import findfont,FontProperties
    font_path=findfont(FontProperties(family=matplotlib.rcParams['font.family']))
font=lambda size:ImageFont.truetype(font_path,size,index=0)
F20,F25,F32,F16=font(20),font(25),font(32),font(16)
frames=[]; W,H=820,570
for idx in range(60):
    im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
    d.text((410,18),'1個は同じ50%。集団のゆらぎは？',font=F32,fill=INK,anchor='mt')
    d.text((410,61),f'観測 {idx+1:02d} / 60　｜　緑＝ON、薄灰＝OFF　（合成データ）',font=F20,fill=MUTED,anchor='mt')
    for j,(arr,rho,col,label) in enumerate([(A,0.,BLUE,'A：独立'),(Bmat,.1,ORANGE,'B：共通の影響あり')]):
        x0=27+405*j; d.rounded_rectangle((x0,102,x0+385,544),radius=12,outline='#dce5ec',width=2)
        d.text((x0+18,118),label,font=F25,fill=INK)
        d.text((x0+18,153),f'相関 {rho:g}　｜　ON {int(arr[idx].sum())} / 100',font=F20,fill=col)
        for k,v in enumerate(arr[idx]):
            x=x0+82+(k%10)*22; y=193+(k//10)*19; d.rounded_rectangle((x,y,x+17,y+15),radius=3,fill=GREEN if v else LIGHT)
        left=x0+44; right=x0+361; top=405; bottom=503
        for val in [0,50,100]:
            y=bottom-val/100*(bottom-top); d.line((left,y,right,y),fill=GRID,width=1); d.text((left-5,y),str(val),font=F16,fill=MUTED,anchor='rm')
        pts=[(left+k/59*(right-left),bottom-arr[k].mean()*(bottom-top)) for k in range(idx+1)]
        if len(pts)>1: d.line(pts,fill=col,width=3)
        x,y=pts[-1]; d.ellipse((x-3,y-3,x+3,y+3),fill=col)
        d.text((left,519),'ON割合 [%]・観測回 1〜60',font=F16,fill=MUTED)
    frames.append(im)
frames[0].save(FIG/'05_collective.gif',save_all=True,append_images=frames[1:],duration=140,loop=0,optimize=True)
frames[24].save(FIG/'05_collective_still.png')

assert all(checks), [i for i,c in enumerate(checks) if not c]
report=dict(seed=SEED,trials_per_scaling_condition=B,scaling_conditions=len(rows),direct_unit_conditions=len(unit_rows),checks_passed=int(sum(checks)),checks_total=len(checks),numpy=np.__version__,scipy=scipy.__version__,matplotlib=matplotlib.__version__,pillow=PIL.__version__,python=platform.python_version(),gif_frames=len(frames))
(VER/'numeric_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2)); print('N=100',[(r['rho'],round(r['sd_mc']*100,3)) for r in rows if r['N']==100]); print(phase_rows)
