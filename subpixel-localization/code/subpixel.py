"""Educational 1-D localization from a column-summed image. All lengths in px."""
import numpy as np
from scipy.special import ndtr
from scipy.optimize import least_squares
X = np.arange(-6,7,dtype=float)
METHODS = ('Peak','Centroid','Parabola','Gaussian')

def mass(x, mu, sigma):
    return ndtr((x+.5-mu)/sigma)-ndtr((x-.5-mu)/sigma)

def expectation(mu, sigma=.9, photons=3000, bg=10, gradient=0, neighbor=0):
    # photons = expected total signal before finite ROI; bg = counts/column
    return photons*(mass(X,mu,sigma)+neighbor*mass(X,mu+1.8,sigma))+bg+gradient*X

def estimate(y):
    y=np.asarray(y,dtype=float)
    k=int(np.argmax(y)); peak=X[k]; b=max(0.,float(np.median(y[[0,1,-2,-1]])))
    w=np.maximum(y-b,0); centroid=float(w@X/w.sum()) if w.sum()>0 else np.nan
    para=np.nan
    if 0<k<len(y)-1:
        l,c,r=y[k-1:k+2]; d=l-2*c+r
        if d<0:
            delta=.5*(l-r)/d
            if abs(delta)<=.5+1e-10: para=peak+delta
    def residual(p):
        mu,s,a,bg=p
        return a*mass(X,mu,s)+bg-y
    fit=np.nan
    if np.ptp(y)>0:
        p0=[np.clip(peak,-5.5,5.5),.9,max(w.sum(),1),b]
        sol=least_squares(residual,p0,bounds=([-6,.08,0,0],[6,3,np.inf,np.inf]),max_nfev=120,x_scale='jac',ftol=1e-9)
        if sol.success: fit=float(sol.x[0])
    return np.array([peak,centroid,para,fit])
