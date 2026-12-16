"""Save the current Tk-embedded figure as a JPEG."""
from tkinter import filedialog, messagebox, ttk

import i18n


def add_jpg_button(chart):
    plot = chart.get_tk_widget()
    button = ttk.Button(plot.master, text='导出 JPG', command=lambda: save_jpg(chart))
    button.pack(anchor='w', before=plot, pady=(2, 4))
    return button


def save_jpg(chart):
    parent = chart.get_tk_widget().winfo_toplevel()
    chinese = i18n.LANGUAGE == 'zh'
    title = '导出 JPG' if chinese else 'Export JPG'
    if not any(axes.has_data() for axes in chart.figure.axes):
        messagebox.showinfo(title, '请先生成图表。' if chinese else 'Generate a plot first.', parent=parent)
        return
    path = filedialog.asksaveasfilename(
        parent=parent, title=title, defaultextension='.jpg',
        filetypes=[('JPEG 图像' if chinese else 'JPEG image', '*.jpg *.jpeg')],
    )
    if not path:
        return
    try:
        chart.figure.savefig(path, format='jpeg', dpi=300, bbox_inches='tight',
                             facecolor='white', pil_kwargs={'quality': 95})
    except (OSError, ValueError) as error:
        heading = '无法保存图像' if chinese else 'Could not save image'
        messagebox.showerror(title, f'{heading}\n{error}', parent=parent)
