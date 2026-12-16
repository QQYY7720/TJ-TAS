from plot_layout import layout_figure
"""Engineering workbench with cancellable background analyses and explicit assumptions."""
import csv,json,threading
from pathlib import Path
import numpy as np
import tkinter as tk
from scroll_panel import ScrollPanel
from figure_export import add_jpg_button
from locale_text import text as local_text
from tkinter import ttk,messagebox,filedialog
from bilingual_app import BilingualApp
from engineering import response,hydrostatic,diagnostics,monitoring,invert,parameters
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg,NavigationToolbar2Tk

TASKS=['收敛方位与净空 / Convergence and clearance','等压近似误差 / Hydrostatic approximation','适用性采样诊断 / Admissibility sampling','监测点与时间建议 / Monitoring design','两项黏度反演 / Two-viscosity identification']
class Workbench(tk.Toplevel):
 def __init__(self,owner):
  super().__init__(owner.root);self.owner=owner;self.title('TJ-TAS | 工程分析 / Engineering assessment');self.geometry('1250x850');self.protocol('WM_DELETE_WINDOW',self.close);self.job=None;self.report=None
  self.geometry(f'{min(1250, self.winfo_screenwidth()-70)}x{min(850, self.winfo_screenheight()-120)}')
  self.viewport=ScrollPanel(self,horizontal=True)
  self.viewport.pack(fill='both',expand=True)
  self.body=self.viewport.content
  control=ttk.Frame(self.body,padding=12);control.pack(fill='x');self.task=tk.StringVar(value=TASKS[0]);ttk.Combobox(control,textvariable=self.task,values=TASKS,state='readonly',width=58).grid(row=0,column=0,columnspan=4,sticky='w')
  self.end=tk.StringVar(value=owner.entries['tmax'].get());self.count=tk.StringVar(value='21');self.zero=tk.StringVar(value='0');self.tolerance=tk.StringVar(value='10');self.ref=tk.StringVar(value='mean')
  for col,(label,var) in enumerate([('结束时间 / End (days)',self.end),('时间点数 / Samples',self.count),('监测零点 / Monitoring zero (day)',self.zero),('误差容限 / Tolerance (%)',self.tolerance)]):
   ttk.Label(control,text=label).grid(row=1,column=col,padx=6,pady=5);ttk.Entry(control,textvariable=var,width=18).grid(row=2,column=col,padx=6)
  ttk.Label(control,text='等压参考 / Hydrostatic reference').grid(row=3,column=0,pady=6);ttk.Combobox(control,textvariable=self.ref,values=['mean','vertical'],state='readonly',width=16).grid(row=3,column=1);ttk.Label(control,text='mean: (Px+Py)/2; vertical: Py').grid(row=3,column=2,columnspan=2)
  buttons=ttk.Frame(self.body,padding=8);buttons.pack(fill='x');self.runbutton=ttk.Button(buttons,style='Primary.TButton',text='开始分析 / Run',command=self.run);self.runbutton.pack(side='left',padx=4);ttk.Button(buttons,text='取消 / Cancel',command=self.cancel).pack(side='left',padx=4);ttk.Button(buttons,text='导出表格 / Export CSV',command=self.export).pack(side='left',padx=4);ttk.Button(buttons,text='导出报告 / Export JSON',command=self.save).pack(side='left',padx=4)
  self.bar=ttk.Progressbar(buttons,mode='indeterminate');self.bar.pack(side='right',fill='x',expand=True,padx=10)
  ttk.Separator(self.body).pack(fill='x',padx=10,pady=(2,4))
  self.status=tk.StringVar(value='使用主窗口已求解工况；不会覆盖当前结果。 Uses the solved case; results remain unchanged.');ttk.Label(self.body,textvariable=self.status,wraplength=1150,padding=8).pack(fill='x')
  self.notes=tk.Text(self.body,height=4,wrap='word');self.notes.pack(fill='x',padx=10);self.notes.insert('end','固定界面候选解；样本诊断不是连续路径证明。阈值不是安全判定。\nFixed-interface candidate; sampled diagnostics are not continuous-path proof. Thresholds are not safety limits.\n反演CSV要求 time_day, angle_deg, measured_change_mm；正值表示自监测零点起的向内开挖扰动位移变化。')
  tabs=ttk.Notebook(self.body,style='Results.TNotebook');tabs.pack(fill='both',expand=True,padx=10,pady=8);table=ttk.Frame(tabs);plot=ttk.Frame(tabs);tabs.add(table,text='数值表格 / Results');tabs.add(plot,text='分析图 / Plot')
  def reveal_plot(event):
   if tabs.select()==str(plot):
    self.after_idle(lambda:self.viewport.canvas.yview_moveto(1))
  tabs.bind('<<NotebookTabChanged>>',reveal_plot)
  self.tree=ttk.Treeview(table,show='headings');ys=ttk.Scrollbar(table,orient='vertical',command=self.tree.yview);xs=ttk.Scrollbar(table,orient='horizontal',command=self.tree.xview);self.tree.configure(yscrollcommand=ys.set,xscrollcommand=xs.set);ys.pack(side='right',fill='y');xs.pack(side='bottom',fill='x');self.tree.pack(fill='both',expand=True)
  self.fig=Figure(figsize=(8,5));self.ax=self.fig.add_subplot();self.chart=FigureCanvasTkAgg(self.fig,plot);NavigationToolbar2Tk(self.chart,plot);self.chart.get_tk_widget().pack(fill='both',expand=True);add_jpg_button(self.chart)
 def run(self):
  if self.job is not None and not self.job.done():return
  if self.owner.result is None:messagebox.showinfo(local_text('提示 / Notice'),local_text('请先在主窗口计算工况。 Please solve a case first.'),parent=self);return
  try:
   end=float(self.end.get());n=int(self.count.get());zero=float(self.zero.get());tol=float(self.tolerance.get())
   if not np.isfinite([end,zero,tol]).all() or end<=0 or not 2<=n<=201 or zero<0 or tol<0:raise ValueError('检查时间、点数（2–201）和容限。 Check ranges.')
   times=np.linspace(0,end,n);m=self.owner.result;task=TASKS.index(self.task.get());ref=self.ref.get();data=None
   if task==4:
    if hasattr(self,'imported_data') and self.imported_data is not None:data=self.imported_data
    else:
     path=filedialog.askopenfilename(parent=self,filetypes=[('Monitoring CSV','*.csv')])
     if not path:return
     with open(path,encoding='utf-8-sig') as f:
      rows=list(csv.DictReader(f));data=[[float(r[k]) for k in ['time_day','angle_deg','measured_change_mm']] for r in rows]
   self.event=threading.Event();self.report=None;self.runbutton.state(['disabled']);self.bar.start();self.status.set('正在后台计算，可取消。 Computing in background; cancellation available between steps.')
   observation=getattr(self,'observation_type','radial')
   def work():
    if task==0:r=response(m,times,cancel=self.event)
    elif task==1:r=hydrostatic(m,times,ref,cancel=self.event)
    elif task==2:r=diagnostics(m,times,cancel=self.event)
    elif task==3:r=monitoring(m,times,cancel=self.event)
    else:r=invert(m,data,zero,cancel=self.event,observation_type=observation)
    r['notes']=['采样极值与净空几何指标；非安全判定。','等压参考定义已保存；负误差表示等压低估。','含严格界面采样；通过采样不代表连续路径有效。','仅对两项黏度采用等噪声假设的候选监测建议。','仅反演两项黏度；其他参数固定，无置信区间，不自动覆盖材料参数。'][task]+'\n'+r['notes']
    if task==2:r['failed_sample_count']=sum(not row[-1] for row in r['rows'])
    r.update(software='TJ-TAS',version='1.0.0',model_parameters=parameters(m),task=TASKS[task])
    if task==1:r['tolerance_percent']=tol;r['within_tolerance']=[None if row[-1] is None else abs(row[-1])<=tol for row in r['rows']]
    return r
   self.job=self.owner.pool.submit(work);self.after(150,self.poll)
  except Exception as e:messagebox.showerror(local_text('输入错误 / Input'),local_text(str(e)),parent=self)
 def poll(self):
  if not self.winfo_exists():return
  if not self.job.done():self.after(150,self.poll);return
  self.bar.stop();self.runbutton.state(['!disabled'])
  try:
   r=self.job.result()
   if self.event.is_set():raise InterruptedError('Cancelled')
   self.report=r;cols=r['columns'];self.tree.delete(*self.tree.get_children());self.tree.configure(columns=cols)
   for c in cols:self.tree.heading(c,text=HEADERS.get(c,c));self.tree.column(c,width=190,stretch=False)
   for row in r['rows']:self.tree.insert('', 'end',values=['—' if v is None else f'{v:.7g}' if isinstance(v,(float,np.floating)) else str(v) for v in row])
   self.notes.delete('1.0','end');self.notes.insert('end',('警告：存在未通过的适用性样本。 Warning: failed admissibility samples.\n' if r.get('failed_sample_count',0)>0 else '')+r['notes']);self.status.set('分析完成 / Completed. '+json.dumps({k:v for k,v in r.items() if k in ['estimated_etaM_MPa_day','estimated_etaK_MPa_day','RMSE_mm','condition_number','jacobian_rank','jacobian_condition','reference_pressure_MPa','failed_sample_count']},ensure_ascii=False))
   self.fig.clear();self.ax=self.fig.add_subplot();a=np.array(r['rows'],dtype=float)
   if 'convergence_mm' in r:
    mesh=self.ax.pcolormesh(r['angles_deg'],a[:,0],r['convergence_mm'],shading='auto',cmap='viridis');self.fig.colorbar(mesh,ax=self.ax,label='向内径向收敛 / mm');self.ax.set(xlabel='方位角 / degrees',ylabel='时间 / days')
   elif 'signed_error_percent' in cols:self.ax.plot(a[:,0],a[:,-1]);self.ax.axhline(0,color='k',lw=.6);self.ax.set(xlabel='时间 / days',ylabel='等压近似带符号误差 / %')
   elif 'plastic_multiplier' in cols:self.ax.scatter(a[:,1],a[:,3],c=a[:,0],s=8);self.ax.axhline(0,color='red');self.ax.set(xlabel='方位角 / degrees',ylabel='塑性乘子 / Plastic multiplier')
   elif 'observed_inward_change_mm' in cols:self.ax.scatter(a[:,0],a[:,2],label='Observed');self.ax.scatter(a[:,0],a[:,3],marker='x',label='Fitted');self.ax.legend();self.ax.set(xlabel='时间 / days',ylabel='监测后向内位移变化 / mm')
   else:self.ax.scatter(a[:,1],a[:,0]);self.ax.set(xlabel='建议监测方位 / degrees',ylabel='建议采样时刻 / days')
   layout_figure(self.fig);self.chart.draw_idle()
  except InterruptedError:self.status.set('已取消；未发布部分结果。 Cancelled; partial results discarded.')
  except Exception as e:self.status.set('计算失败 / Failed');messagebox.showerror(local_text('Analysis'),local_text(str(e)),parent=self)
 def cancel(self):
  if hasattr(self,'event'):self.event.set();self.status.set('正在取消；优化器将在当前步骤结束后退出。 Cancelling after current solver step.')
 def close(self):self.cancel();self.destroy()
 def export(self):
  if self.report is None:return
  path=filedialog.asksaveasfilename(parent=self,defaultextension='.csv')
  if path:
   with open(path,'w',newline='',encoding='utf-8-sig') as f:w=csv.writer(f);w.writerow([HEADERS.get(c,c) for c in self.report['columns']]);w.writerows(self.report['rows'])
 def save(self):
  if self.report is None:return
  path=filedialog.asksaveasfilename(parent=self,defaultextension='.json')
  if path:Path(path).write_text(json.dumps(self.report,ensure_ascii=False,indent=2),encoding='utf-8')
HEADERS={'angle_A_deg':'端点A角度 / degrees','angle_B_deg':'端点B角度 / degrees','time_day':'时间 / days','max_inward_radial_mm':'最大径向收敛 / mm','maximum_direction_deg':'最大收敛方位 / degrees','max_displacement_magnitude_mm':'最大位移模量 / mm','max_diameter_shortening_mm':'最大对径测线缩短 / mm','sampled_void_area_loss_percent':'采样净空面积损失 / %','nonhydro_max_convergence_mm':'非静水最大收敛 / mm','hydro_max_convergence_mm':'等压最大收敛 / mm','hydro_minus_nonhydro_mm':'等压减非静水 / mm','signed_error_percent':'带符号近似误差 / %','angle_deg':'方位角 / degrees','wall_angle_deg':'洞壁监测方位 / degrees','normalized_plastic_depth':'塑性层归一化径向位置','plastic_multiplier':'塑性乘子','plastic_multiplier_rate_per_day':'塑性乘子增长率 / day','principal_order_margin_MPa':'主应力排序余量 / MPa','interface_kernel_jump':'界面位移核不匹配','sample_checks_pass':'采样条件是否通过','sensitivity_log_Maxwell_viscosity_mm':'Maxwell黏度对数敏感度 / mm','sensitivity_log_Kelvin_viscosity_mm':'Kelvin黏度对数敏感度 / mm','observed_inward_change_mm':'实测向内位移变化 / mm','fitted_inward_change_mm':'拟合向内位移变化 / mm','residual_mm':'拟合减实测 / mm'}
class ResearchApp(BilingualApp):
 def __init__(self):
  super().__init__();self.root.title('TJ-TAS | Version 1.0');bar=ttk.Frame(self.root);bar.pack(side='top',before=self.root.winfo_children()[0],fill='x');ttk.Button(bar,text='工程分析工作台 / Engineering Workbench',command=self.open_workbench).pack(side='left',padx=12,pady=6)
 def open_workbench(self):
  if hasattr(self,'workbench') and self.workbench.winfo_exists():self.workbench.lift();return
  self.workbench=Workbench(self)
if __name__=='__main__':ResearchApp().root.mainloop()
