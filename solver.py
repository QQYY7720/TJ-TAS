"""Fourier angular / linear radial Galerkin tunnel solver."""
import numpy as np
from material import Material,update,dev,yield_value,stiffness

def basis(t,l):
    k=np.arange(l+1);j=np.arange(1,l+1)
    return np.array([np.r_[np.cos(2*k*t),np.zeros(l)],np.r_[np.zeros(l+1),np.sin(2*j*t)],np.r_[-2*k*np.sin(2*k*t),np.zeros(l)],np.r_[np.zeros(l+1),2*j*np.cos(2*j*t)]])

def run(m=None,a=2.,outer=20.,px=10.,py=15.,nr=12,modes=4,nt=18,end=1.,dt=.5,unload=20,progress=lambda x:None):
    m=m or Material()
    if not 0<a<outer or end<0 or dt<=0 or nr<1 or modes<1 or nt<2*modes+2 or unload<1: raise ValueError('Invalid geometry, time or discretization')
    w=2*modes+1;nd=(nr+1)*w;rad=np.geomspace(a,outer,nr+1);theta=(np.arange(nt)+.5)*np.pi/(2*nt)
    def initial(t):
        pm=(px+py)/2;pd=(py-px)/2
        return np.array([-pm+pd*np.cos(2*t),-pm-pd*np.cos(2*t),-m.nu*(px+py),-pd*np.sin(2*t)])
    if yield_value(initial(0),m)>1e-8: raise ValueError('Initial stress violates 3D Mohr-Coulomb')
    points=[];weights=[];bb=[];ids=[];shapes=[]
    for e in range(nr):
        dr=rad[e+1]-rad[e]
        for z in [-1/np.sqrt(3),1/np.sqrt(3)]:
            sh=np.array([(1-z)/2,(1+z)/2]);r=sh@rad[e:e+2]
            for t in theta:
                ar,at,dar,dat=basis(t,modes);dn=np.array([-1,1])/dr
                bb.append(np.array([np.outer(dn,ar).ravel(),np.outer(sh,(ar+dat)/r).ravel(),(np.outer(dn,at)+np.outer(sh,(dar-at)/r)).ravel()]))
                points.append((r,t));weights.append(r*dr/2*np.pi/(2*nt));ids.append(np.arange(e*w,(e+2)*w));shapes.append(sh)
    points=np.array(points);weights=np.array(weights);bb=np.array(bb);ids=np.array(ids)
    fo=np.zeros(nd);fi=fo.copy()
    for t in theta:
        ar,at,*_=basis(t,modes);s=initial(t);v=np.pi/(2*nt)*(ar*s[0]+at*s[3]);fo[-w:]+=outer*v;fi[:w]-=a*v
    stress=np.array([initial(t) for r,t in points]);ek=np.array([dev(s)/(2*m.GK) for s in stress]);pl=np.zeros(len(points));u=np.zeros(nd)
    bg=initial(0);bgk=dev(bg)/(2*m.GK);bgstrain=np.zeros(2)
    def assemble(du,h,tan):
        f=np.zeros(nd);K=np.zeros((nd,nd));states=[]
        for b,idx,wt,s,k in zip(bb,ids,weights,stress,ek):
            v=update(s,k,b@du[idx],h,m,tan);states.append(v);f[idx]+=wt*b.T@v[0][[0,1,3]]
            if tan: K[np.ix_(idx,idx)]+=wt*b.T@v[1]@b
        return f,K,states
    def advance(h,force):
        du=np.zeros(nd);scale=max(1,np.linalg.norm(force))
        for iteration in range(45):
            f,K,states=assemble(du,h,True);res=force-f;norm=np.linalg.norm(res)/scale
            if norm<1e-8:return du,states,norm
            step=np.linalg.solve(K,res);alpha=1.
            for _ in range(12):
                trial=du+alpha*step
                try: err=np.linalg.norm(force-assemble(trial,h,False)[0])/scale
                except ArithmeticError:err=np.inf
                if err<norm*(1-.0001*alpha) or err<1e-8:break
                alpha/=2
            if err>=norm:raise ArithmeticError('Newton line search failed')
            du=trial
        raise ArithmeticError('Newton iteration limit')
    frames=[]
    def commit(ans,h):
        nonlocal stress,ek,pl,u
        du,states,res=ans;stress=np.array([v[0] for v in states]);beta=1/(1+h*m.GK/m.etaK)
        ek=beta*ek+beta*h/(2*m.etaK)*np.array([dev(s) for s in stress]);pl+=np.array([v[2] for v in states]);u+=du
        if max(yield_value(s,m) for s in stress)>1e-6:raise ArithmeticError('Yield residual exceeded')
    chi=0.;increment=1/unload
    while chi<1-1e-12:
        for sub in range(7):
            target=min(1,chi+increment)
            try:ans=advance(0,fo+(1-target)*fi);break
            except (ArithmeticError,np.linalg.LinAlgError):
                if sub==6:raise
                increment/=2
        commit(ans,0);chi=target;progress(f'Excavation {chi:.0%}')
    def frame(t,res):
        frames.append(dict(time=t,u=u.copy(),stress=stress.copy(),plastic=pl.copy(),background=bgstrain.copy(),residual=res))
    frame(0,ans[2]);t=0.
    while t<end-1e-12:
        h=min(dt,end-t)
        for sub in range(7):
            try:ans=advance(h,fo);break
            except (ArithmeticError,np.linalg.LinAlgError):
                if sub==6:raise
                h/=2
        commit(ans,h)
        beta=1/(1+h*m.GK/m.etaK);g=1/(1/m.GM+h/m.etaM+beta*h/m.etaK);ce=stiffness(m.K,g)
        hh=np.mean(bg[:3])*np.array([1,1,1,0])+g/m.GM*dev(bg)+2*g*(1-beta)*bgk
        de=np.linalg.solve(ce[:2,:2],bg[:2]-hh[:2]);bg=hh+ce@np.r_[de,0,0];bgk=beta*bgk+beta*h/(2*m.etaK)*dev(bg);bgstrain+=de
        if yield_value(bg,m)>1e-7:raise ArithmeticError('Uniform background yielded')
        t+=h;frame(t,ans[2]);progress(f't = {t:g} day')
    return dict(frames=frames,points=points,radii=rad,width=w,modes=modes,ids=ids,shapes=np.array(shapes),weights=weights)

def displacement(result,fr,r,t):
    rad=result['radii'];e=np.clip(np.searchsorted(rad,r,side='right')-1,0,len(rad)-2);sh=np.array([rad[e+1]-r,r-rad[e]])/(rad[e+1]-rad[e]);w=result['width']
    local=sh@fr['u'][e*w:(e+2)*w].reshape(2,w)
    return basis(t,result['modes'])[:2]@local
