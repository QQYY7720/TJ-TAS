from plot_layout import layout_figure
"""Localized live point-history sidebar; uniform prescribed pressure postprocessing."""
import csv
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import numpy as np
from modular_app import ModularApp,ClearGuide
import field_app
from histories import point_history
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg,NavigationToolbar2Tk
from matplotlib.text import Text
import i18n
from terminology import CHOICES
from locale_text import text as local_text
from field_view import sample_field,draw_field

QUANTITIES=[('径向增量位移','Radial displacement increment','DeltaUr_m',1000,'mm'),('切向增量位移','Tangential displacement increment','DeltaUt_m',1000,'mm'),('水平增量位移','Horizontal displacement increment','DeltaUx_m',1000,'mm'),('竖直增量位移','Vertical displacement increment','DeltaUy_m',1000,'mm'),('位移模量','Displacement magnitude','DeltaUmag_m',1000,'mm'),('径向应力','Radial stress','SigmaR_MPa',1,'MPa'),('环向应力','Circumferential stress','SigmaTheta_MPa',1,'MPa'),('轴向应力','Axial stress','SigmaZ_MPa',1,'MPa'),('径向—切向剪应力','Radial-tangential shear stress','TauRT_MPa',1,'MPa'),('径向有效应力','Effective radial stress','SigmaREffective_MPa',1,'MPa'),('环向有效应力','Effective circumferential stress','SigmaThetaEffective_MPa',1,'MPa'),('轴向有效应力','Effective axial stress','SigmaZEffective_MPa',1,'MPa')]
from shear_quantities import SHEAR
for field,zh,en in SHEAR.values():
 if not any(q[2]==field for q in QUANTITIES):QUANTITIES.append((zh,en,field,1,'MPa'))
LABELS={'zh':{'panel':'点位时程查询','r':'距洞中心距离（m）','a':'极角（度）','end':'终止时间（天）','p':'孔隙水压力（MPa）','run':'更新时程','export':'导出时程数据','note':'有效应力＝应力－孔压；剪应力不变。\n孔压为给定均匀常数，非渗流耦合。','t':'时间 / 天','error':'请检查输入','ready':'先计算工况，再输入点位。'},'en':{'panel':'Point time histories','r':'Radius from tunnel centre (m)','a':'Polar angle (degrees)','end':'End time (days)','p':'Pore-water pressure (MPa)','run':'Update history','export':'Export history data','note':'Effective stress = stress - pore pressure.\nShear unchanged. Uniform prescribed pressure; no seepage coupling.','t':'Time / days','error':'Check inputs','ready':'Solve a case, then enter a point.'}}

from locale_text import EXACT
EXACT.update({LABELS['zh'][k]:LABELS['en'][k] for k in LABELS['zh']})
EXACT.update({'显示有效应力云图':'Show effective stress contours','使用主窗口已求解工况；不会覆盖当前结果。 Uses the solved case; results remain unchanged.':'Uses the solved case; existing results remain unchanged.'})

class LocalizedMapping(field_app.MappingDialog):
 def __init__(self,parent,*args,**kwargs):
  super().__init__(parent,*args,**kwargs);parent.owner.localize_all(self)

class LocalizedGuide(ClearGuide):
 def measurement_changed(self,event=None):
  super().measurement_changed(event);self.owner.localize_all(self)
 def import_csv(self):
  super().import_csv();self.owner.localize_all(self)
 def run(self):
  super().run();self.owner.localize_all(self)
 def poll(self):
  super().poll()
  if self.job is not None and self.job.done():self.localize_plot();self.owner.localize_all(self)
 def cancel(self):
  super().cancel();self.owner.localize_all(self)
 def localize_plot(self):
  for item in self.fig.findobj(Text):
   item.set_text(local_text(item.get_text()))
   item.set_fontfamily('Microsoft YaHei' if i18n.LANGUAGE=='zh' else 'Segoe UI')
  layout_figure(self.fig);self.chart.draw_idle()
 def draw_diagram(self):
  super().draw_diagram()
  for item in self.diagram.find_all():
   if self.diagram.type(item)=='text':self.diagram.itemconfigure(item,text=local_text(self.diagram.itemcget(item,'text')))

field_app.MappingDialog=LocalizedMapping

class HistoryApp(ModularApp):
 def __init__(self):
  super().__init__();self.root.geometry('1760x980');self.history_rows=None;self.history_job=None;self.lang_widgets=[]
  self.side=ttk.LabelFrame(self.root,padding=8);self.side.pack(side='right',fill='y',before=self.result_box.master)
  self.hr=tk.StringVar(value='3');self.ha=tk.StringVar(value='30');self.ht=tk.StringVar(value='100');self.hp=tk.StringVar(value='0');self.hkind=tk.StringVar();self.hvars=[self.hr,self.ha,self.ht,self.hp]
  for key,var in zip(['r','a','end','p'],self.hvars):
   label=ttk.Label(self.side);label.pack(anchor='w');self.lang_widgets.append((label,key));ttk.Entry(self.side,textvariable=var,width=24).pack(fill='x',pady=3)
  self.hbox=ttk.Combobox(self.side,textvariable=self.hkind,state='readonly',width=31);self.hbox.pack(fill='x',pady=6);self.hbox.bind('<<ComboboxSelected>>',lambda e:self.update_history())
  self.hbutton=ttk.Button(self.side,command=self.update_history);self.hbutton.pack(fill='x');self.lang_widgets.append((self.hbutton,'run'));button=ttk.Button(self.side,command=self.export_history);button.pack(fill='x',pady=4);self.lang_widgets.append((button,'export'));note=ttk.Label(self.side,wraplength=310);note.pack(fill='x',pady=6);self.lang_widgets.append((note,'note'))
  self.hfig=Figure(figsize=(3.8,3.2),dpi=100);self.hax=self.hfig.add_subplot();self.hchart=FigureCanvasTkAgg(self.hfig,self.side);self.hchart.get_tk_widget().pack(fill='both',expand=True);NavigationToolbar2Tk(self.hchart,self.side)
  self.hstatus=tk.StringVar();ttk.Label(self.side,textvariable=self.hstatus,wraplength=310).pack(fill='x')
  self.cloud_button=ttk.Button(self.side,command=self.show_effective_cloud);self.cloud_button.pack(fill='x',before=self.hchart.get_tk_widget());self.localize_history();self.localize_all();self.chart.mpl_connect('button_press_event',self.select_point)
 def localize_history(self):
  lang=i18n.LANGUAGE;d=LABELS[lang];index=self.hbox.current();self.side.configure(text=d['panel'])
  for w,key in self.lang_widgets:w.configure(text=d[key])
  self.hbox.configure(values=[q[0 if lang=='zh' else 1] for q in QUANTITIES]);self.hbox.current(max(0,index));self.hstatus.set(d['ready']);self.cloud_button.configure(text='显示有效应力云图' if lang=='zh' else 'Show effective stress contours')
 def switch_language(self,event=None):
  super().switch_language(event)
  if hasattr(self,'side'):self.localize_history();self.localize_all();self.draw_history()
  if hasattr(self,'guide') and self.guide.winfo_exists():
   self.guide.draw_diagram();self.guide.localize_plot();self.localize_all(self.guide)
 def plot(self):
  super().plot()
  if self.result is not None:
   for item in self.fig.findobj(Text):item.set_text(i18n.tr(item.get_text()));item.set_fontfamily('Microsoft YaHei' if i18n.LANGUAGE=='zh' else 'Segoe UI')
   layout_figure(self.fig);self.chart.draw_idle()
 def localize_all(self,window=None):
  window=window or self.root
  if isinstance(window,tk.Toplevel):window.title(local_text(window.title()))
  def walk(w):
   if isinstance(w,tk.Canvas):
    for item in w.find_all():
     if w.type(item)=='text':w.itemconfigure(item,text=local_text(w.itemcget(item,'text')))
   if isinstance(w,tk.Text):
    content=w.get('1.0','end-1c')
    if content:w.delete('1.0','end');w.insert('1.0',local_text(content))
   for child in w.winfo_children():
    if isinstance(child,(ttk.Label,ttk.Button,ttk.Checkbutton,ttk.Radiobutton,ttk.LabelFrame,tk.Label,tk.Button,tk.Checkbutton,tk.Radiobutton)):
     if not hasattr(child,'_locale_source'):child._locale_source=str(child.cget('text'))
     child.configure(text=local_text(child._locale_source))
    if isinstance(child,ttk.Notebook):
     for tab in child.tabs():
      page=child.nametowidget(tab)
      if not hasattr(page,'_tab_source'):page._tab_source=child.tab(tab,'text')
      child.tab(tab,text=local_text(page._tab_source))
    if isinstance(child,ttk.Treeview):
     for column in child['columns']:
      child.heading(column,text=local_text(child.heading(column,'text')))
    if isinstance(child,ttk.Combobox) and child not in [self.result_box,self.hbox] and str(child.cget('textvariable'))!=str(self.locale):
     if not hasattr(child,'_original_values'):child._original_values=list(child['values'])
     variable=None
     for host in [window,self,getattr(self,'guide',None)]:
      if host is None:continue
      for value in vars(host).values():
       if isinstance(value,tk.StringVar) and str(value)==str(child.cget('textvariable')):variable=value;break
     if variable is not None:
      current=variable.get()
      if not hasattr(variable,'_base_get'):variable._base_get=variable.get;variable._base_set=variable.set
      mapping={v:local_text(v) for v in child._original_values};reverse={v:k for k,v in mapping.items()}
      variable.get=lambda v=variable,rev=reverse:rev.get(v._base_get(),v._base_get())
      variable.set=lambda value,v=variable,mp=mapping:v._base_set(mp.get(value,value))
      child.configure(values=list(mapping.values()));variable.set(current)
    walk(child)
  walk(window)
  def watch(w):
   for child in w.winfo_children():
    if isinstance(child,ttk.Label):
     name=str(child.cget('textvariable'))
     if name and name not in (str(self.status),str(self.info)):
      value=self.root.getvar(name);self.root.setvar(name,local_text(value))
    watch(child)
  watch(window)
  # Show only the selected language's full product name.
  for widget,source in self._widget_original.items():
   if not widget.winfo_exists():continue
   if source in ['同济隧道解析求解软件','Tongji Tunnel Analytical Solver']:
    widget.configure(text=('同济隧道解析求解软件' if i18n.LANGUAGE=='zh' else 'Tongji Tunnel Analytical Solver'))
  self.root.title('TJ-TAS | '+('版本 1.0' if i18n.LANGUAGE=='zh' else 'Version 1.0'))
 def open_inversion(self):
  if not hasattr(self,'guide') or not self.guide.winfo_exists():self.guide=LocalizedGuide(self)
  else:self.guide.lift()
  self.localize_all(self.guide)
 def show_effective_cloud(self):
  if self.result is None:return
  try:
   p=float(self.hp.get());extent=float(self.entries['rmax'].get());t=float(self.entries['time'].get());index=max(0,self.hbox.current());q=QUANTITIES[index]
   if 'Effective' not in q[2]:raise ValueError('请先选择有效应力分量' if i18n.LANGUAGE=='zh' else 'Select an effective stress component first')
   if not np.isfinite(p) or p<0:raise ValueError('Invalid pore pressure')
   self.cloud_button.state(['disabled']);m=self.result
   self.effective_job=self.pool.submit(lambda:(sample_field(m,t,extent),q,p,m,t));self.root.after(100,self.poll_effective)
  except Exception as e:messagebox.showerror(LABELS[i18n.LANGUAGE]['error'],str(e))
 def poll_effective(self):
  if not self.effective_job.done():self.root.after(100,self.poll_effective);return
  self.cloud_button.state(['!disabled'])
  try:
   (x,y,fields),q,p,m,t=self.effective_job.result()
   if self.colorbar is not None:self.colorbar.remove();self.colorbar=None
   self.kind.set({'SigmaREffective_MPa':'Field Sigma rr','SigmaThetaEffective_MPa':'Field Sigma tt','SigmaZEffective_MPa':'Field Sigma zz'}[q[2]])
   self.ax.clear();base=q[2].replace('Effective','');values=fields[base]-p;mesh=draw_field(self.ax,m,x,y,values,q[2]);self.colorbar=self.fig.colorbar(mesh,ax=self.ax,label=q[0 if i18n.LANGUAGE=='zh' else 1]+' / MPa');self.ax.set_title(q[0 if i18n.LANGUAGE=='zh' else 1]+f' | p={p:g} MPa | t={t:g}')
   for item in self.fig.findobj(Text):item.set_text(i18n.tr(item.get_text()));item.set_fontfamily('Microsoft YaHei' if i18n.LANGUAGE=='zh' else 'Segoe UI')
   layout_figure(self.fig);self.chart.draw_idle()
  except Exception as e:self.hstatus.set(str(e))
 def pick(self,event):
  self.select_point(event)
 def select_point(self,event):
  if event.inaxes!=self.ax or event.xdata is None or not self.kind.get().startswith('Field'):return
  r=np.hypot(event.xdata,event.ydata)
  if self.result is not None and r>=self.result.a:self.hr.set(f'{r:.5g}');self.ha.set(f'{np.degrees(np.arctan2(event.ydata,event.xdata))%360:.5g}');self.update_history()
 def update_history(self):
  d=LABELS[i18n.LANGUAGE]
  if self.result is None:self.hstatus.set(d['ready']);return
  if self.history_job is not None and not self.history_job.done():return
  try:
   r,a,end,p=map(lambda v:float(v.get()),self.hvars)
   if not np.isfinite([r,a,end,p]).all() or end<=0 or p<0 or r<self.result.a:raise ValueError('r >= tunnel radius; end > 0; pore pressure >= 0')
   self.hbutton.state(['disabled']);self.history_job=self.pool.submit(point_history,self.result,r,a,np.linspace(0,end,121),p);self.root.after(100,self.poll_history)
  except Exception as e:messagebox.showerror(d['error'],str(e))
 def poll_history(self):
  if not self.history_job.done():self.root.after(100,self.poll_history);return
  self.hbutton.state(['!disabled'])
  try:self.history_rows=self.history_job.result();self.draw_history()
  except Exception as e:self.hstatus.set(str(e))
 def draw_history(self):
  if not self.history_rows:return
  q=QUANTITIES[max(0,self.hbox.current())];lang=i18n.LANGUAGE;self.hax.clear();t=[v['time_day'] for v in self.history_rows];y=[v[q[2]]*q[3] for v in self.history_rows];self.hax.plot(t,y,color='#0072B2');self.hax.set(xlabel=LABELS[lang]['t'],ylabel=q[0 if lang=='zh' else 1]+' / '+q[4]);self.hax.grid(alpha=.2)
  for text in self.hfig.findobj(Text):text.set_fontfamily('Microsoft YaHei' if lang=='zh' else 'Segoe UI')
  self.hfig.tight_layout();self.hchart.draw_idle();self.hstatus.set(('已更新；孔压仅作后处理。' if lang=='zh' else 'Updated; pressure is postprocessing only.'))
 def export_history(self):
  if not self.history_rows:return
  path=filedialog.asksaveasfilename(defaultextension='.csv')
  if path:
   lang=i18n.LANGUAGE;cols=['time_day']+[q[2] for q in QUANTITIES]+['pore_pressure_MPa']
   with open(path,'w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow([LABELS[lang]['t']]+[q[0 if lang=='zh' else 1]+' / '+q[4] for q in QUANTITIES]+[LABELS[lang]['p']]);w.writerows([[row['time_day']]+[row[q[2]]*q[3] for q in QUANTITIES]+[row['pore_pressure_MPa']] for row in self.history_rows])
if __name__=='__main__':HistoryApp().root.mainloop()
