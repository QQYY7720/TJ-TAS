"""Simplified engineering entry points and guided monitoring inversion."""
import csv
import tkinter as tk
from locale_text import text as local_text
from tkinter import ttk,filedialog,messagebox
import numpy as np
from research_app import ResearchApp,Workbench,TASKS
from terminology import CHOICES
import i18n

REMOVED={'Normalized plastic radius','Deformed wall','Plastic radius vs theta'}

def read_monitoring(path,time_unit='days',displacement_unit='mm',direction='inward'):
 aliases=[['time_day','时间_天','时间'],['angle_deg','测点角度_度','角度'],['measured_change_mm','向内位移变化_mm','位移变化']]
 with open(path,encoding='utf-8-sig') as f:
  reader=csv.DictReader(f);headers=reader.fieldnames or [];keys=[]
  for names in aliases:
   key=next((n for n in names if n in headers),None)
   if key is None:raise ValueError('缺少列：'+names[1]+'。请使用模板。 Missing column; use the template.')
   keys.append(key)
  data=[]
  for line,row in enumerate(reader,2):
   if not any((v or '').strip() for v in row.values()):continue
   try:data.append([float(row[k]) for k in keys])
   except (TypeError,ValueError):raise ValueError(f'第{line}行不是有效数值 / Invalid numeric row {line}')
 a=np.array(data,float)
 if a.ndim!=2 or a.shape[1]!=3 or len(a)<4 or not np.isfinite(a).all():raise ValueError('至少需要4行有效数据 / At least four finite rows required')
 if time_unit=='seconds':a[:,0]/=86400
 if displacement_unit=='m':a[:,2]*=1000
 if direction=='outward':a[:,2]*=-1
 if min(a[:,0])<0:raise ValueError('时间不能为负 / Negative time')
 return a.tolist()

class InversionGuide(Workbench):
 def __init__(self,owner):
  super().__init__(owner);self.title('监测数据反演向导 / Monitoring inversion guide');self.task.set(TASKS[4]);self.imported_data=None
  old=next(w for w in self.body.winfo_children() if isinstance(w,ttk.Frame));old.destroy()
  guide=ttk.LabelFrame(self.body,text='按顺序完成四步 / Four steps',padding=12);guide.pack(side='top',before=self.body.winfo_children()[0],fill='x')
  ttk.Label(guide,text='① 下载空白模板，填写监测数据；至少4条。时间从开挖时刻计，角度从水平正方向逆时针计。',wraplength=1100).grid(row=0,column=0,columnspan=4,sticky='w')
  ttk.Button(guide,text='下载数据模板 / Save template',command=self.template).grid(row=1,column=0,pady=5,sticky='w')
  ttk.Button(guide,text='② 导入监测 CSV / Import',command=self.import_csv).grid(row=1,column=1,sticky='w')
  self.timeunit=tk.StringVar(value='days');self.unit=tk.StringVar(value='mm');self.direction=tk.StringVar(value='inward')
  for col,(label,var,values) in enumerate([('文件时间单位 / Time unit',self.timeunit,['days','seconds']),('文件位移单位 / Displacement unit',self.unit,['mm','m']),('文件位移正方向 / Positive direction',self.direction,['inward','outward'])]):
   ttk.Label(guide,text=label).grid(row=2,column=col,sticky='w');cb=ttk.Combobox(guide,textvariable=var,values=values,state='readonly',width=20);cb.grid(row=3,column=col,padx=5,sticky='w');cb.bind('<<ComboboxSelected>>',self.invalidate)
  ttk.Label(guide,text='③ 首次监测距开挖时间 / Monitoring zero (days)').grid(row=4,column=0,columnspan=2,sticky='w',pady=5);ttk.Entry(guide,textvariable=self.zero,width=12).grid(row=4,column=2,sticky='w')
  self.confirm=tk.BooleanVar(value=False);ttk.Checkbutton(guide,text='确认：数据为洞壁单点径向开挖扰动位移相对首次监测的变化，不是两点收敛量或含背景总位移。',variable=self.confirm).grid(row=5,column=0,columnspan=4,sticky='w')
  self.runbutton.configure(text='④ 开始反演 / Fit viscosities',command=self.run)
  self.notes.delete('1.0','end');self.notes.insert('end','只识别 Maxwell、Kelvin 两项黏度；其余材料参数沿用主窗口。\n先选择文件单位和正方向，再导入。inward=向内为正；outward=向外为正。模板默认天、mm、向内为正。\n若现场记录为两点收敛或含背景总位移，请先转换，不能直接导入。')
 def invalidate(self,event=None):
  self.imported_data=None;self.confirm.set(False);self.status.set('单位或方向已改变，请重新导入数据。 Units changed; reimport required.')
 def template(self):
  path=filedialog.asksaveasfilename(parent=self,defaultextension='.csv',initialfile='监测数据模板.csv')
  if path:
   with open(path,'w',newline='',encoding='utf-8-sig') as f:csv.writer(f).writerow(['时间_天','测点角度_度','向内位移变化_mm'])
   messagebox.showinfo(local_text('模板说明'),local_text('请在表头下填写至少4行实测数据。\n时间为距开挖的天数；角度单位度；位移为自首次监测起的单点径向向内变化，单位mm。\n模板不包含虚构数据。'),parent=self)
 def import_csv(self):
  path=filedialog.askopenfilename(parent=self,filetypes=[('CSV','*.csv')])
  if not path:return
  try:
   self.report=None;self.imported_data=read_monitoring(path,self.timeunit.get(),self.unit.get(),self.direction.get());self.confirm.set(False)
   self.tree.delete(*self.tree.get_children());cols=['time_day','angle_deg','measured_change_mm'];self.tree.configure(columns=cols)
   for k,label in zip(cols,['距开挖时间 / 天','测点极角 / 度','向内位移变化 / mm']):self.tree.heading(k,text=label);self.tree.column(k,width=220)
   for row in self.imported_data:self.tree.insert('','end',values=row)
   self.status.set(f'已导入{len(self.imported_data)}条，单位已统一为天和mm。请核对表格、监测零点，并勾选确认。')
  except Exception as e:self.imported_data=None;messagebox.showerror(local_text('导入检查'),local_text(str(e)),parent=self)
 def run(self):
  if self.imported_data is None:messagebox.showinfo(local_text('下一步'),local_text('请先导入监测数据。'),parent=self);return
  if not self.confirm.get():messagebox.showinfo(local_text('下一步'),local_text('请先核对并确认位移参考态。'),parent=self);return
  try:zero=float(self.zero.get())
  except ValueError:messagebox.showerror(local_text('时间错误'),local_text('首次监测时间需填写数字。'),parent=self);return
  if min(row[0] for row in self.imported_data)<zero:messagebox.showerror(local_text('时间错误'),local_text('数据时刻不能早于首次监测时间。'),parent=self);return
  super().run()
 def poll(self):
  super().poll()
  if self.report is not None:
   r=self.report;condition=r['jacobian_condition'];quality='参数区分能力较弱，需增加监测时段或测点。' if r['jacobian_rank']<2 or condition>1e6 else '已完成拟合；仍需用独立监测数据检验。'
   self.status.set(f"Maxwell黏度：{r['estimated_etaM_MPa_day']:.6g} MPa·天；Kelvin黏度：{r['estimated_etaK_MPa_day']:.6g} MPa·天；拟合均方根误差：{r['RMSE_mm']:.4g} mm。{quality}")

class SimpleChecks(Workbench):
 def __init__(self,owner):
  super().__init__(owner)
  self.control=next(w for w in self.body.winfo_children() if isinstance(w,ttk.Frame))
  self.selector=next(w for w in self.control.winfo_children() if isinstance(w,ttk.Combobox))
  self.selector.configure(values=[TASKS[0],TASKS[1],TASKS[2]])
  self.selector.bind('<<ComboboxSelected>>',self.adapt)
  self.adapt()
 def adapt(self,event=None):
  hydro=self.task.get()==TASKS[1]
  for w in self.control.winfo_children():
   if not hasattr(w,'_saved_grid'):w._saved_grid=w.grid_info()
   info=w._saved_grid
   if not info:continue
   row=int(info['row']);col=int(info['column'])
   hide=(row in [1,2] and col==2) or (not hydro and ((row in [1,2] and col==3) or row==3))
   if hide:w.grid_remove()
   else:w.grid()
  self.notes.delete('1.0','end');self.notes.insert('end','收敛与净空：查看变形大小、方位和净空损失。等压对比：判断等压简化的偏差。适用性诊断仅供研究核查。')

class SimpleApp(ResearchApp):
 def __init__(self):
  super().__init__();self.root.title('TJ-TAS | 监测反演与工程应用')
  # Remove superseded research launcher; retain analyses under a secondary menu.
  for frame in list(self.root.winfo_children()):
   if isinstance(frame,ttk.Frame):
    for child in list(frame.winfo_children()):
     if isinstance(child,ttk.Button) and 'Engineering Workbench' in str(child.cget('text')):child.destroy()
  bar=ttk.Frame(self.root);bar.pack(side='top',before=self.root.winfo_children()[0],fill='x')
  ttk.Button(bar,text='监测数据反演 / Guided inversion',command=self.open_inversion).pack(side='left',padx=10,pady=6)
  ttk.Button(bar,text='收敛与等压对比 / Engineering checks',command=self.open_workbench).pack(side='left',padx=8)
  self.filter_choices()
 def filter_choices(self):self.result_box.configure(values=[i18n.tr(v) for k,v in CHOICES.items() if k not in REMOVED])
 def switch_language(self,event=None):super().switch_language(event);self.filter_choices()
 def open_inversion(self):
  if hasattr(self,'guide') and self.guide.winfo_exists():self.guide.lift();return
  self.guide=InversionGuide(self)
 def open_workbench(self):
  if hasattr(self,'workbench') and self.workbench.winfo_exists():self.workbench.lift();return
  self.workbench=SimpleChecks(self)
  def find(w):
   for c in w.winfo_children():
    if isinstance(c,ttk.Combobox) and c.cget('textvariable')==str(self.workbench.task):c.configure(values=[TASKS[0],TASKS[1],TASKS[2]])
    find(c)
  find(self.workbench);self.workbench.title('收敛与等压对比（诊断供研究使用）')
if __name__=='__main__':SimpleApp().root.mainloop()
