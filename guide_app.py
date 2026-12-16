from ui_fonts import apply_fonts
"""Offline, language-aware user guide for TJ-TAS."""
import tkinter as tk
from tkinter import ttk
from history_app import HistoryApp
import i18n
from branding import NAMES
CONTENT={'zh':[
('快速开始','① 按地应力、黏弹性、塑性、几何、时间五组输入参数。\n② 点击计算当前工况，等待完成。各组共同组成同一工况，不能独立求解。\n③ 从输出菜单选择位移、应力曲线或二维云图。\n④ 在右侧输入点位、时间范围，更新时程。\n⑤ 导出曲线、表格或图片。\n\n首次使用建议先运行默认算例，然后一次修改一个参数。'),
('参数、坐标与单位','模量、应力和黏聚力用MPa；黏度用MPa·天；长度用m；时间用天；角度用度。压应力为正。\n1 GPa＝1000 MPa；Pa·s除以86400×10⁶得到MPa·天。\nr从洞中心量起，不是从洞壁量起；查询半径不能小于洞半径。\n极角从水平正向逆时针计：0°右边墙、90°拱顶、180°左边墙、270°仰拱。\n显示半径仅改变采样及视野，不改变解析远场边界。'),
('曲线与二维云图','可查看径向、切向增量位移随时间、距离或角度变化，以及水平、竖直位移和位移模量时程；还可查看应力曲线、云图及塑性边界。\n位移是开挖扰动增量，包含瞬时开挖响应，不默认减去t＝0位移。\n塑性边界按模型假设不随时间扩展。部分平面应力时程是水平线，属于模型结果，不是计算失败。\n使用图形工具栏缩放、平移、保存；图面变化不明显时可缩小显示范围，查看洞周。'),
('点位时程查询','先求解主工况。在右侧输入距洞中心距离r、极角和终止时间，选择物理量，点击更新时程。\n点击二维云图的围岩位置可选取该点；洞内空洞不是有效点。\n位移曲线单位mm，应力单位MPa。导出时程数据可保存该点时间序列。\n材料或地应力改变后应先重新求解，再更新时程。'),
('孔压与有效应力','右侧输入非负孔隙水压力，单位MPa。目前采用给定的时空均匀常数。\n压应力为正时：有效应力＝应力－孔压；剪应力不变，Biot系数为1。孔压为0时，两者相等。\n选择有效应力分量后，可更新时程或显示有效应力云图。云图时刻与范围沿用主窗口。\n这是后处理计算：没有渗流、固结求解，也没有孔压对塑性边界的反馈。'),
('监测数据反演','打开监测反演入口，选择洞壁单点径向位移、水平测线收敛或竖直测线收敛。示意图解释测量对象。\n单点指定洞壁角度或匹配角度列；测线模式按两端点距离变化计算，无需手动除以2。\n输入首次读数距开挖的天数，导入数据并确认参考态后校准。\n输出是Maxwell和Kelvin两项黏度及拟合误差，不是测点角度或塑性半径。其他参数固定，结果不自动覆盖原工况。\n参数区分能力弱时，应补充有信息量的时段或测点；曲线吻合不代表参数唯一，也不保证未来预测精度。'),
('监测表格如何填写','支持.xlsx或.csv，第一行为列名；旧.xls请另存为.xlsx。可下载空白模板，或直接导入自己的表格并匹配数据列。\n至少4条有效记录、覆盖3个不同时刻。选择时间列、位移/收敛列，单点模式可选角度列。\n确认时间是距开挖还是距首次监测；确认秒/天、米/毫米、向内/向外正方向。所有记录使用同一监测零点。\n缺失、非数值、重复时间—角度及早于首次监测的记录会提示检查。日历日期应先转换为数值时间。\n含支护、无洞背景变形或参考态不同的数据需先处理，不能直接混入。'),
('保存、导出与语言','工程参数保存为JSON；读取后点击计算重新求解。\n主曲线可导出CSV和Excel；图形可导出高清PNG、SVG、PDF。右侧点位可导出时程CSV及用工具栏保存图像。反演可导出表格和JSON报告。\n顶部切换语言，本指南同步更新并保留当前章节。英文图使用Segoe UI，中文图使用支持中文的字体。\n按F1可随时打开指南。'),
('模型限制与常见问题','本模型假设圆形隧道、平面应变、小变形、均质各向同性围岩、无支护瞬时开挖、Burgers黏弹性及Mohr–Coulomb塑性；塑性候选界面固定且完整包围洞壁。\n不包含洞口自由面、掌子面三维效应、支护、软化或损伤。严格界面仍有适用性限制。数值收敛不等于完整路径力学可接受，不可自动用于安全判断。\n不能查询：检查工况已求解、半径不小于洞半径、时间非负。\n反演失败：检查测量方式、列匹配、监测零点、单位、正方向及固定参数是否适用。')],
'en':[
('Quick start','1. Enter in-situ stress, viscoelasticity, plasticity, geometry and time parameters.\n2. Solve the current case and wait for completion. These groups form one coupled case, not independent problems.\n3. Select a displacement/stress curve or field contour.\n4. Enter a point and time range in the sidebar, then update its history.\n5. Export curves, tables or figures.\n\nStart with the default example, then change one parameter at a time.'),
('Parameters, coordinates and units','Moduli, stresses and cohesion: MPa. Viscosities: MPa day. Length: m. Time: days. Angles: degrees. Compression is positive.\n1 GPa = 1000 MPa; divide Pa s by 86400 x 10^6 to obtain MPa day.\nRadius is measured from the centre, not the wall, and must not be smaller than the tunnel radius.\nAngles increase counterclockwise from +horizontal: 0 right wall, 90 crown, 180 left wall, 270 invert.\nDisplay extent changes sampling/view only, not the analytical far-field boundary.'),
('Curves and field contours','Outputs include radial/tangential displacement increments versus time, radius or angle; horizontal/vertical displacement and magnitude histories; stress curves, contours and plastic boundary.\nDisplacement is excavation perturbation including the instantaneous response, not automatically reduced by its t=0 value.\nThe plastic boundary is fixed. Invariant in-plane stress components produce horizontal histories; this is expected.\nUse the toolbar to zoom, pan and save. Reduce excessive display extent to inspect the tunnel neighbourhood.'),
('Point time histories','Solve a case first. Enter radius, polar angle and end time in the sidebar, select a quantity and update its history.\nClick a rock point in a field contour to select it; the tunnel void is not valid.\nDisplacement is shown in mm and stress in MPa. Export history data to save the point time series.\nRe-solve after changing material or stress parameters before updating histories.'),
('Pore pressure and effective stress','Enter a nonnegative prescribed pore-water pressure in MPa. Currently it is uniform in space and time.\nWith compression positive: effective stress = stress - pressure; shear is unchanged and Biot coefficient is 1. Zero pressure gives identical stresses.\nSelect an effective stress component to update its history or display its contour. Contour time and extent use main settings.\nThis is postprocessing, without seepage, consolidation or feedback on the plastic interface.'),
('Monitoring inversion','Choose single-point radial displacement, horizontal convergence or vertical convergence. The diagram identifies the observation.\nFor a single point, specify a wall angle or map an angle column. Chords use the two-endpoint distance change; do not divide measurements by two.\nEnter first-reading time after excavation, import data and confirm the reference state before fitting.\nOutputs are Maxwell/Kelvin viscosities and fit error, not point angles or plastic radius. Other parameters are fixed; fitted values do not overwrite the case.\nWeak identifiability calls for more informative times or points. Curve agreement does not prove unique parameters or predictive accuracy.'),
('Preparing monitoring tables','Use .xlsx or .csv with column names in the first row; convert legacy .xls to .xlsx. Download a blank template or map columns in your own table.\nSupply at least four valid rows covering three distinct times. Map time, displacement/convergence and optional point angle.\nSpecify excavation-based or first-reading-based time, seconds/days, metres/millimetres and inward/outward sign. Use a common monitoring zero.\nMissing/non-numeric data, duplicate time-angle pairs and times before monitoring zero are flagged. Convert calendar dates to numerical time first.\nTreat support effects, no-hole background deformation and incompatible references before importing.'),
('Save, export and language','Save case parameters as JSON; solve again after loading.\nMain curves export CSV/Excel; figures export high-resolution PNG, SVG and PDF. The sidebar exports history CSV and provides toolbar figure saving. Calibration exports tables and JSON reports.\nThe guide follows the main language and retains its selected chapter. English figures use Segoe UI; Chinese figures use a Chinese-capable font.\nPress F1 to open the guide.'),
('Model limits and troubleshooting','Assumptions: circular tunnel, plane strain, small deformation, homogeneous isotropic rock, unsupported instantaneous excavation, Burgers viscoelasticity and Mohr-Coulomb plasticity. The fixed candidate plastic interface must fully enclose the wall.\nPortal/face three-dimensional effects, support, softening and damage are excluded. Strict-interface limitations remain. Convergence is not proof of full-path mechanical admissibility or safety.\nInvalid query: check solved-case availability, radius and nonnegative time.\nFailed calibration: check observation type, columns, monitoring zero, units, sign and applicability of fixed parameters.')]
}
for language,identity in NAMES.items():
 CONTENT[language].insert(0,('关于 TJ-TAS' if language=='zh' else 'About TJ-TAS','\n\n'.join([identity['school'],'TJ-TAS · 1.0.0',identity['full'],identity['position'],identity['team'],identity['module'],identity['formal'],'© 2026'])))
CONTENT['zh'].append(('90°—180°斜测线反演','选择拱顶90°至左边墙180°斜测线收敛，导入该测线相对首次监测时刻的距离缩短量。正值表示缩短。软件计算两个变形端点的实际距离，不采用单点位移乘2。\n首次监测时刻t0仍需填写；若原始记录是测线绝对长度，请先换算为L(t0)-L(t)。端点角度固定，不需导入角度列。'))
CONTENT['en'].append(('90–180 degree chord calibration','Select crown 90 to left-wall 180 convergence. Import distance shortening relative to the first reading, positive for shortening. Both independently displaced endpoints determine the distance; single-point doubling is not used.\nSpecify monitoring zero t0. Convert raw absolute lengths to L(t0)-L(t) before import. Endpoint angles are fixed; no angle column is required.'))
CONTENT['zh'].append(('剪应力如何查看','主输出菜单可选径向—切向剪应力、水平—竖直剪应力及各自的开挖增量：支持云图、随距离和随时间的曲线。右侧点位时程也可选择这些量，单位MPa。\n塑性区按模型假定径向—切向剪应力为零，但其开挖增量或直角坐标剪应力仍可能非零。部分时程为水平线，属于模型结果。'))
CONTENT['en'].append(('Viewing shear stress','Select radial-tangential or horizontal-vertical shear stress, or their excavation increments, for contours and radial/time curves. The point-history panel exposes all four quantities in MPa.\nPlastic-region radial-tangential shear stress is zero by model assumption; its excavation increment and Cartesian shear may still be nonzero. Constant histories are expected for invariant components.'))
class GuideWindow(tk.Toplevel):
 def __init__(self,owner):
  super().__init__(owner.root);self.owner=owner;self.geometry('1020x700');self.minsize(760,500)
  apply_fonts(self.winfo_toplevel().master)
  self.list=tk.Listbox(self,width=31,exportselection=False,font='UI11');self.list.pack(side='left',fill='y',padx=(10,0),pady=10)
  frame=ttk.Frame(self,padding=12);frame.pack(side='left',fill='both',expand=True);self.heading=ttk.Label(frame,font='UI15Bold');self.heading.pack(anchor='w',pady=(0,12));self.body=tk.Text(frame,wrap='word',font='UI11',spacing3=10,padx=12,pady=10);scroll=ttk.Scrollbar(frame,command=self.body.yview);scroll.pack(side='right',fill='y');self.body.configure(yscrollcommand=scroll.set);self.body.pack(fill='both',expand=True);self.list.bind('<<ListboxSelect>>',self.show_section);self.refresh()
 def refresh(self):
  selected=self.list.curselection();index=selected[0] if selected else 0;self.sections=CONTENT[i18n.LANGUAGE];self.title('TJ-TAS | '+('使用指南' if i18n.LANGUAGE=='zh' else "User's Guide"));self.list.delete(0,'end')
  for title,body in self.sections:self.list.insert('end',title)
  self.list.selection_set(index);self.show_section()
 def show_section(self,event=None):
  selected=self.list.curselection()
  if not selected:return
  title,body=self.sections[selected[0]];self.heading.configure(text=title);self.body.configure(state='normal');self.body.delete('1.0','end');self.body.insert('1.0',body);self.body.configure(state='disabled');self.body.yview_moveto(0)
class GuidedApp(HistoryApp):
 def __init__(self):
  super().__init__();self.guide_menu=tk.Menu(self.root,tearoff=False);self.guide_menu.add_command(label='使用指南',command=self.open_user_guide);self.root.configure(menu=self.guide_menu);self.root.bind('<F1>',lambda e:self.open_user_guide());self.refresh_guide_menu()
 def open_user_guide(self):
  if hasattr(self,'user_guide') and self.user_guide.winfo_exists():self.user_guide.lift();self.user_guide.focus_set();return
  self.user_guide=GuideWindow(self)
 def refresh_guide_menu(self):
  self.guide_menu.entryconfigure(0,label='使用指南' if i18n.LANGUAGE=='zh' else "User's Guide")
  if hasattr(self,'user_guide') and self.user_guide.winfo_exists():self.user_guide.refresh()
 def switch_language(self,event=None):
  super().switch_language(event)
  if hasattr(self,'guide_menu'):self.refresh_guide_menu()
if __name__=='__main__':GuidedApp().root.mainloop()
