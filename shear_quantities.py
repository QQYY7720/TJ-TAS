"""Explicit shear quantities and bilingual display names."""
SHEAR={
'Tau rt':('TauRT_MPa','径向—切向剪应力','Radial-tangential shear stress'),
'Tau xy':('TauXY_MPa','水平—竖直剪应力','Horizontal-vertical shear stress'),
'Delta tau rt':('DeltaTauRT_MPa','径向—切向剪应力增量','Radial-tangential shear stress increment'),
'Delta tau xy':('DeltaTauXY_MPa','水平—竖直剪应力增量','Horizontal-vertical shear stress increment')}
SHEAR_ZH={};SHEAR_EN={};FIELD_KEYS={};CURVES={}
for key,(field,zh,en) in SHEAR.items():
 FIELD_KEYS['Field '+key]=field;SHEAR_ZH['Field '+key]=zh+'云图';SHEAR_EN['Field '+key]=en+' contours'
 for axis,cn,english in [('r','距洞中心距离','distance from tunnel centre'),('time','时间','time')]:
  curve=key+' vs '+axis;CURVES[curve]=(field,axis);SHEAR_ZH[curve]=zh+'随'+cn+'变化';SHEAR_EN[curve]=en+' versus '+english
