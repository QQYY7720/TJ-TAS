import i18n
from plot_layout import layout_figure
"""TJ-TAS desktop release 0.3."""
import json,time
from i18n import tr
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import numpy as np
from query_app import QueryApp
from api import evaluate
from shear_quantities import FIELD_KEYS,CURVES,SHEAR_ZH
from field_view import sample_field,draw_field
from terminology import PARAMETERS,CHOICES,PhysicalChoice,axis_label,format_point
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg,NavigationToolbar2Tk
from matplotlib import rcParams
rcParams['font.family']=['Microsoft YaHei','SimHei','DejaVu Sans']
rcParams['axes.unicode_minus']=False

class SolverApp(QueryApp):
    def __init__(self):
        super().__init__();self.root.title('TJ-TAS');self.root.geometry('1520x980')
        self.canvas.destroy();right=next(c for c in self.root.winfo_children() if c!=self.button.master)
        self.fig=Figure(figsize=(9,7),dpi=100);self.ax=self.fig.add_subplot();self.chart=FigureCanvasTkAgg(self.fig,right);self.chart.get_tk_widget().pack(fill='both',expand=True);NavigationToolbar2Tk(self.chart,right)
        box=next(c for c in right.winfo_children() if isinstance(c,ttk.Combobox));box['values']=list(box['values'])+['Delta ux vs time','Delta uy vs time','Delta magnitude vs time','Sigma zz vs r','Normalized plastic radius','Field Delta ur','Field Delta ut','Field Delta ux','Field Delta uy','Field displacement magnitude','Field Sigma rr','Field Sigma tt','Field Sigma zz','Deformed wall']
        selected=self.kind.get();self.kind=PhysicalChoice(value=selected);box.configure(textvariable=self.kind,values=[CHOICES.get(v,v) for v in box['values']],width=40)
        left=self.button.master
        self.entries['tmax'].set('100');self.entries['rmax'].set('10');self.kind.set('Field displacement magnitude')
        self.scale=tk.DoubleVar(value=0);ttk.Label(left,text='当前显示时间 / 天').pack();ttk.Scale(left,from_=0,to=100,variable=self.scale,command=self.slide).pack(fill='x')
        for label,fn in [('保存工程参数',self.save_project),('加载工程参数',self.load_project),('导出 Excel 工作簿',self.excel),('导出高清图片 / 矢量图',self.image)]:ttk.Button(left,text=label,command=fn).pack(fill='x')
        self.status.set('请设置材料与工况参数，然后点击计算。');self.info=tk.StringVar(value='Version 1.0.0 · 固定塑性界面半解析模型');ttk.Label(left,textvariable=self.info,wraplength=235).pack(pady=5)
        self.chart.mpl_connect('button_press_event',self.pick);self.field_cache={};self.colorbar=None
    def slide(self,value):
        self.entries['time'].set(f'{float(value):.4g}')
        if self.result is not None:self.plot_parameters['time']=float(value);self.plot()
    def raw_data(self):
        kind=self.kind.get();m=self.result;p=self.plot_parameters
        if kind in CURVES:
            key,axis=CURVES[kind];xs=np.linspace(0,p['tmax'],121) if axis=='time' else np.linspace(m.a,p['rmax'],151);values=[]
            for value in xs:
                radius=p['r'] if axis=='time' else value;time=value if axis=='time' else p['time'];theta=np.deg2rad(p['theta']);values.append(evaluate(m,radius*np.cos(theta),radius*np.sin(theta),time)[key])
            return np.c_[xs,values],'time / days' if axis=='time' else 'r / m',SHEAR_ZH[kind]+' / MPa'
        if kind=='Normalized plastic radius':
            a=np.linspace(0,360,181);b=[m.geometry(np.arctan2(abs(np.sin(np.deg2rad(v))),abs(np.cos(np.deg2rad(v)))))[0]/m.a for v in a];return np.c_[a,b],'theta / degree','Rp / R0'
        if kind in ['Delta ux vs time','Delta uy vs time','Delta magnitude vs time','Sigma zz vs r']:
            x=np.linspace(0,p['tmax'],101) if 'time' in kind else np.linspace(m.a,p['rmax'],151);vals=[]
            key={'Delta ux vs time':'DeltaUx_m','Delta uy vs time':'DeltaUy_m','Delta magnitude vs time':'DeltaUmag_m','Sigma zz vs r':'SigmaZ_MPa'}[kind]
            for v in x:
                radius=p['r'] if 'time' in kind else v;t=v if 'time' in kind else p['time'];ang=np.deg2rad(p['theta']);q=evaluate(m,radius*np.cos(ang),radius*np.sin(ang),t);vals.append(q[key]*(1000 if key.startswith('Delta') else 1))
            return np.c_[x,vals],'time / days' if 'time' in kind else 'r / m',key.replace('_m',' / mm') if key.startswith('Delta') else key
        d,x,y=super().data();return d,axis_label(x),axis_label(y)
    def data(self):
        d,x,y=self.raw_data();return d,axis_label(x),axis_label(y)
    def plot(self):
        if self.result is None:return
        try:
            if self.colorbar is not None:self.colorbar.remove();self.colorbar=None
            self.ax.clear();self.ax.set_aspect('auto');kind=self.kind.get();m=self.result;p=self.plot_parameters
            angles=np.linspace(0,2*np.pi,181);rp=np.array([m.geometry(np.arctan2(abs(np.sin(t)),abs(np.cos(t))))[0] for t in angles])
            if kind.startswith('Field'):
                keys={'Field Delta ur':'DeltaUr_m','Field Delta ut':'DeltaUt_m','Field Delta ux':'DeltaUx_m','Field Delta uy':'DeltaUy_m','Field displacement magnitude':'DeltaUmag_m','Field Sigma rr':'SigmaR_MPa','Field Sigma tt':'SigmaTheta_MPa','Field Sigma zz':'SigmaZ_MPa'};keys.update(FIELD_KEYS);key=keys[kind]
                signature=(id(m),float(p['time']),float(p['rmax']))
                if signature not in self.field_cache:
                    self.field_cache.clear();self.field_cache[signature]=sample_field(m,p['time'],p['rmax'])
                xx,yy,fields=self.field_cache[signature];values=fields[key].copy()
                if key.startswith('Delta') and key.endswith('_m'):values*=1000
                mesh=draw_field(self.ax,m,xx,yy,values,key)
                self.colorbar=self.fig.colorbar(mesh,ax=self.ax,pad=.025,shrink=.9,label='开挖增量位移 / mm' if key.startswith('Delta') and key.endswith('_m') else '应力 / MPa')
                self.info.set(i18n.tr(f'采样最小值 {values.min():.5g}；最大值 {values.max():.5g}\n径向 72 × 角向 144 采样区间\n显示范围不改变解析远场边界'))
            elif kind=='Deformed wall':
                uv=np.array([m.query(m.a,t,p['time'])[0] for t in angles]);factor=100
                self.ax.plot(m.a*np.cos(angles),m.a*np.sin(angles),'k--',label='开挖前参考洞壁');self.ax.plot((m.a+factor*uv[:,0])*np.cos(angles)-factor*uv[:,1]*np.sin(angles),(m.a+factor*uv[:,0])*np.sin(angles)+factor*uv[:,1]*np.cos(angles),label='开挖增量变形（放大100倍）');self.ax.set_aspect('equal');self.ax.legend()
            else:
                d,x,y=self.data();self.ax.plot(d[:,0],d[:,1],color='#0072B2',lw=1.8);self.ax.set(xlabel=x,ylabel=y)
                if kind=='Plastic boundary':self.ax.set_aspect('equal');self.ax.plot(m.a*np.cos(angles),m.a*np.sin(angles),'k--')
                area=np.trapezoid(rp**2,angles)/2-np.pi*m.a**2;self.info.set(i18n.tr(f'塑性区最小半径 {rp.min():.6g} m；最大值 {rp.max():.6g} m\n塑性环区面积 {area:.6g} m²\n固定塑性候选分支；边界不随时间变化'))
            self.ax.set_xlabel(axis_label(self.ax.get_xlabel()));self.ax.set_ylabel(axis_label(self.ax.get_ylabel()));self.ax.set_title(f'{CHOICES.get(kind,kind)}  ·  {p["time"]:g} 天',fontsize=11,pad=10,wrap=True)
            from matplotlib.text import Text
            from ui_fonts import font_family
            for item in self.fig.findobj(Text):
                item.set_text(i18n.tr(item.get_text()))
                item.set_fontfamily(font_family())
            title=self.ax.get_title()
            if p['time']==1 and title.endswith('1 days'):
                self.ax.set_title(title[:-1])
            ylabel=self.ax.get_ylabel()
            if ' / ' in ylabel:
                quantity,unit=ylabel.rsplit(' / ',1)
                quantity=quantity.split(' versus ')[0].split('随')[0]
                self.ax.set_ylabel(quantity+' / '+unit)
            self.ax.grid(alpha=.2) if not kind.startswith('Field') else self.ax.grid(False);layout_figure(self.fig);self.chart.draw_idle()
        except Exception as e:messagebox.showerror('Plot',str(e))
    def pick(self,event):
        if self.result is None or not self.kind.get().startswith('Field') or event.xdata is None:return
        try:
            q=evaluate(self.result,event.xdata,event.ydata,self.plot_parameters['time']);messagebox.showinfo('半解析结果点位查询',tr(format_point(q)))
        except ValueError:pass
    def save_project(self):
        path=filedialog.asksaveasfilename(defaultextension='.json')
        if path:
            with open(path,'w',encoding='utf-8') as f:json.dump({'software':'TJ-TAS','full_name_en':'Tongji Tunnel Analytical Solver','team':'Huaning Wang Research Group, Tongji University','module':'Non-hydrostatic Viscoelastic–Plastic Tunnel Analysis Module','version':'1.0.0','units':'MPa / m / day; viscosity MPa day','parameters':{k:v.get() for k,v in self.entries.items()}},f,indent=2)
    def load_project(self):
        path=filedialog.askopenfilename(filetypes=[('Project','*.json')])
        if path:
            try:
                with open(path,encoding='utf-8-sig') as f:p=json.load(f)['parameters']
                for k,v in p.items():
                    if k in self.entries:self.entries[k].set(str(v))
                self.result=None;self.model_signature=None;self.status.set('工程参数已加载，点击计算以求解。')
            except Exception as e:messagebox.showerror('Project',str(e))
    def excel(self):
        if self.result is None:return
        if self.kind.get().startswith('Field') or self.kind.get()=='Deformed wall':messagebox.showinfo('Export','请选择曲线模式后导出 Excel');return
        from openpyxl import Workbook
        path=filedialog.asksaveasfilename(defaultextension='.xlsx')
        if path:
            d,x,y=self.data();x=axis_label(x);y=axis_label(y);book=Workbook();ws=book.active;ws.title='Curve';ws.append([x,y]);[ws.append(list(map(float,row))) for row in d];meta=book.create_sheet('Parameters');meta.append(['Software','TJ-TAS 1.0.0']);meta.append(['Displacement reference','Excavation perturbation including instantaneous response']);meta.append(['Units','MPa / m / day']);[meta.append([tr(PARAMETERS.get(k,k)),v]) for k,v in self.plot_parameters.items()];book.save(path)
    def image(self):
        if self.result is None:return
        path=filedialog.asksaveasfilename(defaultextension='.png',filetypes=[('PNG','*.png'),('SVG','*.svg'),('PDF','*.pdf')])
        if path:self.fig.savefig(path,dpi=500,bbox_inches='tight')
if __name__=='__main__':SolverApp().root.mainloop()



