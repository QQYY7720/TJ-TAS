"""Strict presentation text for the current locale; scientific identifiers stay stable."""
import re
import i18n
EXACT={
'测量方式已改变，请重新导入数据。':'Measurement type changed. Please import the data again.',
'导入检查':'Import validation','下一步':'Next step','请先导入监测数据。':'Import monitoring data first.',
'请先核对并确认位移参考态。':'Check and confirm the displacement reference first.',
'时间错误':'Invalid time','首次监测时间需填写数字。':'Enter a numeric first-reading time.',
'数据时刻不能早于首次监测时间。':'Observation times cannot precede the first reading.',
'拱顶90°—左边墙180°：两点间距离缩短':'Crown 90 to left wall 180: distance shortening',
'隧道洞壁':'Tunnel wall',
'主页':'Home','后退':'Back','前进':'Forward','平移':'Pan','缩放':'Zoom','子图布局':'Subplots','保存':'Save',
'版本 1.0.0 · 固定塑性界面半解析模型':'Version 1.0.0 | Fixed-interface semi-analytical model',
'版本 1.0.0 · 固定Plasticity界面半解析模型':'Version 1.0.0 | Fixed-interface semi-analytical model',
'地应力':'In-situ stress','黏弹性':'Viscoelasticity','塑性':'Plasticity','几何':'Geometry','时间':'Time',
'计算当前工况':'Solve current case','保存参数':'Save inputs','读取参数':'Load inputs','导出曲线 CSV':'Export curve CSV','导出 Excel':'Export Excel','导出图形':'Export figure','结果显示时刻':'Display time',
'先说明测量方式，再导入自己的表格':'Select measurement, then import monitoring data',
'① 现场测的是什么？':'1. What was measured?',
'① 下载空白模板，填写监测数据；至少4条。时间从开挖时刻计，角度从水平正方向逆时针计。':'1. Enter at least four monitoring rows. Time is measured after excavation; angle is counterclockwise from the positive horizontal axis.',
'单点角度：0°右边墙，90°拱顶，180°左边墙，270°仰拱':'Single-point angle: 0 right wall, 90 crown, 180 left wall, 270 invert',
'② 首次读数距开挖多少天？':'2. First reading after excavation (days)',
'单点角度列（测线模式忽略；也可使用主向导指定角度）':'Angle column (single-point only; or use the specified angle)',
'时间对应哪一列？':'Time column','位移 / 测线收敛对应哪一列？':'Displacement or convergence column',
'选择工作表（第一行应为列名）':'Worksheet (first row contains column names)',
'时间从什么时候算起？':'Time reference','距开挖时间':'After excavation','距首次监测时间':'After first reading',
'时间单位':'Time unit','位移单位':'Displacement unit','正负号含义':'Sign convention','向内 / 收敛为正':'Inward displacement or shortening positive','向外 / 测线伸长为正':'Outward displacement or extension positive',
'使用指定角度':'Use specified angle','天':'Days','秒':'Seconds','毫米':'Millimetres','米':'Metres',
'③ 导入 Excel / CSV 并匹配列':'3. Import Excel or CSV and match columns','下载空白 Excel 模板':'Download blank Excel template',
'确认：预览数据的单位、正方向和首次监测时间正确，且与开挖扰动参考态一致。':'Confirm units, sign, monitoring zero and excavation-perturbation reference.',
'确认：数据为洞壁单点径向开挖扰动位移相对首次监测的变化，不是两点收敛量或含背景总位移。':'Confirm single-point radial excavation displacement change relative to the first reading.',
'按顺序完成四步':'Complete the four steps','数值表格':'Results table','分析图':'Plot','④ 校准两项黏度':'4. Calibrate the two viscosities',
'单点角度：0°右边墙，90°拱顶，180°左边墙，270°仰拱':'Point angle: 0 right wall; 90 crown; 180 left wall; 270 invert',
'INPUT：时间 + 洞壁测点角度 + 实测位移/测线收敛；OUTPUT：Maxwell 黏度、Kelvin 黏度及拟合误差。':'INPUT: time, wall-point angle and measured displacement/convergence. OUTPUT: Maxwell and Kelvin viscosities and fit error.',
'反演的不是测点角度或塑性半径：测点位置由您指定，软件用实测位移随时间的变化校准两项黏度。\n图示为隧道横截面洞壁测点，所有点距中心等于洞半径。0°右边墙、90°拱顶、180°左边墙、270°仰拱。\n本模型不包含洞口自由面或掌子面三维效应；实际洞口附近的观测不能直接视为本平面应变模型。':'Point angles and plastic radius are not fitted. Measured time histories calibrate two viscosities.\nAll points are on the tunnel wall. 0 right wall, 90 crown, 180 left wall, 270 invert.\nPortal and tunnel-face three-dimensional effects are outside this plane-strain model.',
'同济隧道解析求解软件':'Tongji Tunnel Analytical Solver',
'选择工作表和对应数据列':'Select worksheet and match columns',
'点位时程查询':'Point time histories','更新时程':'Update history','导出时程数据':'Export time history','孔隙水压力':'Pore-water pressure',
'孔压为给定均匀常数，非渗流耦合。':'Uniform prescribed pressure; no seepage coupling.',
'输入参数':'Input parameters','可查看结果：位移曲线、应力曲线、二维云图、塑性区边界':'Displacement curves, stress curves, contours and plastic boundary',
'0° 右边墙':'0 right wall','90° 拱顶':'90 crown','180° 左边墙':'180 left wall','270° 仰拱':'270 invert','两端洞壁测点间的距离缩短':'Distance shortening between opposite wall points',
}
EXACT.update({'距开挖时间 / 天': 'Time after excavation / days', '单点角度 / 度': 'Single-point angle / degrees', '测线方向 / 度': 'Chord orientation / degrees', '端点A角度 / 度（B固定180°）': 'Endpoint A angle / degrees (B fixed at 180°)', '向内位移变化 / mm': 'Inward displacement change / mm', '测线收敛变化 / mm': 'Chord convergence change / mm', '实测向内位移变化 / mm': 'Observed inward displacement change / mm', '拟合向内位移变化 / mm': 'Fitted inward displacement change / mm', '实测测线收敛变化 / mm': 'Observed chord convergence change / mm', '拟合测线收敛变化 / mm': 'Fitted chord convergence change / mm', '监测后测线收敛变化 / mm': 'Chord convergence change since first reading / mm', '监测后向内位移变化 / mm': 'Inward displacement change since first reading / mm', '方位角 / 度': 'Polar angle / degrees', '端点A角度 / 度': 'Endpoint A angle / degrees', '端点B角度 / 度': 'Endpoint B angle / degrees', '拟合减实测 / mm': 'Fitted minus observed / mm', '时间 / 天': 'Time / days', '实测': 'Observed', '拟合': 'Fitted', '结果': 'Results', '图形': 'Plot', '取消': 'Cancel', '导出 CSV': 'Export CSV', '导出 JSON': 'Export JSON', '现场监测数据反演': 'Field monitoring calibration', '测量与数据': 'Measurement and data', '测量方式': 'Measurement type', '请修正数据': 'Correct the data', '首次监测时间不能为负。': 'First-reading time must be nonnegative.', '时间列和位移列不能相同。': 'Choose different columns for time and displacement.', '请选择.xlsx或.csv文件；旧.xls请另存为.xlsx。': 'Select an XLSX or CSV file. Save legacy XLS files as XLSX first.', '至少需要4条有效记录，且应覆盖不同监测时刻。': 'At least four valid records are required across different observation times.', '至少提供3个不同监测时刻，以帮助区分两项黏度。': 'Provide at least three distinct observation times to help distinguish the two viscosities.', '参数区分能力较弱，需增加监测时段或测点。': 'The fitted viscosities are poorly distinguished. Extend the monitoring period or add measurement points.', '已完成拟合；仍需用独立监测数据检验。': 'Fit complete. Validate it against independent monitoring data.', '正在后台计算，可取消。 Computing in background; cancellation available between steps.': 'Computing in the background. You can cancel between steps.', '已取消；未发布部分结果。 Cancelled; partial results discarded.': 'Cancelled. Partial results were discarded.', '正在取消；优化器将在当前步骤结束后退出。 Cancelling after current solver step.': 'Cancelling after the current solver step.', '仅反演两项黏度；其他参数固定，无置信区间，不自动覆盖材料参数。': 'Only the two viscosities are fitted. Other parameters stay fixed. Confidence intervals are unavailable and material inputs are preserved.', '数据须符合所选测量方式，表示首次监测之后的开挖扰动变化。测线距离计算使用两个位移分量。': 'Fits two viscosities only; other parameters fixed. Data must match the stated observation type and excavation-perturbation change after monitoring zero; chord distances use both displacement components. No uncertainty interval supplied; fitted parameters are not automatically accepted into the model.', '分析': 'Analysis', '无数据可导出。': 'No data to export.'})

EXACT.update({'导出 JPG':'Export JPG','正演结果':'Forward results','选择类别编辑参数。':'Select a category to edit its parameters.'})

def text(value,lang=None):
 lang=lang or i18n.LANGUAGE
 value=str(value).replace('总应力','应力').replace('total stress','stress').replace('Total stress','Stress')
 if lang=='en':
  value=re.sub(r'已检查并导入 (\d+) 条记录，已按时间排序。请核对预览并勾选确认。',r'Imported \1 validated records, sorted by time. Review the preview and check the confirmation box.',value)
  value=re.sub(r'Maxwell黏度：(.*?) MPa·天；Kelvin黏度：(.*?) MPa·天；拟合均方根误差：(.*?) mm。',r'Maxwell viscosity: \1 MPa·day | Kelvin viscosity: \2 MPa·day | Fit RMSE: \3 mm. ',value)
  for zh,en in [
   ('行有空值或非数字。时间请使用数值天数，不要直接填日期。',' contains missing or nonnumeric data. Enter time as a number, without date formatting.'),
   ('行含无穷或无效数值。',' contains infinite or invalid values.'),
   ('行早于首次监测时刻，请检查时间含义。',' precedes the first reading. Check the time reference.'),
   ('行与已有时间、测点角度重复。请确认或在表中汇总重复观测。',' duplicates a time and angle pair. Review or combine duplicate observations.'),
  ]:
   value=re.sub(r'第(\d+)'+re.escape(zh),r'Row \1'+en,value)
  canonical=value.replace(' / degrees',' / 度').replace(' / days',' / 天')
  if canonical in EXACT:return EXACT[canonical]
  if value in EXACT:return EXACT[value]
  value=re.sub(r'指定洞壁测点：(.*?)°；箭头为向内位移',r'Wall point: \1 degrees; inward arrow',value)
  old=i18n.LANGUAGE;i18n.LANGUAGE='en'
  try:value=i18n.tr(value)
  finally:i18n.LANGUAGE=old
  if value in EXACT:return EXACT[value]
  # Existing bilingual control labels have a Chinese left half and English right half.
  parts=value.split(' / ')
  if len(parts)==2 and re.search('[\u4e00-\u9fff]',parts[0]) and not re.search('[\u4e00-\u9fff]',parts[1]):return parts[1]
  for a,b in sorted(EXACT.items(),key=lambda x:-len(x[0])):value=value.replace(a,b)
  return value
 value=re.sub(r'Imported (\d+) validated records, sorted by time\. Review the preview and check the confirmation box\.',r'已检查并导入 \1 条记录，已按时间排序。请核对预览并勾选确认。',value)
 value=re.sub(r'Maxwell viscosity: (.*?) MPa·day \| Kelvin viscosity: (.*?) MPa·day \| Fit RMSE: (.*?) mm\. ',r'麦克斯韦黏度：\1 MPa·天；开尔文黏度：\2 MPa·天；拟合均方根误差：\3 mm。',value)
 value=re.sub(r'Wall point: (.*?) degrees; inward arrow',r'指定洞壁测点：\1°；箭头为向内位移',value)
 # Prefer the original Chinese half of bilingual controls.
 for a,b in sorted({**i18n.PAIRS,**EXACT}.items(),key=lambda x:-len(x[1])):
  if len(b)>3:value=value.replace(b,a)
 value=value.replace(' / degrees',' / 度').replace(' / days',' / 天')
 for source in ('正在后台计算，可取消。','已取消；未发布部分结果。','正在取消；优化器将在当前步骤结束后退出。'):
  if value.startswith(source):return source
 value=value.replace('INPUT  ','').replace('OUTPUT  ','').replace('INPUT：','输入：').replace('OUTPUT：','输出：').replace('Version','版本').replace('Maxwell','麦克斯韦').replace('Kelvin','开尔文')
 parts=value.split(' / ')
 if len(parts)==2 and re.search('[\u4e00-\u9fff]',parts[0]) and re.search('[A-Za-z]{3}',parts[1]) and parts[1] not in ['days','degrees','MPa','GPa','Pa','mm','m','s','day','MPa day','MPa·天']:value=parts[0]
 return value

