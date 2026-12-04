from pathlib import Path
import csv, subprocess, tempfile
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
from subpixel import X,METHODS,expectation,estimate
R=Path(__file__).resolve().parents[1]; D=R/'data'; F=R/'figures'; F.mkdir(exist_ok=True)
# Noto CJK when installed; default to local Japanese fonts.
for name in ['Noto Sans CJK JP','Yu Gothic','Hiragino Sans','IPAexGothic','Meiryo']:
    if name in {f.name for f in font_manager.fontManager.ttflist}: plt.rcParams['font.family']=name;break
plt.rcParams.update({'axes.unicode_minus':False,'font.size':12,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white','axes.labelcolor':'#23384c','text.color':'#23384c','axes.edgecolor':'#8293a2','xtick.color':'#34495e','ytick.color':'#34495e','savefig.dpi':145})
colors=['#c27a30','#15837a','#8058a5','#2466a5']; names=['最大輝度','重心','3点放物線','ガウスLS']
def save(fig,name):
    fig.savefig(F/name,bbox_inches='tight',pad_inches=.20);plt.close(fig)
def main():
    fig,axs=plt.subplots(2,2,figsize=(9,5.6),gridspec_kw={'height_ratios':[1,3]},layout='constrained')
    for j,mu in enumerate([.05,.15]):
        y=expectation(mu); im=np.broadcast_to(y/9,(9,13)); est=estimate(y)
        a=axs[0,j]; a.imshow(im,extent=[-6.5,6.5,-.5,8.5],cmap='gray',vmin=0,vmax=150,interpolation='nearest',aspect='auto'); a.set_xlim(-3.5,3.5);a.set_xticks([]);a.set_yticks([]);a.set_title(f'位置 {mu:.2f} px（真値）',fontweight='bold');a.axvline(mu,color='#ef8963',ls='--',lw=1.8)
        a=axs[1,j]; a.bar(X,y,width=.93,color='#a9c6dc',edgecolor='white');a.axvline(mu,color='#c14e27',ls='--',label='真の中心');a.scatter([0],[y[6]],c='#23384c',zorder=4,s=38,label='最も明るい画素');a.set_xlim(-3.5,3.5);a.set_ylim(0,1450);a.set_xlabel('位置 [px]');a.set_ylabel('期待光子数 / 列' if j==0 else '');a.set_title(f'最大輝度: {est[0]:.0f} px ／ 重心: {est[1]:.3f} px',fontsize=11);a.legend(loc='upper right',fontsize=9,frameon=False)
    fig.suptitle('0.10 px 動いても、最も明るい画素は同じ',fontsize=17,fontweight='bold');save(fig,'01_same_pixel.png')
    data=np.genfromtxt(D/'noise_free.csv',delimiter=',',names=True)
    fig,axs=plt.subplots(1,2,figsize=(10,4.7),layout='constrained',sharex=True,sharey=True)
    for a,s in zip(axs,[.9,.15]):
        d=data[data['sigma_px']==s];a.plot(d['truth_px'],d['truth_px'],'--',c='#89939d',label='理想（真値）',lw=2)
        for m,n,c in zip(METHODS,names,colors):a.plot(d['truth_px'],d[m],label=n,c=c,lw=2,alpha=.9)
        a.set_title(f'光の広がり σ = {s:.2f} px');a.set_xlabel('真の位置 [px]');a.set_xlim(-.5,.5);a.set_ylim(-.53,.53);a.grid(alpha=.17);a.set_aspect('equal')
    axs[0].set_ylabel('推定位置 [px]');axs[1].legend(loc='upper left',fontsize=9,frameon=False);fig.suptitle('ノイズなしでも、光の広がりと推定式が結果を左右する',fontweight='bold',fontsize=15);save(fig,'02_noiseless.png')
    rows=list(csv.DictReader((D/'summary.csv').open())); cases=['baseline','few_photons','high_background','bright','narrow','gradient','neighbor']; labels=['標準','光子数少','背景大','光子数多','狭い光','背景傾斜','隣接光源']
    fig,axs=plt.subplots(2,1,figsize=(10,7),layout='constrained',sharex=True)
    xx=np.arange(len(cases)); width=.19
    for i,(m,n,c) in enumerate(zip(METHODS,names,colors)):
        rr=[next(r for r in rows if r['case']==k and r['method']==m) for k in cases]
        axs[0].bar(xx+(i-1.5)*width,[float(r['rmse_px']) for r in rr],width,color=c,label=n)
        axs[1].bar(xx+(i-1.5)*width,[float(r['bias_px']) for r in rr],width,color=c)
    for a in axs:a.grid(axis='y',alpha=.18);a.set_axisbelow(True);a.axhline(0,c='#89939d',lw=.8)
    axs[0].set_ylabel('RMSE [px]');axs[0].legend(ncol=4,loc='upper right',frameon=False,fontsize=10);axs[0].axhline(.1,c='#555',ls=':',lw=1);axs[0].text(-.45,.105,'0.1 px',fontsize=9);axs[1].set_ylabel('平均符号付き誤差 [px]');axs[1].set_xticks(xx,labels);fig.suptitle('条件が変わると、推定法の得意・不得意も変わる',fontweight='bold',fontsize=16);save(fig,'03_conditions.png')
    # Same two states sampled independently: actual displacement, not position error.
    p=np.genfromtxt(D/'paired_shift.csv',delimiter=',',names=True)
    fig,ax=plt.subplots(figsize=(9,3.7),layout='constrained'); vals=[p[m+'_shift'] for m in METHODS];bp=ax.boxplot(vals,orientation='horizontal',tick_labels=names,patch_artist=True,showfliers=True,medianprops={'color':'white','linewidth':2},flierprops={'markersize':2,'alpha':.35});
    for patch,c in zip(bp['boxes'],colors):patch.set_facecolor(c);patch.set_edgecolor(c)
    ax.axvline(.1,c='#c14e27',ls='--',label='真の移動量 0.10 px');ax.set_xlabel('2枚の画像から求めた移動量 [px]');ax.set_title('0.10 px の移動を200回測る',fontweight='bold',fontsize=16);ax.legend(frameon=False,loc='lower right');ax.grid(axis='x',alpha=.15);save(fig,'04_shift.png')
    d=np.load(D/'line_video_raw.npz');t=d['time_s'];u=d['truth_px'];v=d['estimates_px'];frames=d['frames'];
    fig,ax=plt.subplots(figsize=(9,3.6),layout='constrained');ax.plot(t,u,c='#23384c',lw=2.4,label='真値');
    for i,(n,c) in enumerate(zip(names,colors)):ax.plot(t,v[:,i],c=c,lw=1.35,label=n,alpha=.85)
    ax.set(xlabel='時刻 [s]',ylabel='推定位置 [px]',title='合成動画60フレームを追跡（振幅0.4 px）');ax.legend(ncol=5,fontsize=9,frameon=False);ax.grid(alpha=.18);save(fig,'05_tracking.png')
    # Fixed gray scale; plots are calculated from the raw photon-count frames.
    fig,(a,b)=plt.subplots(2,1,figsize=(7.6,4.4),gridspec_kw={'height_ratios':[1,2]},layout='constrained');im=a.imshow(frames[0],cmap='gray',vmin=0,vmax=180,interpolation='nearest',extent=[-6.5,6.5,-.5,8.5],aspect='auto');a.set_xlim(-3.5,3.5);a.set_yticks([]);a.set_xticks(np.arange(-3,4));a.set_title('合成動画：画素の明るさから微小な運動を推定',fontweight='bold',fontsize=14);mark=a.axvline(u[0],c='#ef8963',ls='--',lw=2)
    b.plot(t,u,c='#23384c',lw=2.4,label='真値');b.plot(t,v[:,0],c=colors[0],lw=1.4,label=names[0]);b.plot(t,v[:,1],c=colors[1],lw=1.4,label=names[1]);b.set(xlabel='時刻 [s]',ylabel='位置 [px]',ylim=(-.65,.65));b.legend(loc='upper right',ncol=3,fontsize=9,frameon=False);b.grid(alpha=.15);cursor=b.axvline(0,c='#c14e27',lw=1.6);dot=b.scatter([0],[v[0,1]],c=colors[1],s=50,zorder=4);label=b.text(.02,.05,'',transform=b.transAxes,fontsize=11,bbox={'facecolor':'white','edgecolor':'none','alpha':.85});images=[]
    with tempfile.TemporaryDirectory() as tmp:
        for k in range(len(t)):
            im.set_data(frames[k]);mark.set_xdata([u[k],u[k]]);cursor.set_xdata([t[k],t[k]]);dot.set_offsets([[t[k],v[k,1]]]);label.set_text(f't={t[k]:.2f} s   真値 {u[k]:+.3f} px   重心 {v[k,1]:+.3f} px');fig.savefig(Path(tmp)/f'{k:03}.png',dpi=105);images.append(Image.open(Path(tmp)/f'{k:03}.png').convert('RGB'))
        images[0].save(F/'06_motion.gif',save_all=True,append_images=images[1:],duration=100,loop=0,optimize=True)
        # 20 fps actual playback of the displayed 8-bit synthetic raw frames, with nearest-neighbor enlargement.
        raw=np.clip(frames/180*255,0,255).astype('uint8'); display=np.repeat(np.repeat(raw,40,axis=1),40,axis=2)
        cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','gray','-video_size',f'{display.shape[2]}x{display.shape[1]}','-framerate','20','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'synthetic_line_preview.mp4')]
        subprocess.run(cmd,input=display.tobytes(),check=True)
    plt.close(fig)
if __name__=='__main__':main()
