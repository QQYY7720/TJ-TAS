from ui_fonts import font_family
from plot_layout import layout_figure
"""Modular INPUT / OUTPUT layout and explicit field observation definitions."""
import math,re
import tkinter as tk
from tkinter import ttk, messagebox
from locale_text import text as local_text
from matplotlib import rcParams
from matplotlib.text import Text
from field_app import FieldApp,FieldGuide
from terminology import PARAMETERS
import i18n

i18n.PAIRS.update({'INPUT  输入参数':'INPUT  Model parameters','OUTPUT  可查看结果：位移曲线、应力曲线、二维云图、塑性区边界':'OUTPUT  Displacement and stress curves, field contours, plastic boundary','依次设置各组参数，再统一求解同一工况。\n各组共同作用，不能作为独立力学问题分别计算。':'Configure parameter groups, then solve the coupled case.\nGroups are not independent mechanical problems.'})
EXTRA={'监测后测线收敛变化 / mm':'Measured chord convergence change / mm','监测后向内位移变化 / mm':'Radial displacement change / mm','方位角 / degrees':'Polar angle / degrees','时间 / days':'Time / days'}
def publication_font(fig):
 old=i18n.LANGUAGE;i18n.LANGUAGE='en'
 try:
  for text in fig.findobj(Text):
   value=text.get_text()
   for a,b in EXTRA.items():value=value.replace(a,b)
   text.set_text(i18n.tr(value));text.set_fontfamily('Segoe UI')
 finally:i18n.LANGUAGE=old

class ClearGuide(FieldGuide):
 def __init__(self,owner):
  super().__init__(owner)
  frame=next(w for w in self.body.winfo_children() if isinstance(w,ttk.LabelFrame))
  ttk.Label(frame,text='INPUT：时间 + 洞壁测点角度 + 实测位移/测线收敛；OUTPUT：Maxwell 黏度、Kelvin 黏度及拟合误差。',wraplength=1100,foreground='#17496e').grid(row=8,column=0,columnspan=3,sticky='w',pady=8)
  self.fixed_angle.trace_add('write',lambda *_:self.draw_diagram());self.draw_diagram()
  self.notes.delete('1.0','end');self.notes.insert('end','反演的不是测点角度或塑性半径：测点位置由您指定，软件用实测位移随时间的变化校准两项黏度。\n图示为隧道横截面洞壁测点，所有点距中心等于洞半径。0°右边墙、90°拱顶、180°左边墙、270°仰拱。\n本模型不包含洞口自由面或掌子面三维效应；实际洞口附近的观测不能直接视为本平面应变模型。')
 def draw_diagram(self):
  if not hasattr(self,'diagram'):return
  c=self.diagram;c.configure(width=420,height=310);c.delete('all');cx,cy,r=210,130,90;c.create_oval(cx-r,cy-r,cx+r,cy+r,outline='#263548',width=2)
  for a,label in [(0,'0° 右边墙'),(90,'90° 拱顶'),(180,'180° 左边墙'),(270,'270° 仰拱')]:
   t=math.radians(a);x=cx+(r+30)*math.cos(t);y=cy-(r+30)*math.sin(t);c.create_text(x,y,text=label,font=(font_family(),9))
  if self.observation_type=='radial':
   try:angle=float(self.fixed_angle.get())
   except (ValueError,AttributeError):angle=90
   t=math.radians(angle);x=cx+r*math.cos(t);y=cy-r*math.sin(t);c.create_line(cx,cy,x,y,dash=(3,3),fill='#95a1ac');c.create_oval(x-4,y-4,x+4,y+4,fill='#0072B2',outline='');c.create_line(x,y,cx+.72*r*math.cos(t),cy-.72*r*math.sin(t),arrow='last',fill='#0072B2',width=2);c.create_text(cx,288,text=f'指定洞壁测点：{angle:g}°；箭头为向内位移',font=(font_family(),9))
  elif self.observation_type=='diagonal_90_180':
   c.create_line(cx,cy-r,cx-r,cy,fill='#0072B2',width=3,arrow='both');c.create_oval(cx-4,cy-r-4,cx+4,cy-r+4,fill='#0072B2');c.create_oval(cx-r-4,cy-4,cx-r+4,cy+4,fill='#0072B2');c.create_text(cx,288,text='拱顶90°—左边墙180°：两点间距离缩短',font=(font_family(),9))
  else:
   t=0 if self.observation_type=='horizontal' else math.pi/2;dx=r*math.cos(t);dy=r*math.sin(t);c.create_line(cx-dx,cy+dy,cx+dx,cy-dy,fill='#0072B2',width=2,arrow='both');c.create_text(cx,288,text='两端洞壁测点间的距离缩短',font=(font_family(),9))
 def poll(self):
  super().poll()
  if self.report is not None:layout_figure(self.fig);self.chart.draw_idle()

class ModularApp(FieldApp):
 def __init__(self):
  self.publication_english=False
  rcParams['font.family']=font_family()
  super().__init__();self.root.title('TJ-TAS | Version 1.0');self.root.geometry('1520x960')
  left=self.button.master
  for child in list(left.winfo_children()):child.destroy()
  left.configure(padding=12)
  ttk.Label(left,text='输入参数',style='Section.TLabel').pack(anchor='w',pady=(0,6))
  ttk.Label(left,text='选择类别编辑参数。',wraplength=285).pack(anchor='w',pady=5)
  self.parameter_groups = (
   ('地应力', ('px', 'py')),
   ('黏弹性', ('GM', 'GK', 'etaM', 'etaK', 'K')),
   ('塑性', ('cohesion', 'phi', 'psi')),
   ('几何', ('a', 'r', 'theta', 'rmax')),
   ('时间', ('time', 'tmax')),
  )
  categories=ttk.Frame(left)
  categories.pack(fill='x')
  categories.columnconfigure((0,1), weight=1, uniform='buttons')
  for index,(title, keys) in enumerate(self.parameter_groups):
   ttk.Button(categories, width=1, text=title, style='Category.TButton', command=lambda t=title, k=keys: self.edit_parameters(t, k)).grid(row=index//2,column=index%2,columnspan=2 if index==4 else 1,sticky='ew',padx=2,pady=2)
  self.button=ttk.Button(left,style='Primary.TButton',text='计算当前工况 / Solve current case',command=self.calculate);self.button.pack(fill='x',pady=(12,8));ttk.Separator(left).pack(fill='x',pady=(0,8))
  actions=ttk.Frame(left)
  actions.pack(fill='x')
  actions.columnconfigure((0,1),weight=1,uniform='actions')
  for index,(label,fn) in enumerate([('保存参数 / Save inputs',self.save_project),('读取参数 / Load inputs',self.load_project),('导出曲线 CSV / Export CSV',self.export),('导出 Excel / Export Excel',self.excel),('导出图形 / Export figure',self.image)]):
   ttk.Button(actions,width=1,text=label,command=fn).grid(row=index//2,column=index%2,columnspan=2 if index==4 else 1,sticky='ew',padx=2,pady=2)
  ttk.Label(left,text='结果显示时刻 / Display time (days)').pack(anchor='w',pady=(8,0));ttk.Scale(left,from_=0,to=100,variable=self.scale,command=self.slide).pack(fill='x')
  ttk.Label(left,textvariable=self.status,wraplength=270).pack(fill='x',pady=3);ttk.Label(left,textvariable=self.info,wraplength=420).pack(fill='x',pady=5)
  right=self.result_box.master;header=ttk.Label(right,text='正演结果',style='Section.TLabel');header.pack(side='top',before=self.result_box,anchor='w',pady=8)
  banner=ttk.Frame(self.root,padding=(12,6));banner.pack(side='top',before=self.root.winfo_children()[0],fill='x')
  ttk.Label(banner,text='TJ-TAS',font=('Segoe UI',19,'bold')).pack(anchor='w')
  ttk.Label(banner,text='Tongji Tunnel Analytical Solver').pack(anchor='w')
  ttk.Label(banner,text='同济隧道解析求解软件').pack(anchor='w')
  ttk.Label(banner,text='© 2026 · Version 1.0.0').pack(anchor='w')
  self._widget_original={};self._capture(self.root);self.filter_choices()
 def edit_parameters(self, title, keys):
  chinese = i18n.LANGUAGE == 'zh'
  dialog = tk.Toplevel(self.root)
  dialog.title(local_text(title))
  dialog.transient(self.root)
  form = ttk.Frame(dialog, padding=16)
  form.pack(fill='both', expand=True)
  form.columnconfigure(0, weight=1)
  fields = {}
  drafts = {}
  wrap = max(220, min(450, dialog.winfo_screenwidth() - 260))
  for row, key in enumerate(keys):
   ttk.Label(form, text=local_text(PARAMETERS[key]), wraplength=wrap, justify='left').grid(
    row=row, column=0, sticky='w', padx=(0, 16), pady=7)
   drafts[key] = tk.StringVar(master=dialog, value=self.entries[key].get())
   fields[key] = ttk.Entry(form, textvariable=drafts[key], width=17)
   fields[key].grid(row=row, column=1, sticky='ew', pady=7)

  def confirm(event=None):
   values = {key: draft.get().strip() for key, draft in drafts.items()}
   for key, value in values.items():
    try:
     valid = math.isfinite(float(value))
    except ValueError:
     valid = False
    if not valid:
     label = local_text(PARAMETERS[key])
     message = f'请输入有效数值。\n{label}' if chinese else f'Enter a valid number.\n{label}'
     messagebox.showerror(dialog.title(), message, parent=dialog)
     fields[key].focus_set()
     fields[key].selection_range(0, 'end')
     return
   for key, value in values.items():
    self.entries[key].set(value)
   dialog.destroy()

  buttons = ttk.Frame(form)
  buttons.grid(row=len(keys), column=0, columnspan=2, sticky='e', pady=(12, 0))
  ttk.Button(buttons, text='取消' if chinese else 'Cancel', command=dialog.destroy).pack(side='left', padx=(0, 8))
  ttk.Button(buttons, text='确定' if chinese else 'OK', style='Primary.TButton', command=confirm).pack(side='left')
  dialog.bind('<Return>', confirm)
  dialog.bind('<Escape>', lambda event: dialog.destroy())
  dialog.wait_visibility()
  dialog.grab_set()
  fields[keys[0]].focus_set()
  fields[keys[0]].selection_range(0, 'end')

 def plot(self):
  super().plot()
  if self.result is not None:layout_figure(self.fig);self.chart.draw_idle()
 def open_inversion(self):
  if hasattr(self,'guide') and self.guide.winfo_exists():self.guide.lift();return
  self.guide=ClearGuide(self)
if __name__=='__main__':ModularApp().root.mainloop()
