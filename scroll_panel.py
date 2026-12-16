"""Scrollable Tk content that retains enough room for embedded figures."""
import tkinter as tk
from tkinter import ttk


class ScrollPanel(ttk.Frame):
    def __init__(self, parent, content=None, *, horizontal=False):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, background='#f5f7fb')
        self.content = content if content is not None else ttk.Frame(self.canvas)
        self.horizontal = horizontal
        ybar = ttk.Scrollbar(self, orient='vertical', command=self.canvas.yview)
        ybar.grid(row=0, column=1, sticky='ns')
        self.canvas.configure(yscrollcommand=ybar.set)
        if horizontal:
            xbar = ttk.Scrollbar(self, orient='horizontal', command=self.canvas.xview)
            xbar.grid(row=1, column=0, sticky='ew')
            self.canvas.configure(xscrollcommand=xbar.set)
        self.canvas.grid(row=0, column=0, sticky='nsew')
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.window = self.canvas.create_window(0, 0, window=self.content, anchor='nw')
        self.canvas.bind('<Configure>', self.resize)
        self.content.bind('<Configure>', self.resize, add='+')
        self.top = self.winfo_toplevel()
        self.wheel_binding = self.top.bind('<MouseWheel>', self.scroll, add='+')
        self.bind('<Destroy>', self.remove_wheel_binding)
        self.bind('<Map>', self.resize)

    def resize(self, event=None):
        width = self.canvas.winfo_width()
        if self.horizontal:
            width = max(width, self.content.winfo_reqwidth())
        height = max(self.canvas.winfo_height(), self.content.winfo_reqheight())
        self.canvas.itemconfigure(self.window, width=width, height=height)
        self.canvas.configure(scrollregion=(0, 0, width, height))

    def scroll(self, event):
        widget = event.widget
        if isinstance(widget, ttk.Treeview):
            return
        while widget is not None:
            if widget in (self.content, self.canvas):
                steps = int(-event.delta / 120)
                if steps and self.canvas.yview() != (0.0, 1.0):
                    self.canvas.yview_scroll(steps * 3, 'units')
                    return 'break'
                return
            widget = widget.master

    def remove_wheel_binding(self, event):
        if event.widget is self:
            self.top.unbind('<MouseWheel>', self.wheel_binding)
