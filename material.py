"""Burgers + 3D Mohr-Coulomb material kernel, MPa/m/day.
Port of output/burgers_mathematica/BurgersTunnel.wl.
Stress order rr,tt,zz,rt; tension positive; engineering shear input.
"""
from dataclasses import dataclass
from itertools import combinations
import numpy as np

@dataclass
class Material:
    E: float = 5000.
    nu: float = .25
    GK: float = 4000.
    etaM: float = 60000.
    etaK: float = 8000.
    cohesion: float = 2.
    phi: float = 30.
    psi: float = 10.

    def __post_init__(self):
        if not all(np.isfinite(list(vars(self).values()))):
            raise ValueError('Material values must be finite')
        if min(self.E,self.GK,self.etaM,self.etaK,self.cohesion)<=0 or not -1<self.nu<.5 or not 0<=self.psi<=self.phi<90:
            raise ValueError('Invalid moduli, viscosity, cohesion or angles')
        self.K=self.E/(3*(1-2*self.nu))
        self.GM=self.E/(2*(1+self.nu))


def dev(s):
    return s-np.mean(s[:3])*np.array([1.,1.,1.,0.])


def stiffness(k,g):
    c=np.full((4,4),0.)
    c[:3,:3]=k-2*g/3
    c[np.arange(3),np.arange(3)]+=2*g
    c[3,3]=g
    return c


def yield_value(s,m):
    e=np.linalg.eigvalsh([[s[0],s[3],0],[s[3],s[1],0],[0,0,s[2]]])
    return e[-1]-e[0]+np.sin(np.deg2rad(m.phi))*(e[-1]+e[0])-2*m.cohesion*np.cos(np.deg2rad(m.phi))


def principal_return(tr,k,g,m):
    pairs=[(2,0),(2,1),(1,0),(1,2),(0,1),(0,2)]
    eye=np.eye(3)
    n=np.array([(1+np.sin(np.deg2rad(m.phi)))*eye[i]-(1-np.sin(np.deg2rad(m.phi)))*eye[j] for i,j in pairs])
    q=np.array([(1+np.sin(np.deg2rad(m.psi)))*eye[i]-(1-np.sin(np.deg2rad(m.psi)))*eye[j] for i,j in pairs])
    ce=2*g*eye+(k-2*g/3)*np.ones((3,3))
    f=n@tr-2*m.cohesion*np.cos(np.deg2rad(m.phi))
    if max(f)<-1e-9: return tr,eye,0.,0
    for ids in [(0,),(0,1),(0,2),*combinations(range(6),3)]:
        na=n[list(ids)]; qa=q[list(ids)].T
        a=na@ce@qa
        if abs(np.linalg.det(a))<1e-12*max(1,np.linalg.norm(a)**len(ids)): continue
        dl=np.linalg.solve(a,f[list(ids)])
        if min(dl)<-1e-10: continue
        dl=np.maximum(dl,0); s=tr-ce@qa@dl
        if max(n@s-2*m.cohesion*np.cos(np.deg2rad(m.phi)))<=1e-7 and min(np.diff(s))>=-1e-8:
            return s,eye-ce@qa@np.linalg.solve(a,na),sum(dl),len(ids)
    raise ArithmeticError('Mohr-Coulomb return failed')


def update(old,kelvin,de,h,m,tangent=True):
    if not np.isfinite(h) or h<0: raise ValueError('Time increment must be finite and nonnegative')
    beta=1/(1+h*m.GK/m.etaK)
    g=1/(1/m.GM+h/m.etaM+beta*h/m.etaK)
    ce=stiffness(m.K,g)
    hh=np.mean(old[:3])*np.array([1,1,1,0])+g/m.GM*dev(old)+2*g*(1-beta)*kelvin
    tr=hh+ce@np.array([de[0],de[1],0,de[2]])
    if yield_value(tr,m)<-1e-9:
        return tr,ce[np.ix_([0,1,3],[0,1,3])] if tangent else None,0.,np.zeros(4),0
    ev,rot=np.linalg.eigh([[tr[0],tr[3],0],[tr[3],tr[1],0],[0,0,tr[2]]])
    ss,jac,dl,faces=principal_return(ev,m.K,g,m)
    tensor=rot@np.diag(ss)@rot.T
    stress=np.array([tensor[0,0],tensor[1,1],tensor[2,2],tensor[0,1]])
    dep=np.linalg.solve(ce,tr-stress);dep[3]/=2
    tan=None
    if tangent:
        cols=[]
        for b in (np.diag([1.,0,0]),np.diag([0.,1,0]),np.array([[0,.5,0],[.5,0,0],[0,0,0]])):
            dt=2*g*b+(m.K-2*g/3)*np.trace(b)*np.eye(3)
            dr=rot.T@dt@rot; out=np.diag(jac@np.diag(dr))
            for i in range(3):
                for j in range(3):
                    if i!=j:
                        ratio=(ss[i]-ss[j])/(ev[i]-ev[j]) if abs(ev[i]-ev[j])>1e-9 else (jac[i,i]-jac[i,j]-jac[j,i]+jac[j,j])/2
                        out[i,j]=ratio*dr[i,j]
            v=rot@out@rot.T;cols.append([v[0,0],v[1,1],v[0,1]])
        tan=np.array(cols).T
    return stress,tan,dl,dep,faces
