"""Port of specified ExcavationCollocation.wl fixed-branch query model."""
import numpy as np
from scipy.optimize import minimize,brentq
from numpy.polynomial.chebyshev import chebval,chebder

class QueryModel:
    def __init__(self,px=10,py=15,a=2,cohesion=2,phi=30,psi=10,GM=2000,GK=4000,etaM=60000,etaK=8000,K=3333.333333333333,m=11,n=30,J=14,N=12):
        vals=[px,py,a,cohesion,GM,GK,etaM,etaK,K]
        if not np.all(np.isfinite(vals)) or min(vals)<=0 or not 0<=psi<=phi<90:raise ValueError('Invalid material parameters')
        self.px,self.py,self.a,self.coh=px,py,a,cohesion;self.ph=np.deg2rad(phi);self.psi=np.deg2rad(psi)
        self.GM,self.GK,self.em,self.ek,self.K=GM,GK,etaM,etaK,K;self.m,self.n,self.J,self.N=m,n,J,N
        self.npsi=(1+np.sin(self.psi))/(1-np.sin(self.psi));self.gam=(px+py)/4;self.gp=(py-px)/2
        self.sig=np.exp(2j*np.pi*np.arange(2*n+1)/(2*n+1));self.four=self.sig[None,:]**(-np.arange(-n,n+1)[:,None])/(2*n+1)
        self.odd=np.arange(1,m+1,2);self.low=np.arange(2,m-1,2);self.high=np.arange(m-1,n+1,2)
        u=np.zeros(len(self.odd));u[0]=(py-px)/(4*cohesion+2*(px+py)*np.sin(self.ph))
        def cons(x):return self.data(x[:len(u)])[-1][:1+len(self.low)]
        def ine(x):
            R,c,aa,bb,res=self.data(x[:len(u)]);hi=res[1+len(self.low):];ts=x[len(u):]
            return np.r_[ts-hi,ts+hi,ts,.999999-sum(self.odd*np.sqrt(x[:len(u)]**2+1e-24)),R*(1-sum(abs(c)))-a]
        opt=minimize(lambda x:sum(x[len(u):]),np.r_[u,np.full(len(self.high),.01)],method='SLSQP',constraints=[{'type':'eq','fun':cons},{'type':'ineq','fun':ine}],options={'maxiter':1000,'ftol':1e-11})
        if not opt.success or min(ine(opt.x))<-1e-6 or max(abs(cons(opt.x)))>1e-6:raise ArithmeticError('Interface optimization failed: '+opt.message)
        self.R,self.c,self.aa,self.bb,self.geom_res=self.data(opt.x[:len(u)])
        self.assemble()
    def plastic(self,r):
        if self.ph==0:return np.array([2*self.coh*np.log(r/self.a),2*self.coh*(1+np.log(r/self.a)),np.zeros_like(r)])
        s=np.sin(self.ph);h=self.coh/np.tan(self.ph);v=(r/self.a)**(2*s/(1-s));return np.array([h*(v-1),h*((1+s)/(1-s)*v-1),np.zeros_like(r)])
    def data(self,u):
        c=np.zeros(self.m);c[self.odd-1]=u;k=np.arange(1,self.m+1);shape=abs(self.sig+np.sum(c[:,None]*self.sig[None,:]**(-k[:,None]),axis=0));s=np.sin(self.ph)
        R=self.a*np.exp((2*self.gam-self.coh)/(2*self.coh)-np.mean(np.log(shape))) if self.ph==0 else self.a*(((2*self.gam+self.coh/np.tan(self.ph))*(1-s))/(self.coh/np.tan(self.ph)*np.mean(shape**(2*s/(1-s)))))**((1-s)/(2*s))
        z=R*(self.sig+np.sum(c[:,None]*self.sig[None,:]**(-k[:,None]),axis=0));ps=self.plastic(R*shape);av=(ps[0]+ps[1])/2;bv=(ps[1]-ps[0])/2*z/z.conj();aa0=np.real(self.four@av);ee=np.real(self.four@bv)
        aa=np.array([aa0[self.n-j] if j%2==0 else 0 for j in range(1,self.n+1)]);f={}
        for l in range(-self.m,self.n+1):f[l]=(1 if l==1 else c[-l-1] if -self.m<=l<=-1 else 0)+sum(j*c[j-1]*f.get(l-j-1,0) for j in range(1,self.m+1))
        res=np.r_[ee[self.n]+sum(j*f.get(-j-1,0)*aa[j-1] for j in range(1,self.n+1))-self.gp,[ee[self.n-k]+sum(j*f.get(-j-k-1,0)*aa[j-1] for j in range(1,self.n+1)) for k in self.low],[ee[self.n-k] for k in self.high]]
        bb=np.array([ee[self.n+k]+sum(j*aa[j-1]*f.get(k-j-1,0) for j in range(1,self.n+1)) if k%2==0 else 0 for k in range(1,self.n+1)])
        return R,c,aa,bb,res
    def W(self,z):return self.R*(z+sum(c*z**(-k) for k,c in enumerate(self.c,1)))
    def DW(self,z):return self.R*(1-sum(k*c*z**(-k-1) for k,c in enumerate(self.c,1)))
    def geometry(self,t):
        b=0 if t<1e-12 else np.pi/2 if abs(t-np.pi/2)<1e-12 else brentq(lambda b:np.imag(self.W(np.exp(1j*b))*np.exp(-1j*t)),0,np.pi/2,xtol=1e-14)
        zeta=np.exp(1j*b);z=self.W(zeta);dz=1j*zeta*self.DW(zeta);return abs(z),np.real(z.conjugate()*dz)/abs(z)/np.imag(dz/z),zeta
    def far(self,t):return np.array([(self.px+self.py)/2+(self.px-self.py)*np.cos(2*t)/2,(self.px+self.py)/2-(self.px-self.py)*np.cos(2*t)/2,(self.py-self.px)*np.sin(2*t)/2])
    def primitive(self,coef,z):
        return self.R*sum(v*((np.log(z) if k==1 else z**(1-k)/(1-k))+sum(j*c*z**(-k-j)/(k+j) for j,c in enumerate(self.c,1))) for k,v in enumerate(coef,1))
    def exterior_kernel(self,zeta):
        z=self.W(zeta);pp=self.primitive(self.aa,zeta);qq=self.primitive(self.bb,zeta);dp=sum(v*zeta**(-k) for k,v in enumerate(self.aa,1));rot=np.exp(-1j*np.angle(z));v=np.array([-(pp-z*dp.conjugate()-qq.conjugate())/2,-3*pp])*rot;return np.array([v.real,v.imag])
    def basis(self,rho,t,h,hp):
        ch=[];dc=[]
        for j in range(self.J+1):
            c=np.eye(self.J+1)[j];ch.append(chebval(2*rho-1,c));dc.append(2*chebval(2*rho-1,chebder(c)))
        ch=np.array(ch);dc=np.array(dc);l=np.arange(self.N+1);k=np.arange(1,self.N+1);co=np.cos(2*l*t);si=np.sin(2*k*t)
        ur=np.outer(ch,co).ravel();ut=np.outer(ch,si).ravel();urr=np.outer(dc,co).ravel()/h;utr=np.outer(dc,si).ravel()/h
        urt=(np.outer(ch,-2*l*np.sin(2*l*t))-rho*hp/h*np.outer(dc,co)).ravel();utt=(np.outer(ch,2*k*np.cos(2*k*t))-rho*hp/h*np.outer(dc,si)).ravel();zr=np.zeros_like(ur);zt=np.zeros_like(ut)
        return np.array([[np.r_[ur,zt],np.r_[zr,ut]],[np.r_[urr,zt],np.r_[zr,utr]],[np.r_[urt,zt],np.r_[zr,utt]]])
    def assemble(self):
        rows=[];rhs=[]
        for component in [0,1]:
            angles=np.arange(self.N+1)*np.pi/(2*self.N) if component==0 else np.arange(1,self.N+1)*np.pi/(2*(self.N+1))
            for t in angles:
                b,hp,zeta=self.geometry(t);h=b-self.a
                if h<=0:raise ArithmeticError('Plastic interface must enclose tunnel')
                for i in range(self.J):
                    rho=(1-np.cos(np.pi*i/self.J))/2;r=self.a+rho*h;bd=self.basis(rho,t,h,hp);ds=self.plastic(r)-self.far(t)
                    op=bd[1,0]+self.npsi*(bd[0,0]+bd[2,1])/r if component==0 else bd[1,1]-bd[0,1]/r+bd[2,0]/r
                    src=[-(1-self.npsi)*(ds[0]-ds[1])/4,-3*(1+self.npsi)*(ds[0]+ds[1])/4] if component==0 else [-ds[2],0]
                    rows.append(op);rhs.append(src)
            for t in angles:
                b,hp,zeta=self.geometry(t);rows.append(self.basis(1,t,b-self.a,hp)[0,component]);rhs.append(self.exterior_kernel(zeta)[component])
        mat=np.array(rows);rhs=np.array(rhs);scale=1/np.linalg.norm(mat,axis=1);self.coeff=np.linalg.solve(mat*scale[:,None],rhs*scale[:,None]);self.algebraic_residual=np.max(abs(mat@self.coeff-rhs))
    def kernels(self,t):
        # Step response via exact matrix exponential; robust for coincident poles.
        from scipy.linalg import expm
        den=np.array([self.em*self.ek,self.em*self.GK+self.GM*self.ek+self.GM*self.em,self.GM*self.GK])
        ee=3*self.K*den+np.array([self.GM*self.em*self.ek,self.GM*self.em*self.GK,0])
        qinf=1/(3*self.K);q0=den[0]/ee[0];qd0=(den[1]-ee[1]*q0)/ee[0]
        state=expm(np.array([[0,1],[-ee[2]/ee[0],-ee[1]/ee[0]]])*t)@np.array([q0-qinf,qd0])
        return np.array([1/self.GM+(1-np.exp(-self.GK*t/self.ek))/self.GK+t/self.em,qinf+state[0]])
    def query(self,r,theta,t):
        if not np.all(np.isfinite([r,theta,t])) or r<self.a-1e-10 or t<0:raise ValueError('Require finite coordinates, r >= tunnel radius and t >= 0')
        r=max(r,self.a)
        angle=np.arctan2(abs(np.sin(theta)),abs(np.cos(theta)));sg=np.sign(np.sin(theta)*np.cos(theta));b,hp,zeta=self.geometry(angle)
        if r<=b:
            ds=self.plastic(r)-self.far(angle);u=self.basis((r-self.a)/(b-self.a),angle,b-self.a,hp)[0]@self.coeff@self.kernels(t)
        else:
            z=r*np.exp(1j*angle);poly=np.r_[1,-z/self.R,self.c];roots=np.roots(poly);chosen=roots[abs(roots)>=1-1e-8]
            if len(chosen)!=1:raise ArithmeticError('Inverse map ambiguous')
            zeta=chosen[0];pp=self.gam+sum(v*zeta**(-k) for k,v in enumerate(self.aa,1));dp=sum(-k*v*zeta**(-k-1) for k,v in enumerate(self.aa,1))/self.DW(zeta);qq=self.gp+sum(v*zeta**(-k) for k,v in enumerate(self.bb,1));ss=4*pp.real;dd=2*(z.conjugate()*dp+qq)*z/z.conjugate();total=np.array([(ss-dd.real)/2,(ss+dd.real)/2,dd.imag/2]);ds=total-self.far(angle);u=self.exterior_kernel(zeta)@self.kernels(t)
        total=ds+self.far(angle);ds[2]*=sg;total[2]*=sg;u[1]*=sg
        return u,ds,total,b

