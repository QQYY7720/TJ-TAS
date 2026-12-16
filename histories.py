"""Point histories and prescribed pore-pressure effective-stress postprocessing."""
import numpy as np
from api import evaluate

def point_history(model,radius,angle_degrees,times,pore_pressure=0.):
 if not np.isfinite([radius,angle_degrees,pore_pressure]).all() or radius<model.a or pore_pressure<0:raise ValueError('Require radius >= tunnel radius and nonnegative finite pore pressure')
 rows=[];theta=np.deg2rad(angle_degrees)
 for t in times:
  q=evaluate(model,radius*np.cos(theta),radius*np.sin(theta),float(t))
  for name in ['SigmaR','SigmaTheta','SigmaZ','SigmaX','SigmaY']:q[name+'Effective_MPa']=q[name+'_MPa']-pore_pressure
  q['pore_pressure_MPa']=float(pore_pressure);q['effective_stress_assumption']='prescribed uniform pore pressure; Biot coefficient 1; postprocessing only, no seepage coupling'
  rows.append(q)
 return rows
