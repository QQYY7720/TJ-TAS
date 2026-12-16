"""Human-readable Chinese physical terminology, separate from numerical keys."""
import tkinter as tk
PARAMETERS={'px':'水平方向原位压应力（MPa）','py':'竖直方向原位压应力（MPa）','a':'隧道开挖半径（m）','cohesion':'围岩黏聚力（MPa）','phi':'内摩擦角（°）','psi':'剪胀角（°）','GM':'Maxwell 剪切模量（MPa）','GK':'Kelvin 剪切模量（MPa）','etaM':'Maxwell 黏度（MPa·天）','etaK':'Kelvin 黏度（MPa·天）','K':'围岩体积模量（MPa）','r':'查询点距洞中心距离（m）','theta':'查询点极角（°）','time':'当前结果时刻（天）','tmax':'时程曲线终止时间（天）','rmax':'径向曲线及云图显示半径（m）'}
CHOICES={}
for key,desc in [('ur','径向开挖增量位移'),('ut','切向开挖增量位移')]:
 for axis,label in [('time','时间'),('r','距洞中心距离'),('theta','极角')]:CHOICES[f'Delta {key} vs {axis}']=f'{desc}随{label}变化'
CHOICES.update({'Delta ux vs time':'水平开挖增量位移随时间变化','Delta uy vs time':'竖直开挖增量位移随时间变化','Delta magnitude vs time':'开挖增量位移模量随时间变化','Sigma rr vs r':'径向应力随距洞中心距离变化','Sigma tt vs r':'环向应力随距洞中心距离变化','Tau rt vs r':'径向—切向剪应力随距离变化','Sigma zz vs r':'隧道轴向应力随距离变化','Plastic radius vs theta':'塑性区半径随极角变化','Plastic boundary':'隧道截面与塑性区边界','Normalized plastic radius':'塑性区半径与洞半径之比','Deformed wall':'洞壁参考轮廓与放大变形轮廓'})
for key,label in [('Delta ur','径向开挖增量位移'),('Delta ut','切向开挖增量位移'),('Delta ux','水平开挖增量位移'),('Delta uy','竖直开挖增量位移'),('displacement magnitude','开挖增量位移模量'),('Sigma rr','径向应力'),('Sigma tt','环向应力'),('Sigma zz','隧道轴向应力')]:CHOICES['Field '+key]=label+'云图'
class PhysicalChoice(tk.StringVar):
 def get(self):
  value=super().get()
  from i18n import EN_CHOICES
  return {**{v:k for k,v in CHOICES.items()},**{v:k for k,v in EN_CHOICES.items()}}.get(value,value)
 def set(self,value):
  from i18n import tr
  super().set(tr(CHOICES.get(value,value)))
def axis_label(text):
 replacements={'time / day':'时间 / 天','time / days':'时间 / 天','r / m':'距洞中心距离 / m','theta / degree':'极角 / °','Rp / R0':'塑性区半径 / 隧道半径','x / m':'水平坐标 / m','y / m':'竖直坐标 / m','plastic radius / m (fixed in time)':'塑性区半径 / m（固定边界）','y / m; fixed candidate interface':'竖直坐标 / m（固定塑性候选边界）','DeltaUx_m / mm':'水平开挖增量位移 / mm','DeltaUy_m / mm':'竖直开挖增量位移 / mm','DeltaUmag_m / mm':'开挖增量位移模量 / mm','SigmaZ_MPa':'隧道轴向应力 / MPa','DeltaUx / mm':'水平开挖增量位移 / mm','DeltaUy / mm':'竖直开挖增量位移 / mm','DeltaUmag / mm':'开挖增量位移模量 / mm'}
 if text in replacements:return replacements[text]
 for key,value in sorted(CHOICES.items(),key=lambda kv:-len(kv[0])):
  if text.startswith(key):return text.replace(key,value,1)
 return text


def format_point(q):
 labels={'x_m':'水平坐标 / m','y_m':'竖直坐标 / m','r_m':'距洞中心距离 / m','theta_rad':'极角 / 弧度','time_day':'当前时刻 / 天','DeltaUr_m':'径向开挖增量位移 / m','DeltaUt_m':'切向开挖增量位移 / m','DeltaUx_m':'水平开挖增量位移 / m','DeltaUy_m':'竖直开挖增量位移 / m','DeltaUmag_m':'开挖增量位移模量 / m','SigmaR_MPa':'径向应力 / MPa','SigmaTheta_MPa':'环向应力 / MPa','TauRT_MPa':'径向—切向剪应力 / MPa','SigmaZ_MPa':'隧道轴向应力 / MPa','SigmaX_MPa':'水平应力 / MPa','SigmaY_MPa':'竖直应力 / MPa','TauXY_MPa':'水平—竖直剪应力 / MPa','Rp_m':'当前方向塑性区半径 / m','principal_MPa':'主应力（由小至大）/ MPa'}
 lines=[f'{label}：{q[key]:.7g}' if isinstance(q[key],(int,float)) else f'{label}：{q[key]}' for key,label in labels.items() if key in q]
 lines+=['所在区域：'+('塑性候选区域' if q['region']=='PlasticCandidate' else '黏弹性候选区域'),'位移参考态：开挖扰动增量，包含瞬时开挖响应','适用性：尚未由完整路径诊断确认']
 return '\n'.join(lines)

from shear_quantities import SHEAR_ZH
CHOICES.update(SHEAR_ZH)
