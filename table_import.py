"""User-mapped monitoring tables, preserving source row numbers for errors."""
import csv
from pathlib import Path
import numpy as np

def load_tables(path):
 if Path(path).suffix.lower()=='.xlsx':
  from openpyxl import load_workbook
  book=load_workbook(path,read_only=True,data_only=True)
  try:return {sheet.title:list(sheet.values) for sheet in book.worksheets}
  finally:book.close()
 if Path(path).suffix.lower()!='.csv':raise ValueError('请选择.xlsx或.csv文件；旧.xls请另存为.xlsx。')
 with open(path,encoding='utf-8-sig',newline='') as f:return {'CSV':list(csv.reader(f))}

def convert_rows(rows,time_column,value_column,angle_column=None,fixed_angle=0,time_unit='天',value_unit='毫米',positive='向内 / 收敛为正',reference=0,relative_time=False):
 output=[];seen=set()
 for line,row in enumerate(rows[1:],2):
  if not any(v is not None and str(v).strip() for v in row):continue
  try:t=float(row[time_column]);v=float(row[value_column]);a=float(row[angle_column]) if angle_column is not None else float(fixed_angle)
  except (ValueError,TypeError,IndexError):raise ValueError(f'第{line}行有空值或非数字。时间请使用数值天数，不要直接填日期。')
  if not np.isfinite([t,v,a]).all():raise ValueError(f'第{line}行含无穷或无效数值。')
  t/=86400 if time_unit=='秒' else 1
  if relative_time:t+=reference
  v*=1000 if value_unit=='米' else 1
  if positive.startswith('向外'):v=-v
  if t<reference:raise ValueError(f'第{line}行早于首次监测时刻，请检查时间含义。')
  key=(t,round(a%360,8))
  if key in seen:raise ValueError(f'第{line}行与已有时间、测点角度重复。请确认或在表中汇总重复观测。')
  seen.add(key);output.append([t,a,v])
 if len(output)<4:raise ValueError('至少需要4条有效记录，且应覆盖不同监测时刻。')
 if len(set(r[0] for r in output))<3:raise ValueError('至少提供3个不同监测时刻，以帮助区分两项黏度。')
 return sorted(output,key=lambda r:(r[0],r[1]))
