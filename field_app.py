"""Field-oriented inversion: measurement diagram, Excel mapping and reference checks."""
import math
import tkinter as tk
from locale_text import text as local_text
from tkinter import ttk,filedialog,messagebox
from simple_app import SimpleApp,InversionGuide
from table_import import load_tables,convert_rows

MODES={'洞壁单点径向位移 / Single-point radial':'radial','水平测线收敛 / Horizontal convergence':'horizontal','竖直测线收敛 / Vertical convergence':'vertical','拱顶90°—左边墙180°斜测线收敛 / Crown-to-left-wall convergence':'diagonal_90_180'}
class FieldGuide(InversionGuide):
 def __init__(self,owner):
  super().__init__(owner)
  for w in list(self.body.winfo_children()):
   if isinstance(w,ttk.LabelFrame):w.destroy()
  self.title('现场监测数据反演 / Field monitoring calibration')
  frame=ttk.LabelFrame(self.body,text='先说明测量方式，再导入自己的表格 / Measurement and data',padding=10);frame.pack(side='top',before=self.body.winfo_children()[0],fill='x')
  self.mode=tk.StringVar(value=next(iter(MODES)));self.observation_type='radial'
  ttk.Label(frame,text='① 现场测的是什么？ / Measurement type').grid(row=0,column=0,sticky='w');box=ttk.Combobox(frame,textvariable=self.mode,values=list(MODES),state='readonly',width=54);box.grid(row=1,column=0,sticky='w');box.bind('<<ComboboxSelected>>',self.measurement_changed)
  self.diagram=tk.Canvas(frame,width=300,height=185,bg='white',highlightthickness=0);self.diagram.grid(row=0,column=2,rowspan=6,padx=20)
  self.fixed_angle=tk.StringVar(value='90');ttk.Label(frame,text='单点角度：0°右边墙，90°拱顶，180°左边墙，270°仰拱').grid(row=2,column=0,sticky='w');self.angle_entry=ttk.Entry(frame,textvariable=self.fixed_angle,width=12);self.angle_entry.grid(row=3,column=0,sticky='w')
  ttk.Label(frame,text='② 首次读数距开挖多少天？ / First reading after excavation (days)').grid(row=4,column=0,sticky='w');ttk.Entry(frame,textvariable=self.zero,width=12).grid(row=5,column=0,sticky='w')
  ttk.Button(frame,style='Primary.TButton',text='③ 导入 Excel / CSV 并匹配列',command=self.import_csv).grid(row=6,column=0,sticky='w',pady=6);ttk.Button(frame,text='下载空白 Excel 模板',command=self.template).grid(row=6,column=1,padx=8)
  ttk.Checkbutton(frame,text='确认：预览数据的单位、正方向和首次监测时间正确，且与开挖扰动参考态一致。',variable=self.confirm).grid(row=7,column=0,columnspan=3,sticky='w')
  self.runbutton.configure(text='④ 校准两项黏度 / Calibrate');self.draw_diagram()
  self.notes.delete('1.0','end');self.notes.insert('end','测线模式直接使用两端点距离缩短，不需要手动除以2。\n只校准Maxwell、Kelvin两项黏度，其余参数由主窗口提供；拟合后不自动改写材料参数。\n有支护、背景变形或监测基准不匹配的数据不能直接套用当前无支护模型。')
 def measurement_changed(self,event=None):
  self.observation_type=MODES[self.mode.get()];self.imported_data=None;self.report=None;self.confirm.set(False);self.angle_entry.configure(state='normal' if self.observation_type=='radial' else 'disabled');self.draw_diagram();self.status.set('测量方式已改变，请重新导入数据。')
 def draw_diagram(self):
  c=self.diagram;c.delete('all');c.create_oval(70,15,230,175,outline='#263548',width=2);kind=self.observation_type
  if kind=='horizontal':points=(70,95,230,95);label='水平两端点间距离缩短'
  elif kind=='vertical':points=(150,15,150,175);label='拱顶—仰拱间距离缩短'
  else:points=(150,15,150,65);label='单点径向向内位移（示意拱顶）'
  c.create_line(*points,fill='#0072B2',width=3,arrow='last' if kind=='radial' else 'both');c.create_text(150,185,text=label,anchor='s');c.create_text(150,100,text='隧道截面',fill='#657388')
 def template(self):
  path=filedialog.asksaveasfilename(parent=self,defaultextension='.xlsx',initialfile='现场监测数据模板.xlsx')
  if path:
   from openpyxl import Workbook
   b=Workbook();w=b.active;w.title='监测数据';w.append(['距开挖时间（天）','测点角度（度）','位移或测线收敛变化（mm）']);w.column_dimensions['A'].width=25;w.column_dimensions['B'].width=25;w.column_dimensions['C'].width=38
   n=b.create_sheet('填写说明');[n.append([v]) for v in ['仅在监测数据页填写实测记录，首行为表头。','位移/收敛为相对首次监测读数的变化。至少4条，覆盖至少3个时刻。','单点模式角度从水平正方向逆时针计；测线模式不需要角度。','默认天、mm、向内位移或测线缩短为正。','软件导入时允许选择其他数据列、单位和时间起点。']];n.column_dimensions['A'].width=100;b.save(path)
 def import_csv(self):
  path=filedialog.askopenfilename(parent=self,filetypes=[('Excel / CSV','*.xlsx *.csv')])
  if not path:return
  self.imported_data=None;self.report=None;self.confirm.set(False)
  try:
   zero=float(self.zero.get())
   if not math.isfinite(zero) or zero<0:raise ValueError('首次监测时间不能为负。')
   tables=load_tables(path);dialog=MappingDialog(self,tables,zero,self.observation_type,float(self.fixed_angle.get()));self.wait_window(dialog)
   if dialog.result is None:return
   self.imported_data=dialog.result;self.report=None;self.confirm.set(False);self.tree.delete(*self.tree.get_children());self.tree.configure(columns=['t','a','v'])
   labels=['距开挖时间 / 天','单点角度 / 度' if self.observation_type=='radial' else '测线方向 / 度','向内位移变化 / mm' if self.observation_type=='radial' else '测线收敛变化 / mm']
   for k,label in zip(['t','a','v'],labels):self.tree.heading(k,text=('端点A角度 / 度（B固定180°）' if k=='a' and self.observation_type=='diagonal_90_180' else label));self.tree.column(k,width=250)
   for row in self.imported_data:self.tree.insert('','end',values=row)
   self.status.set(f'已检查并导入 {len(self.imported_data)} 条记录，已按时间排序。请核对预览并勾选确认。')
  except Exception as e:messagebox.showerror(local_text('导入检查'),local_text(str(e)),parent=self)

 def poll(self):
  super().poll()
  if self.report is not None and self.report.get('observation_type')!='radial':
   if self.report.get('observation_type')=='diagonal_90_180':
    self.tree.heading('angle_A_deg',text='端点A角度 / degrees');self.tree.heading('angle_B_deg',text='端点B角度 / degrees')
   self.tree.heading('observed_inward_change_mm',text='实测测线收敛变化 / mm');self.tree.heading('fitted_inward_change_mm',text='拟合测线收敛变化 / mm');self.ax.set_ylabel('监测后测线收敛变化 / mm');self.chart.draw_idle()

class MappingDialog(tk.Toplevel):
 def __init__(self,parent,tables,zero,mode,angle):
  super().__init__(parent);self.title('选择工作表和对应数据列 / Match columns');self.geometry('790x600');self.result=None;self.tables=tables;self.zero=zero;self.mode=mode;self.angle=angle
  self.sheet=tk.StringVar(value=next(iter(tables)));ttk.Label(self,text='选择工作表（第一行应为列名）').pack(pady=8);s=ttk.Combobox(self,textvariable=self.sheet,values=list(tables),state='readonly',width=55);s.pack();s.bind('<<ComboboxSelected>>',self.refresh)
  self.maps=[]
  for label in ['时间对应哪一列？','位移 / 测线收敛对应哪一列？','单点角度列（测线模式忽略；也可使用主向导指定角度）']:
   ttk.Label(self,text=label).pack(pady=4);v=tk.StringVar();c=ttk.Combobox(self,textvariable=v,state='readonly',width=65);c.pack();self.maps.append((v,c))
  self.timebase=tk.StringVar(value='距开挖时间');self.tunit=tk.StringVar(value='天');self.vunit=tk.StringVar(value='毫米');self.sign=tk.StringVar(value='向内 / 收敛为正')
  for label,var,values in [('时间从什么时候算起？',self.timebase,['距开挖时间','距首次监测时间']),('时间单位',self.tunit,['天','秒']),('位移单位',self.vunit,['毫米','米']),('正负号含义',self.sign,['向内 / 收敛为正','向外 / 测线伸长为正'])]:
   row=ttk.Frame(self);row.pack(fill='x',padx=40,pady=4);ttk.Label(row,text=label,width=30).pack(side='left');ttk.Combobox(row,textvariable=var,values=values,state='readonly',width=30).pack(side='left')
  ttk.Button(self,text='检查数据并预览 / Validate and preview',command=self.accept).pack(pady=12);self.refresh();self.transient(parent);self.grab_set()
 def refresh(self,event=None):
  rows=self.tables[self.sheet.get()]
  if not rows:headers=[]
  else:headers=[f'{i+1}. {v if v is not None else "未命名列"}' for i,v in enumerate(rows[0])]
  for i,(v,c) in enumerate(self.maps):
   values=headers if i<2 else ['使用指定角度']+headers;c.configure(values=values)
   default=0 if i==0 else min(2,len(headers)-1) if i==1 else 0;v.set(values[default] if values else '')
  if self.mode!='radial':self.maps[2][1].configure(state='disabled')
 def accept(self):
  try:
   indices=[]
   for v,c in self.maps:indices.append(None if v.get()=='使用指定角度' else int(v.get().split('.')[0])-1)
   if indices[0]==indices[1]:raise ValueError('时间列和位移列不能相同。')
   self.result=convert_rows(self.tables[self.sheet.get()],indices[0],indices[1],indices[2] if self.mode=='radial' else None,fixed_angle=self.angle if self.mode=='radial' else 0 if self.mode=='horizontal' else 90,time_unit=self.tunit.get(),value_unit=self.vunit.get(),positive=self.sign.get(),reference=self.zero,relative_time=self.timebase.get()=='距首次监测时间');self.destroy()
  except Exception as e:messagebox.showerror(local_text('请修正数据'),local_text(str(e)),parent=self)

class FieldApp(SimpleApp):
 def __init__(self):
  super().__init__()
  for frame in self.root.winfo_children():
   if isinstance(frame,ttk.Frame):
    for child in list(frame.winfo_children()):
     if isinstance(child,ttk.Button) and 'Engineering checks' in str(child.cget('text')):child.destroy()
 def open_inversion(self):
  if hasattr(self,'guide') and self.guide.winfo_exists():self.guide.lift();return
  self.guide=FieldGuide(self)
if __name__=='__main__':FieldApp().root.mainloop()
