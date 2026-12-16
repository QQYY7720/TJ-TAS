"""Reserve a separate field-legend band outside the data and colorbar axes."""
import warnings

def layout_figure(fig):
 region=getattr(fig,'_field_legend_region',None)
 source=getattr(fig,'_field_source_ax',None);mesh=getattr(fig,'_field_mesh',None)
 active=region is not None and region in fig.axes and source in fig.axes and mesh in source.collections
 if region is not None and not active:
  if region in fig.axes:region.remove()
  fig._field_legend_region=None
 if not fig.axes:return
 ax=fig.axes[0]
 ax.set_axisbelow(True)
 ax.tick_params(colors='#42566b',labelsize=8,length=3)
 for spine in ax.spines.values():
  spine.set_color('#bdcbd7')
  spine.set_linewidth(.75)
 for label in (ax.xaxis.label,ax.yaxis.label,ax.title):
  label.set_color('#19354e')
 if ax.get_aspect()=='auto' and ax.has_data() and not active:
  ax.grid(True,color='#dfe7ef',alpha=.85,linewidth=.65)
  ax.spines[['top','right']].set_visible(False)
  for line in ax.lines:
   if line.get_linestyle()=='-':
    line.set_linewidth(2)
    line.set_color('#0b7991')
 else:
  ax.spines[['top','right']].set_visible(True)
 if active:
  width,height=fig.get_size_inches()
  side=min(width-2.20,height-1.65)
  if side>0 and len(fig.axes)>=3:
   left=(width-side)/2
   bottom=(height-side)/2+.16
   ax.set_position([left/width,bottom/height,side/width,side/height])
   ax.set_anchor('C')
   bar=mesh.colorbar
   if bar is not None:
    bar.ax.set_position([(left+side+.12)/width,bottom/height,.12/width,side/height])
    bar.ax.tick_params(labelsize=8)
   region.set_position([.02,0,.96,.38/height])
   return
 with warnings.catch_warnings():
  warnings.filterwarnings('ignore',message='This figure includes Axes that are not compatible with tight_layout')
  fig.tight_layout(rect=(0,.14,1,1) if active else None)
 if active:region.set_position([.02,.01,.96,.11])
