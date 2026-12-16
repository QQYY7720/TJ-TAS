"""Named output API. Internal units MPa, m, day; compression positive."""
import numpy as np
VERSION='1.0.0'
def material_units(GM_GPa,GK_GPa,K_GPa,etaM_Pas,etaK_Pas):
    return dict(GM=GM_GPa*1000,GK=GK_GPa*1000,K=K_GPa*1000,etaM=etaM_Pas/86400e6,etaK=etaK_Pas/86400e6)
def evaluate(model,x,y,time):
    if not np.all(np.isfinite([x,y,time])):raise ValueError('Coordinates and time must be finite')
    r=np.hypot(x,y);theta=np.arctan2(y,x);u,ds,s,b=model.query(r,theta,time);c=np.cos(theta);v=np.sin(theta)
    ux=c*u[0]-v*u[1];uy=v*u[0]+c*u[1]
    sx=s[0]*c*c+s[1]*v*v-2*s[2]*c*v;sy=s[0]*v*v+s[1]*c*c+2*s[2]*c*v;xy=(s[0]-s[1])*c*v+s[2]*(c*c-v*v)
    nu=-1+9*model.K*model.kernels(time)[1]/2;sz=nu*(s[0]+s[1]);principal=np.linalg.eigvalsh([[sx,xy,0],[xy,sy,0],[0,0,sz]])
    return dict(version=VERSION,x_m=float(x),y_m=float(y),r_m=float(r),theta_rad=float(theta),time_day=float(time),DeltaUr_m=float(u[0]),DeltaUt_m=float(u[1]),DeltaUx_m=float(ux),DeltaUy_m=float(uy),DeltaUmag_m=float(np.hypot(*u)),SigmaR_MPa=float(s[0]),SigmaTheta_MPa=float(s[1]),TauRT_MPa=float(s[2]),DeltaTauRT_MPa=float(ds[2]),DeltaTauXY_MPa=float((ds[0]-ds[1])*c*v+ds[2]*(c*c-v*v)),SigmaZ_MPa=float(sz),SigmaX_MPa=float(sx),SigmaY_MPa=float(sy),TauXY_MPa=float(xy),principal_MPa=principal.tolist(),Rp_m=float(b),region='PlasticCandidate' if r<=b else 'ViscoelasticCandidate',displacement_reference='excavation perturbation including instantaneous response',admissibility='not yet established by full diagnostics')
