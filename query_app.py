import i18n
"""GUI for the specified arbitrary-space/time Mathematica query package."""
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import numpy as np
import csv
from app import App
from query_model import QueryModel
from terminology import PARAMETERS

class QueryApp(App):
    def __init__(self):
        super().__init__();self.root.title('Tunnel Query — incremental displacement / stress / plastic radius')
        left=self.button.master
        for child in left.winfo_children():child.destroy()
        self.entries={}
        defaults=dict(px=10,py=15,a=2,cohesion=2,phi=30,psi=10,GM=2000,GK=4000,etaM=60000,etaK=8000,K=3333.333333333333,r=3,theta=30,time=1,tmax=10,rmax=10)
        for key,value in defaults.items():
            row=ttk.Frame(left);row.pack(fill='x');ttk.Label(row,text=PARAMETERS.get(key,key),width=32).pack(side='left');v=tk.StringVar(value=str(value));ttk.Entry(row,textvariable=v,width=15).pack(side='left');self.entries[key]=v
        ttk.Label(left,text='位移：开挖扰动增量，包含瞬时响应\n应力：压应力为正；极角从水平正向逆时针计').pack(pady=5)
        self.button=ttk.Button(left,text='计算 / 刷新结果',command=self.calculate);self.button.pack(fill='x');ttk.Button(left,text='导出当前曲线 CSV',command=self.export).pack(fill='x');ttk.Label(left,textvariable=self.status,wraplength=230).pack(pady=5)
        right=self.canvas.master;box=next(c for c in right.winfo_children() if isinstance(c,ttk.Combobox))
        box['values']=['Delta ur vs time','Delta ut vs time','Delta ur vs r','Delta ut vs r','Delta ur vs theta','Delta ut vs theta','Sigma rr vs r','Sigma tt vs r','Tau rt vs r','Plastic radius vs theta','Plastic boundary'];self.kind.set('Delta ur vs time');self.model_signature=None
    def calculate(self):
        try:
            p={k:float(v.get()) for k,v in self.entries.items()}
            if not all(np.isfinite(list(p.values()))) or p['r']<p['a'] or min(p['time'],p['tmax'])<0 or p['rmax']<=p['a']:raise ValueError('Invalid coordinates or plotting ranges')
            self.plot_parameters=p;modelkeys=['px','py','a','cohesion','phi','psi','GM','GK','etaM','etaK','K'];kwargs={k:p[k] for k in modelkeys};signature=tuple(kwargs.values())
            if self.model_signature==signature and self.result is not None:self.plot();return
            self.model_signature=signature;self.button.state(['disabled']);self.status.set('正在求解塑性界面与位移配点方程……');self.future=self.pool.submit(QueryModel,**kwargs);self.root.after(200,self.poll)
        except Exception as e:messagebox.showerror('Input',str(e))
    def poll(self):
        if not self.future.done():self.root.after(200,self.poll);return
        self.button.state(['!disabled'])
        try:
            self.result=self.future.result();self.status.set(i18n.tr(f'数值求解已收敛，配点残差 {self.result.algebraic_residual:.2e}\n压应力为正；塑性候选边界不随时间变化。'));self.plot()
        except Exception as e:self.model_signature=None;messagebox.showerror('计算失败',str(e));self.status.set('计算失败，请检查参数')
    def data(self):
        m=self.result;p=self.plot_parameters;kind=self.kind.get();theta=np.deg2rad(p['theta']);r=p['r'];t=p['time']
        if 'Plastic' in kind:
            angles=np.linspace(0,2*np.pi,181);radius=np.array([m.geometry(np.arctan2(abs(np.sin(v)),abs(np.cos(v))))[0] for v in angles])
            if kind=='Plastic boundary':return np.c_[radius*np.cos(angles),radius*np.sin(angles)],'x / m','y / m; fixed candidate interface'
            return np.c_[np.degrees(angles),radius],'theta / degree','plastic radius / m (fixed in time)'
        if 'time' in kind:xs=np.linspace(0,p['tmax'],101);args=[(r,theta,v) for v in xs];xlabel='time / day'
        elif 'theta' in kind:xs=np.linspace(0,360,181);args=[(r,np.deg2rad(v),t) for v in xs];xlabel='theta / degree'
        else:xs=np.linspace(m.a,p['rmax'],151);args=[(v,theta,t) for v in xs];xlabel='r / m'
        vals=[]
        for args1 in args:
            u,ds,total,b=m.query(*args1)
            vals.append(1000*u[0 if 'ur' in kind else 1] if kind.startswith('Delta') else total[0 if 'rr' in kind else 1 if 'tt' in kind else 2])
        return np.c_[xs,vals],xlabel,kind+(' / mm' if kind.startswith('Delta') else ' / MPa')
    def plot(self):
        try:super().plot()
        except Exception as e:messagebox.showerror('绘图失败',str(e))
    def export(self):
        if self.result is None:return
        path=filedialog.asksaveasfilename(defaultextension='.csv')
        if path:
            data,x,y=self.data()
            with open(path,'w',newline='',encoding='utf-8-sig') as f:
                w=csv.writer(f);w.writerow([x,y]);w.writerows(data)

if __name__=='__main__':QueryApp().root.mainloop()
