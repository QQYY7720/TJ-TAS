"""Structured polar field sampling; no CSV interpolation or physics modification."""
import numpy as np
from api import evaluate

def sample_field(model,time,extent,nr=72,na=144):
    # Evaluate quadrant once; symmetry follows the source model.
    radius=np.geomspace(model.a,extent,nr);angle=np.linspace(0,2*np.pi,na+1)
    rr,tt=np.meshgrid(radius,angle);xx=rr*np.cos(tt);yy=rr*np.sin(tt)
    names=['DeltaUr_m','DeltaUt_m','DeltaUx_m','DeltaUy_m','DeltaUmag_m','SigmaR_MPa','SigmaTheta_MPa','SigmaZ_MPa','TauRT_MPa','TauXY_MPa','DeltaTauRT_MPa','DeltaTauXY_MPa']
    arrays={k:np.empty(rr.shape) for k in names};cache={}
    for i,t in enumerate(angle):
        folded=np.arctan2(abs(np.sin(t)),abs(np.cos(t)));key=round(float(folded),12)
        if key not in cache:
            cache[key]=[evaluate(model,r*np.cos(folded),r*np.sin(folded),time) for r in radius]
        sx=1 if np.cos(t)>=0 else -1;sy=1 if np.sin(t)>=0 else -1
        for j,q in enumerate(cache[key]):
            for name in names:
                sign=sx if name=='DeltaUx_m' else sy if name=='DeltaUy_m' else sx*sy if name in ['DeltaUt_m','TauRT_MPa','TauXY_MPa','DeltaTauRT_MPa','DeltaTauXY_MPa'] else 1
                arrays[name][i,j]=sign*q[name]
    return xx,yy,arrays

def draw_field(ax,model,xx,yy,values,label):
    from matplotlib.patches import Circle
    lo=float(np.min(values));hi=float(np.max(values));span=hi-lo
    if span<1e-12:lo-=1e-8;hi+=1e-8
    levels=np.linspace(lo,hi,25)
    signed=lo<0<hi
    cmap='RdBu_r' if signed else 'viridis'
    mesh=ax.contourf(xx,yy,values,levels=levels,cmap=cmap)
    lines=ax.contour(xx,yy,values,levels=levels[::3],colors='k',linewidths=.35,alpha=.3)
    t=np.linspace(0,2*np.pi,361);rp=np.array([model.geometry(np.arctan2(abs(np.sin(v)),abs(np.cos(v))))[0] for v in t])
    ax.plot(rp*np.cos(t),rp*np.sin(t),color='white',lw=2.8)
    ax.plot(rp*np.cos(t),rp*np.sin(t),color='#151515',ls='--',lw=1.2,label='固定塑性候选边界')
    ax.add_patch(Circle((0,0),model.a,facecolor='#f5f5f5',edgecolor='#202833',lw=1.4,zorder=10))
    extent=float(np.max(abs(xx)));ax.set(xlim=(-extent,extent),ylim=(-extent,extent),xlabel='x / m',ylabel='y / m');ax.set_aspect('equal');ax.grid(False) 
    from matplotlib.lines import Line2D
    fig=ax.figure;old=getattr(fig,'_field_legend_region',None)
    if old is not None and old in fig.axes:old.remove()
    region=fig.add_axes([.08,.015,.80,.075]);region.set_axis_off();region.set_in_layout(False)
    region.legend(handles=[Line2D([0],[0],color='#202833',lw=1.5,label='隧道洞壁'),Line2D([0],[0],color='#151515',ls='--',lw=1.2,label='固定塑性候选边界')],loc='center',ncol=2,fontsize=8,frameon=False,facecolor='#f5f7fb',edgecolor='#dce4ee',borderpad=.9,columnspacing=1.2)
    fig._field_legend_region=region;fig._field_source_ax=ax;fig._field_mesh=mesh
    return mesh


