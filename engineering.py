"""Engineering analyses of the unchanged fixed-interface semi-analytical model."""
import copy
import numpy as np
from scipy.optimize import least_squares
from query_model import QueryModel

def parameters(m):
 return dict(px=m.px,py=m.py,a=m.a,cohesion=m.coh,phi=np.degrees(m.ph),psi=np.degrees(m.psi),GM=m.GM,GK=m.GK,etaM=m.em,etaK=m.ek,K=m.K,m=m.m,n=m.n,J=m.J,N=m.N)

def check(cancel):
 if cancel is not None and cancel.is_set():raise InterruptedError('Cancelled')

def wall_basis(m,angles):
 out=[]
 for t in angles:
  f=np.arctan2(abs(np.sin(t)),abs(np.cos(t)));b,hp,z=m.geometry(f);v=m.basis(0,f,b-m.a,hp)[0]@m.coeff;v[1]*=np.sign(np.sin(t)*np.cos(t));out.append(v)
 return np.array(out)

def response(m,times,na=181,cancel=None):
 angles=np.linspace(0,np.pi,na);basis=wall_basis(m,angles);ur=[];ut=[]
 for t in times:check(cancel);u=basis@m.kernels(t);ur.append(u[:,0]);ut.append(u[:,1])
 ur=np.array(ur);ut=np.array(ut);conv=-ur*1000;imax=conv.argmax(1);rows=[]
 for i,t in enumerate(times):
  # Opposite points share the same local components by central symmetry.
  # Euclidean chord includes both radial and tangential displacement.
  chord=2*np.hypot(m.a+ur[i],ut[i]);loss=(2*m.a-chord)*1000
  x=(m.a+ur[i])*np.cos(angles)-ut[i]*np.sin(angles);y=(m.a+ur[i])*np.sin(angles)+ut[i]*np.cos(angles)
  area=abs(np.sum(x[:-1]*y[1:]-x[1:]*y[:-1])) # half polygon doubled by central symmetry
  rows.append([t,conv[i,imax[i]],np.degrees(angles[imax[i]]),np.max(np.hypot(ur[i],ut[i]))*1000,np.max(loss),100*((na-1)*m.a*m.a*np.sin(np.pi/(na-1))-area)/(np.pi*m.a*m.a)])
 return dict(columns=['time_day','max_inward_radial_mm','maximum_direction_deg','max_displacement_magnitude_mm','max_diameter_shortening_mm','sampled_void_area_loss_percent'],rows=rows,angles_deg=np.degrees(angles).tolist(),convergence_mm=conv.tolist(),notes='Directions modulo 180 degrees; sampled extrema. Area from deformed wall polygon; small-deformation model, not safety assessment.')

def hydrostatic(m,times,reference='mean',cancel=None):
 check(cancel);p=parameters(m);stress=(m.px+m.py)/2 if reference=='mean' else m.py;p.update(px=stress,py=stress);h=QueryModel(**p);check(cancel)
 nh=response(m,times,cancel=cancel);hh=response(h,times,cancel=cancel);rows=[]
 for a,b in zip(nh['rows'],hh['rows']):
  delta=b[1]-a[1];relative=None if abs(a[1])<1e-9 else 100*delta/abs(a[1]);rows.append([a[0],a[1],b[1],delta,relative])
 return dict(columns=['time_day','nonhydro_max_convergence_mm','hydro_max_convergence_mm','hydro_minus_nonhydro_mm','signed_error_percent'],rows=rows,reference=reference,reference_pressure_MPa=stress,notes='Negative signed error means hydrostatic approximation underestimates inward convergence. No automatic safety conclusion.')

def diagnostics(m,times,cancel=None):
 rows=[]
 for t in times:
  kp=m.kernels(t);eps=max(1e-5,1e-5*(1+t));rate=(m.kernels(t+eps)-m.kernels(max(0,t-eps)))/(eps if t==0 else 2*eps)
  for theta in np.linspace(0,np.pi/2,13):
   check(cancel);b,hp,z=m.geometry(theta)
   bd=m.basis(1,theta,b-m.a,hp);jump=np.max(abs(bd[0]@m.coeff-m.exterior_kernel(z)))
   for rho in [0,.25,.5,.75,.95,1.]:
    r=m.a+rho*(b-m.a);bd=m.basis(rho,theta,b-m.a,hp);ds=m.plastic(r)-m.far(theta)
    pl=-(bd[0,0]+bd[2,1])@m.coeff/r-np.array([-(ds[0]-ds[1])/4,3*(ds[0]+ds[1])/4])
    s=m.plastic(r);sz=(-1+9*m.K*kp[1]/2)*(s[0]+s[1]);margin=min(sz-s[0],s[1]-sz)
    rows.append([t,np.degrees(theta),rho,float(pl@kp),float(pl@rate),float(margin),float(jump),bool(pl@kp>=-1e-8 and pl@rate>=-1e-8 and margin>=-1e-6)])
 return dict(columns=['time_day','angle_deg','normalized_plastic_depth','plastic_multiplier','plastic_multiplier_rate_per_day','principal_order_margin_MPa','interface_kernel_jump','sample_checks_pass'],rows=rows,notes='Includes strict interface. Sampled checks and finite-difference rates do not prove continuous-path admissibility. A failed sample must remain visible.')

def monitoring(m,times,cancel=None):
 # Rank two log-viscosity sensitivities. Greedy D-optimal selection, stated noise scale.
 angles=np.deg2rad([0,15,30,45,60,75,90]);basis=wall_basis(m,angles);candidates=[]
 for t in times:
  if t<=0:continue
  for j,a in enumerate(angles):
   check(cancel);sens=[]
   for attr in ['em','ek']:
    plus=copy.copy(m);minus=copy.copy(m);setattr(plus,attr,getattr(m,attr)*np.exp(.001));setattr(minus,attr,getattr(m,attr)*np.exp(-.001));sens.append(float(-1000*basis[j,0]@(plus.kernels(t)-minus.kernels(t))/.002))
   candidates.append([float(t),float(np.degrees(a)),*sens])
 fisher=np.eye(2)*1e-12;selected=[]
 for _ in range(min(6,len(candidates))):
  scores=[np.linalg.slogdet(fisher+np.outer(v[2:],v[2:]))[1] for v in candidates];v=candidates.pop(int(np.argmax(scores)));fisher+=np.outer(v[2:],v[2:]);selected.append(v)
 return dict(columns=['time_day','wall_angle_deg','sensitivity_log_Maxwell_viscosity_mm','sensitivity_log_Kelvin_viscosity_mm'],rows=selected,condition_number=float(np.linalg.cond(fisher)),notes='Greedy D-optimal candidate ranking for two viscosities only, equal independent measurement noise. Design suggestion, not a globally optimal or validated field monitoring scheme.')

def chord_distances(m,times,angles_degrees=(90.,180.)):
 """Euclidean distance of the two independently displaced wall endpoints, in m."""
 angles=np.deg2rad(angles_degrees);b=wall_basis(m,angles);c=np.cos(angles);sn=np.sin(angles);original=m.a*np.c_[c,sn];lengths=[]
 for t in times:
  u=b@m.kernels(float(t));cart=np.c_[c*u[:,0]-sn*u[:,1],sn*u[:,0]+c*u[:,1]];positions=original+cart;lengths.append(float(np.linalg.norm(positions[1]-positions[0])))
 return np.array(lengths)

def invert(m,data,reference_time=0.,cancel=None,observation_type="radial"):
 # Input columns time_day, angle_deg, measured_change_mm; reference is an actual monitoring zero.
 data=np.asarray(data,float)
 if data.ndim!=2 or data.shape[1]!=3 or len(data)<4 or not np.all(np.isfinite(data)) or min(data[:,0])<reference_time or reference_time<0:raise ValueError('Need >=4 finite rows: time_day, angle_deg, measured_change_mm; all times >= monitoring zero')
 if observation_type not in ['radial','horizontal','vertical','diagonal_90_180']:raise ValueError('Unknown observation type')
 if observation_type!='radial':data=data.copy();data[:,1]=0 if observation_type=='horizontal' else 90
 full_basis=wall_basis(m,np.deg2rad(data[:,1]));basis=full_basis[:,0,:];initial=np.log([m.em,m.ek])
 def residual(logp):
  check(cancel);q=copy.copy(m);q.em,q.ek=np.exp(logp);zero=q.kernels(reference_time)
  if observation_type=='radial':pred=np.array([-1000*b@(q.kernels(t)-zero) for b,t in zip(basis,data[:,0])])
  elif observation_type=='diagonal_90_180':
   lengths=chord_distances(q,np.r_[reference_time,data[:,0]])
   pred=1000*(lengths[0]-lengths[1:])
  else:
   pred=[]
   for b,t in zip(full_basis,data[:,0]):
    u=b@q.kernels(t);u0=b@zero
    pred.append(2000*(np.hypot(m.a+u0[0],u0[1])-np.hypot(m.a+u[0],u[1])))
   pred=np.array(pred)
  return pred-data[:,2]
 fit=least_squares(residual,initial,bounds=(initial-np.log(100),initial+np.log(100)),max_nfev=150)
 if not fit.success:raise ArithmeticError(fit.message)
 rank=np.linalg.matrix_rank(fit.jac);cond=float(np.linalg.cond(fit.jac));pred=data[:,2]+fit.fun
 report=dict(columns=['time_day','angle_deg','observed_inward_change_mm','fitted_inward_change_mm','residual_mm'],rows=np.c_[data,pred,fit.fun].tolist(),estimated_etaM_MPa_day=float(np.exp(fit.x[0])),estimated_etaK_MPa_day=float(np.exp(fit.x[1])),RMSE_mm=float(np.sqrt(np.mean(fit.fun**2))),jacobian_rank=int(rank),jacobian_condition=cond,monitoring_zero_day=reference_time,observation_type=observation_type,notes='Fits two viscosities only; other parameters fixed. Data must match the stated observation type and excavation-perturbation change after monitoring zero; chord distances use both displacement components. No uncertainty interval supplied; fitted parameters are not automatically accepted into the model.')

 if observation_type=='diagonal_90_180':
  report['columns'][1]='angle_A_deg';report['columns'].append('angle_B_deg')
  for row in report['rows']:row.append(180.)
  report['endpoint_angles_deg']=[90.,180.]
  report['reference_definition']='L(first monitoring time)-L(t), positive for shortening; two displaced wall points'
 return report
