from tkinter import font

import i18n


def font_family(lang=None):
    return 'Microsoft YaHei' if (lang or i18n.LANGUAGE) == 'zh' else 'Segoe UI'


def apply_fonts(root, lang=None):
    family = font_family(lang)
    sizes = {'UI8': 8, 'UI9': 9, 'UI10': 10, 'UI11': 11,
             'UI9Bold': 9, 'UI10Bold': 10, 'UI11Bold': 11,
             'UI12Bold': 12, 'UI15Bold': 15, 'UI24Bold': 24, 'UI27Bold': 27}
    names = set(font.names(root))
    for name, size in sizes.items():
        face = font.nametofont(name, root=root) if name in names else font.Font(root=root, name=name)
        face.configure(family=family, size=size, weight='bold' if name.endswith('Bold') else 'normal')
        # Named fonts must outlive the Python wrapper that created them.
        if name not in names:
            if not hasattr(root, '_ui_fonts'):
                root._ui_fonts = []
            root._ui_fonts.append(face)
    for name in ('TkDefaultFont', 'TkTextFont', 'TkHeadingFont', 'TkMenuFont'):
        font.nametofont(name, root=root).configure(family=family)
