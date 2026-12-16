"""Resizable three-pane desktop shell; numerical workflows remain unchanged."""
from branding import NAMES
import types
from ui_fonts import apply_fonts, font_family
from matplotlib import rcParams
import tkinter as tk
from tkinter import ttk
from guide_app import GuidedApp,CONTENT
import i18n
from scroll_panel import ScrollPanel
from figure_export import add_jpg_button
from locale_text import text as local_text

WORDS={'zh':{'subtitle':'同济隧道解析求解软件','language':'界面语言','inversion':'监测数据反演','inputs':'显示 / 收起输入','history':'显示 / 收起时程','focus':'放大图形区','reset':'恢复默认布局','hint':'拖动两条竖向分隔线调整区域宽度；输入区支持滚轮。F1 打开使用指南。'},'en':{'subtitle':'Tongji Tunnel Analytical Solver','language':'Language','inversion':'Monitoring calibration','inputs':'Toggle inputs','history':'Toggle histories','focus':'Focus plot','reset':'Reset layout','hint':'Drag vertical dividers to resize panels. Scroll the input panel. Press F1 for help.'}}
CONTENT['zh'].append(('界面与区域调节','主界面分为输入、结果图形、点位时程三个区域。\n拖动区域之间的两条竖线可调整宽度。\n标题栏可收起输入区或时程区；放大图形区会暂时收起两侧。恢复默认布局可重新显示三栏。\n输入区支持滚轮滚动，缩小窗口不会丢失参数和计算结果。\n布局调整只影响显示，不改变计算参数或数值结果。'))
CONTENT['en'].append(('Workspace layout','The workspace has input, main-result and point-history panels.\nDrag the two vertical dividers to adjust their widths.\nHeader controls toggle side panels or focus the plot. Reset layout restores all three panels.\nThe input panel scrolls, preserving access to controls on smaller screens.\nLayout changes never alter parameters or numerical results.'))
class WorkspaceApp(GuidedApp):
 def __init__(self):
  super().__init__();self._layout_ready=False
  self.input_frame=self.button.master;self.output_frame=self.result_box.master
  main=[self.input_frame,self.output_frame,self.side]
  # Replace accumulated top bars with one concise product header.
  for widget in self.root.winfo_children():
   if widget not in main and widget.winfo_manager()=='pack':widget.pack_forget()
  for widget in main:widget.pack_forget()
  apply_fonts(self.root)
  self.apply_theme()
  self.header=ttk.Frame(self.root,style='Header.TFrame',padding=(16,5));self.header.pack(side='top',fill='x')
  brand=ttk.Frame(self.header,style='Header.TFrame');brand.pack(side='left',fill='x',expand=True)
  self.school_label=ttk.Label(brand,style='Subtitle.TLabel');self.school_label.pack(anchor='w')
  ttk.Label(brand,text='TJ-TAS',style='Brand.TLabel').pack(anchor='w');self.subtitle=ttk.Label(brand,style='Subtitle.TLabel');self.subtitle.pack(anchor='w');self.team_label=ttk.Label(brand,style='Subtitle.TLabel');self.team_label.pack(anchor='w')
  actions=ttk.Frame(self.header,style='Header.TFrame');actions.pack(side='right')
  self.invert_action=ttk.Button(actions,style='Primary.TButton',command=self.open_inversion);self.invert_action.pack(side='left',padx=(8,12))
  self.language_caption=ttk.Label(actions,style='Subtitle.TLabel');self.language_caption.pack(side='left',padx=6)
  ttk.Combobox(actions,textvariable=self.locale,values=['中文','English'],state='readonly',width=9).pack(side='left')
  actions.winfo_children()[-1].bind('<<ComboboxSelected>>',self.switch_language)
  tools=ttk.Frame(self.root,padding=(14,3));tools.pack(side='top',fill='x');self.layout_buttons={}
  for key,fn in [('inputs',self.toggle_inputs),('history',self.toggle_history),('focus',self.focus_plot),('reset',self.reset_layout)]:
   b=ttk.Button(tools,command=fn,style='Quiet.TButton');b.pack(side='left',padx=(0,8));self.layout_buttons[key]=b
  self.footer=ttk.Label(self.root,padding=(12,3),style='Muted.TLabel');self.footer.pack(side='bottom',fill='x')
  self.panes=tk.PanedWindow(self.root,orient='horizontal',sashwidth=9,sashpad=1,showhandle=True,handlesize=18,opaqueresize=True,background='#dce4ee',borderwidth=0);self.panes.pack(fill='both',expand=True,padx=12,pady=(0,6))
  self.input_holder=ttk.Frame(self.root);self.input_canvas=tk.Canvas(self.input_holder,background='#f5f7fb',highlightthickness=0,width=330);scroll=ttk.Scrollbar(self.input_holder,orient='vertical',command=self.input_canvas.yview);scroll.pack(side='right',fill='y');self.input_canvas.configure(yscrollcommand=scroll.set);self.input_canvas.pack(side='left',fill='both',expand=True)
  self.input_window=self.input_canvas.create_window(0,0,window=self.input_frame,anchor='nw')
  self.input_canvas.bind('<Configure>',self.resize_inputs);self.input_frame.bind('<Configure>',lambda e:self.input_canvas.configure(scrollregion=self.input_canvas.bbox('all')))
  self.root.bind('<MouseWheel>',self.scroll_inputs,add='+')
  # Let plots expand with their panes while reserving a readable minimum.
  self.chart.get_tk_widget().configure(width=460,height=380)
  self.hchart.get_tk_widget().configure(width=270,height=270)
  self.output_view=self.output_frame
  self.history_view=ScrollPanel(self.root,self.side)
  self.panes.add(self.input_holder,minsize=260,stretch='never',width=350);self.panes.add(self.output_view,minsize=340,stretch='always');self.panes.add(self.history_view,minsize=270,stretch='never',width=350)
  self.output_frame.configure(style='Panel.TFrame',padding=8);self.input_frame.configure(style='Panel.TFrame',padding=8);self.side.configure(style='Panel.TLabelframe',padding=8);self.button.configure(style='Primary.TButton');self.hbutton.configure(style='Primary.TButton')
  fields=[w for w in self.side.winfo_children() if isinstance(w,(ttk.Label,ttk.Entry))][:8]
  self.point_form=ttk.Frame(self.side);self.point_form.pack(fill='x',before=self.hbox,pady=(0,8))
  for i in range(4):
   label,entry=fields[2*i:2*i+2];label.pack_forget();entry.pack_forget();label.configure(width=17,wraplength=150);entry.configure(width=12);label.grid(in_=self.point_form,row=i,column=0,sticky='w',pady=5);entry.grid(in_=self.point_form,row=i,column=1,sticky='ew',pady=5);label.lift(self.point_form);entry.lift(self.point_form)
  self.point_form.columnconfigure(1,weight=1)
  add_jpg_button(self.chart)
  add_jpg_button(self.hchart)
  for fig in [self.fig,self.hfig]:fig.set_facecolor('white')
  self.root.minsize(1080,700);width=min(1640,self.root.winfo_screenwidth()-60);height=min(960,self.root.winfo_screenheight()-100);self.root.geometry(f'{max(1080,width)}x{max(700,height)}')
  self.root.state('zoomed')
  self.chart.mpl_connect('resize_event',self.fit_plot)
  self._layout_ready=True
  for widget in self.input_frame.winfo_children():
   if isinstance(widget,ttk.Button):
    parts=str(widget.cget('text')).split(' / ')
    if len(parts)==2 and parts[0]==parts[1]:widget.configure(text=parts[0]);widget._locale_source=parts[0]
   if isinstance(widget,ttk.Notebook):widget.bind('<<NotebookTabChanged>>',lambda e:self.resize_inputs(types.SimpleNamespace(width=self.input_canvas.winfo_width())))
  self.refresh_workspace();self.panes.bind('<Configure>',self.size_columns);self.root.after(300,self.raise_panels)
 def size_columns(self,event):
  if event.width < 950 or getattr(self,'last_width',0)==event.width:return
  self.last_width=event.width
  if any(int(self.panes.panecget(w,'hide')) for w in (self.input_holder,self.history_view)):return
  self.align_columns(event.width)
 def align_columns(self,width):
  side=min(340,max(270,int(width*.22)))
  self.panes.paneconfigure(self.input_holder,width=side)
  self.panes.paneconfigure(self.history_view,width=side)
  self.panes.paneconfigure(self.output_view,width=max(340,width-2*side-22))
 def fit_plot(self,event):
  if self.result is not None:
   from plot_layout import layout_figure
   layout_figure(self.fig)
   self.chart.draw_idle()
 def raise_panels(self):
  for widget in [self.input_frame,self.output_frame,self.side,self.header,self.footer]:widget.lift()
 def apply_theme(self):
  style=ttk.Style(self.root);style.theme_use('clam')
  outline='#303947'  # Near-black charcoal follows the dark header without a heavy outline.
  panel_border=dict(bordercolor=outline,lightcolor=outline,darkcolor=outline,borderwidth=1)
  style.configure('.',font='UI9',background='#f5f7fb',foreground='#25364a')
  style.configure('TFrame',background='#f5f7fb');style.configure('TLabel',background='#f5f7fb',foreground='#25364a')
  style.configure('TButton',padding=(5,4),background='white',bordercolor='#d9e2ed',relief='flat')
  style.map('TButton',background=[('active','#e8f0f8'),('disabled','#edf0f4')])
  style.configure('Primary.TButton',background='#167c80',foreground='white',padding=(6,5),font='UI9Bold');style.map('Primary.TButton',background=[('active','#10666a'),('disabled','#8aaeb0')],foreground=[('disabled','#eef6f6')])
  style.configure('Panel.TFrame',background='#f5f7fb',relief='solid',**panel_border)
  style.configure('Panel.TLabelframe',background='#f5f7fb',relief='solid',**panel_border)
  style.configure('Panel.TLabelframe.Label',background='#f5f7fb',foreground='#204762',font='UI11Bold')
  style.configure('Section.TLabel',background='#f5f7fb',foreground='#204762',font='UI12Bold')
  style.configure('Category.TButton',anchor='w',padding=(6,5),background='#e5effa',foreground='#173e62',bordercolor='#c4d9ee',relief='flat')
  style.map('Category.TButton',background=[('pressed','#c4dcf1'),('active','#d4e6f7')])
  style.configure('Quiet.TButton',background='#f5f7fb',padding=(6,3))
  style.configure('TEntry',fieldbackground='white',padding=5);style.configure('TCombobox',fieldbackground='white',padding=5)
  style.configure('TLabelframe',background='#f5f7fb',relief='solid',**panel_border);style.configure('TLabelframe.Label',background='#f5f7fb',foreground='#1c536c',font='UI10Bold')
  style.configure('TNotebook',background='#f5f7fb',borderwidth=0);style.configure('TNotebook.Tab',padding=(8,7));style.map('TNotebook.Tab',background=[('selected','white')],foreground=[('selected','#0c6d78')])
  style.configure('Results.TNotebook',background='#f5f7fb',**panel_border)
  style.configure('Header.TFrame',background='#172c43');style.configure('Brand.TLabel',background='#172c43',foreground='white',font='UI24Bold');style.configure('Subtitle.TLabel',background='#172c43',foreground='#d3deea',font='UI9');style.configure('Muted.TLabel',foreground='#63758a',background='#edf2f7')
 def refresh_workspace(self):
  words=WORDS[i18n.LANGUAGE];identity=NAMES[i18n.LANGUAGE];self.school_label.configure(text=identity['school']);self.team_label.configure(text=identity['team']);self.subtitle.configure(text=words['subtitle']);self.language_caption.configure(text=words['language']);self.invert_action.configure(text=words['inversion']);self.footer.configure(text=identity['module']+'  ·  © 2026 · 1.0.0')
  if self.result is None:self.empty_plot(self.ax,self.chart,'先设置参数，点击计算当前工况' if i18n.LANGUAGE=='zh' else 'Set parameters, then solve the current case')
  if self.history_rows is None:self.empty_plot(self.hax,self.hchart,'计算后选择点位查看时程' if i18n.LANGUAGE=='zh' else 'Solve a case, then select a point')
  for key,b in self.layout_buttons.items():b.configure(text=words[key])
 def empty_plot(self,ax,chart,message):
  ax.clear();ax.set_axis_off();ax.text(.5,.5,message,ha='center',va='center',transform=ax.transAxes,color='#7a8b9c',fontsize=11,fontfamily=font_family(),wrap=True);chart.draw_idle()
 def plot(self):
  if self.result is not None:self.ax.set_axis_on()
  super().plot()
 def draw_history(self):
  if self.history_rows:self.hax.set_axis_on()
  super().draw_history()
 def switch_language(self,event=None):
  language = 'en' if self.locale.get()=='English' else 'zh'
  apply_fonts(self.root, language)
  rcParams['font.family'] = font_family(language)
  super().switch_language(event)
  if getattr(self,'_layout_ready',False):self.refresh_workspace()
 def resize_inputs(self,event):
  self.input_canvas.itemconfigure(self.input_window,width=event.width)
  for widget in self.input_frame.winfo_children():
   if isinstance(widget,ttk.Notebook):
    page=widget.nametowidget(widget.select());count=sum(isinstance(c,ttk.Entry) for c in page.winfo_children());widget.configure(width=max(230,event.width-36),height=max(140,min(310,count*50+30)))
    for page in widget.winfo_children():
     for child in page.winfo_children():
      if isinstance(child,ttk.Label):label=local_text(getattr(child,'_locale_source',str(child.cget('text'))));label=label.replace('（','\n（').replace(' (','\n(');child.configure(text=label,width=max(14,int((event.width-170)/7)),wraplength=max(110,event.width-175))
   elif isinstance(widget,ttk.Label):widget.configure(wraplength=max(200,event.width-26))
 def scroll_inputs(self,event):
  target=self.root.winfo_containing(event.x_root,event.y_root)
  if target and (str(target).startswith(str(self.input_frame)) or str(target).startswith(str(self.input_holder))):self.input_canvas.yview_scroll(int(-event.delta/120),'units');return 'break'
 def toggle_inputs(self):self.panes.paneconfigure(self.input_holder,hide=not bool(int(self.panes.panecget(self.input_holder,'hide'))))
 def toggle_history(self):self.panes.paneconfigure(self.history_view,hide=not bool(int(self.panes.panecget(self.history_view,'hide'))))
 def focus_plot(self):self.panes.paneconfigure(self.input_holder,hide=True);self.panes.paneconfigure(self.history_view,hide=True)
 def reset_layout(self):
  self.panes.paneconfigure(self.input_holder,hide=False);self.panes.paneconfigure(self.history_view,hide=False);self.root.update_idletasks();width=self.panes.winfo_width();self.align_columns(width)
if __name__=='__main__':WorkspaceApp().root.mainloop()

