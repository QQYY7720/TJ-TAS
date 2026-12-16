from plot_layout import layout_figure
"""Switchable Chinese / English desktop frontend."""
import tkinter as tk
from tkinter import ttk
from vep_app import SolverApp
from terminology import CHOICES,PhysicalChoice
import i18n
from i18n import tr
class BilingualApp(SolverApp):
 def __init__(self):
  super().__init__();self.root.title('TJ-TAS | 中文 / English');self.root.geometry('1640x1000')
  self.locale=tk.StringVar(value='中文');bar=ttk.Frame(self.root);bar.pack(side='top',before=self.root.winfo_children()[0],fill='x')
  ttk.Label(bar,text='界面语言 / Interface language').pack(side='left',padx=10)
  cb=ttk.Combobox(bar,textvariable=self.locale,values=['中文','English'],state='readonly',width=14);cb.pack(side='left');cb.bind('<<ComboboxSelected>>',self.switch_language)
  self._widget_original={};self._capture(self.root)
  self._status_original=self.status.get();self._info_original=self.info.get();self._translating=False
  self.status.trace_add('write',lambda *_:self.translate_variable(self.status,'_status_original'))
  self.info.trace_add('write',lambda *_:self.translate_variable(self.info,'_info_original'))
 def _capture(self,w):
  for child in w.winfo_children():
   if isinstance(child,(ttk.Label,ttk.Button)):
    text=str(child.cget('text'))
    if text:self._widget_original[child]=text
   if isinstance(child,ttk.Combobox) and child.cget('textvariable')==str(self.kind):self.result_box=child
   self._capture(child)
 def translate_variable(self,var,attr):
  if self._translating:return
  value=var.get()
  if i18n.LANGUAGE=='en':
   for zh,en in sorted(i18n.PAIRS.items(),key=lambda pair:-len(pair[1])):
    if len(en)>6:value=value.replace(en,zh)
  setattr(self,attr,value)
  self._translating=True
  try:
   var.set(tr(var.get()))
  finally:
   self._translating=False
 def switch_language(self,event=None):
  selected=self.kind.get();i18n.LANGUAGE='en' if self.locale.get()=='English' else 'zh'
  for widget,text in self._widget_original.items():
   widget.configure(text=tr(text))
   if text in i18n.PARAMETERS.values():widget.configure(width=47 if i18n.LANGUAGE=='en' else 32,wraplength=365 if i18n.LANGUAGE=='en' else 260)
  self.result_box.configure(values=[tr(v) for v in CHOICES.values()],width=65 if i18n.LANGUAGE=='en' else 40)
  self.kind.set(selected)
  self._translating=True;self.status.set(tr(self._status_original));self.info.set(tr(self._info_original));self._translating=False
  self.plot()
 def data(self):
  d,x,y=super().data();return d,tr(x),tr(y)
 def plot(self):
  super().plot()
  if self.result is not None:
   from matplotlib.text import Text
   for text in self.fig.findobj(Text):text.set_text(tr(text.get_text()))
   layout_figure(self.fig);self.chart.draw_idle()
if __name__=='__main__':BilingualApp().root.mainloop()

