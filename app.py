"""Standalone Tk desktop UI. Run python app.py."""
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from concurrent.futures import ThreadPoolExecutor
import csv
import numpy as np
from material import Material
from solver import run,displacement

class App:
    def __init__(self):
        self.root=tk.Tk();self.root.title('Tunnel Python — Burgers / Mohr-Coulomb');self.root.geometry('1100x760');self.pool=ThreadPoolExecutor(1);self.result=None
        left=ttk.Frame(self.root,padding=12);left.pack(side='left',fill='y');self.entries={}
        for key,value in dict(E=5000,nu=.25,GK=4000,etaM=60000,etaK=8000,cohesion=2,phi=30,psi=10,a=2,outer=20,px=10,py=15,nr=24,modes=6,nt=28,end=5,dt=.5,unload=20).items():
            row=ttk.Frame(left);row.pack(fill='x');ttk.Label(row,text=key,width=12).pack(side='left');v=tk.StringVar(value=str(value));ttk.Entry(row,textvariable=v,width=12).pack(side='left');self.entries[key]=v
        ttk.Label(left,text='MPa / m / day; angles: degrees').pack(pady=8)
        self.button=ttk.Button(left,text='Calculate',command=self.calculate);self.button.pack(fill='x');ttk.Button(left,text='Export CSV',command=self.export).pack(fill='x')
        self.status=tk.StringVar(value='Ready');ttk.Label(left,textvariable=self.status,wraplength=220).pack(pady=10)
        right=ttk.Frame(self.root);right.pack(side='left',fill='both',expand=True)
        self.kind=tk.StringVar(value='Wall displacement vs time')
        box=ttk.Combobox(right,textvariable=self.kind,state='readonly',values=['Wall displacement vs time','Radial displacement','Radial stress','Hoop stress','Deformed tunnel']);box.pack(fill='x');box.bind('<<ComboboxSelected>>',lambda e:self.plot())
        self.canvas=tk.Canvas(right,bg='white');self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.plot())
    def calculate(self):
        try:
            p={k:float(v.get()) for k,v in self.entries.items()}
            if not all(np.isfinite(list(p.values()))):raise ValueError('Inputs must be finite')
            for k in ['nr','modes','nt','unload']:
                if p[k]!=int(p[k]):raise ValueError(k+' must be integer')
                p[k]=int(p[k])
            m=Material(**{k:p.pop(k) for k in ['E','nu','GK','etaM','etaK','cohesion','phi','psi']})
        except Exception as e:messagebox.showerror('Input',str(e));return
        self.button.state(['disabled']);self.status.set('Computing...');self.future=self.pool.submit(run,m,**p);self.root.after(200,self.poll)
    def poll(self):
        if not self.future.done():self.root.after(200,self.poll);return
        self.button.state(['!disabled'])
        try:self.result=self.future.result();self.status.set('Converged; tension positive.\nPlots at theta=0 unless specified.');self.plot()
        except Exception as e:messagebox.showerror('Calculation failed',str(e));self.status.set('Failed')
    def data(self):
        r=self.result;f=r['frames'][-1];kind=self.kind.get();a=r['radii'][0]
        if kind=='Wall displacement vs time':
            return np.array([[v['time'],1000*(displacement(r,v,a,0)[0]-a*v['background'][0])] for v in r['frames']]),'time / day','wall excavation ur / mm'
        if kind=='Deformed tunnel':
            ts=np.linspace(0,2*np.pi,181);uv=np.array([displacement(r,f,a,t) for t in ts]);rad=a+100*uv[:,0];return np.c_[rad*np.cos(ts)-100*uv[:,1]*np.sin(ts),rad*np.sin(ts)+100*uv[:,1]*np.cos(ts)],'x / m','y / m (displacement x100)'
        if kind=='Radial displacement':
            rs=np.linspace(a,r['radii'][-1],120);return np.array([[v,1000*(displacement(r,f,v,0)[0]-v*f['background'][0])] for v in rs]),'r / m','excavation ur / mm'
        tmin=min(r['points'][:,1]);mask=np.isclose(r['points'][:,1],tmin);col=0 if kind=='Radial stress' else 1
        return np.c_[r['points'][mask,0],f['stress'][mask,col]],'r / m',f'{kind} / MPa; theta={np.degrees(tmin):.2f} deg'
    def plot(self):
        c=self.canvas;c.delete('all')
        if self.result is None:return
        data,xlab,ylab=self.data();w=max(c.winfo_width(),300);h=max(c.winfo_height(),300);lo=data.min(0);hi=data.max(0);span=hi-lo;span[span<1e-14]=1;lo-=span*.05;hi+=span*.05
        xy=(data-lo)/(hi-lo);xy[:,0]=65+xy[:,0]*(w-100);xy[:,1]=h-60-xy[:,1]*(h-110)
        c.create_line(65,40,65,h-60,w-35,h-60,fill='black');c.create_text(w/2,h-20,text=xlab);c.create_text(w/2,20,text=ylab);c.create_line(*xy.ravel().tolist(),fill='#1565c0',width=2)
        for i in range(5):
            q=i/4;x=65+q*(w-100);y=h-60-q*(h-110);c.create_text(x,h-43,text=f'{lo[0]+q*(hi[0]-lo[0]):.3g}');c.create_text(32,y,text=f'{lo[1]+q*(hi[1]-lo[1]):.3g}')
    def export(self):
        if self.result is None:return
        path=filedialog.asksaveasfilename(defaultextension='.csv')
        if not path:return
        r=self.result
        with open(path,'w',newline='',encoding='utf-8-sig') as stream:
            writer=csv.writer(stream);writer.writerow(['time_day','r_m','theta_rad','sigma_rr_MPa','sigma_tt_MPa','sigma_zz_MPa','tau_rt_MPa','ur_total_m','ut_total_m','lambda_history','ur_excavation_m','ut_excavation_m'])
            for f in r['frames']:
                for i,(radius,t) in enumerate(r['points']):writer.writerow([f['time'],radius,t,*f['stress'][i],*displacement(r,f,radius,t),f['plastic'][i],*(displacement(r,f,radius,t)-radius*np.array([f['background'][0]*np.cos(t)**2+f['background'][1]*np.sin(t)**2,(f['background'][1]-f['background'][0])*np.sin(t)*np.cos(t)]))])
        self.status.set('CSV exported')

if __name__=='__main__':App().root.mainloop()
