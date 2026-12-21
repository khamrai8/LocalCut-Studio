"""Shared dark Tk theme, usable before FFmpeg initialization."""
import os
from tkinter import ttk, font as tkfont
from PIL import Image, ImageDraw, ImageTk
from brand import BG, PANEL, FIELD, BORDER, TEXT, MUTED, MINT, ACCENT, window_icon

def dark_titlebar(window):
 # Preserve native Windows resize, snap, minimize and close behavior.
 if os.name != 'nt': return
 def apply(event=None):
  try:
   import ctypes
   from ctypes import wintypes
   user=ctypes.windll.user32; dwm=ctypes.windll.dwmapi
   user.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];user.GetAncestor.restype=wintypes.HWND
   hwnd=user.GetAncestor(window.winfo_id(),2) or window.winfo_id()
   fn=dwm.DwmSetWindowAttribute
   fn.argtypes=[wintypes.HWND,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD];fn.restype=ctypes.c_long
   def set_attr(attr,value):
    v=ctypes.c_int(value);return fn(hwnd,attr,ctypes.byref(v),ctypes.sizeof(v))
   if set_attr(20,1)!=0: set_attr(19,1)
   set_attr(35,0x00202020);set_attr(36,0x00eeeeee)
  except Exception: pass
 window.bind('<Map>',apply,add='+');window.after_idle(apply)

def rounded_buttons(root, st):
 # Nine-slice image elements retain native ttk button keyboard and state behavior.
 if 'Rounded.normal' not in st.element_names():
  images=[]
  for name,colors in {
   'normal':(PANEL,'#263236','#354347','#141B1D',BORDER),
   'accent':(ACCENT,'#2D6056','#173E37','#1B2928','#39786B'),
   'danger':(PANEL,'#3B282E','#492D36','#141B1D','#5A373E')}.items():
   states=[]
   for fill,border in [(colors[0],colors[4]),(colors[1],colors[4]),(colors[2],colors[4]),(colors[3],'#303437'),(colors[0],'#65dfc4')]:
    im=Image.new('RGBA',(120,120));d=ImageDraw.Draw(im)
    d.rounded_rectangle((2,2,117,117),radius=26,fill=fill,outline=border,width=4)
    photo=ImageTk.PhotoImage(im.resize((30,30),Image.Resampling.LANCZOS),master=root)
    images.append(photo);states.append(photo)
   st.element_create('Rounded.'+name,'image',states[0],('disabled',states[3]),('pressed',states[2]),('active',states[1]),('focus',states[4]),border=9,sticky='nsew')
  # Keep images alive on the shared Tk root, including when a subwindow opens.
  root._root()._rounded_button_images=images
 for style,name in [('TButton','normal'),('Accent.TButton','accent'),('Danger.TButton','danger')]:
  st.layout(style,[('Rounded.'+name,{'sticky':'nsew','children':[('Button.padding',{'sticky':'nsew','children':[('Button.label',{'sticky':'nsew'})]})]})])

def ui_font(root):
 # Use a system UI font; custom caption fonts are not installed system-wide.
 owner=root._root()
 if hasattr(owner,'_ui_family'): return owner._ui_family
 families=set(tkfont.families(root))
 family=next((f for f in ('Malgun Gothic','Noto Sans CJK KR','NanumGothic') if f in families),tkfont.nametofont('TkDefaultFont',root=root).actual('family'))
 owner._ui_family=family
 for name in tkfont.names(root):
  if name!='TkFixedFont': tkfont.nametofont(name,root=root).configure(family=family)
 return family

def setup_theme(root):
 bg=BG; panel=PANEL; field=FIELD; fg=TEXT; muted=MUTED; accent=ACCENT
 root.configure(bg=bg);dark_titlebar(root);window_icon(root);family=ui_font(root)
 for key,value in {'*Font':(family,10),'*Background':bg,'*Foreground':fg,'*Text.background':field,'*Text.foreground':fg,'*Text.insertBackground':fg,'*Text.selectBackground':accent,'*Text.selectForeground':'white','*Text.relief':'flat','*Text.highlightThickness':1,'*Text.highlightBackground':'#34383c','*Text.highlightColor':accent}.items():root.option_add(key,value)
 st=ttk.Style(root);st.theme_use('clam')
 st.configure('.',background=bg,foreground=fg,font=(family,10),bordercolor='#303437',lightcolor=panel,darkcolor=panel,troughcolor=field)
 st.configure('TFrame',background=bg);st.configure('TLabel',background=bg,foreground=fg)
 st.configure('TButton',background=panel,foreground=fg,padding=(8,4),relief='flat');st.map('TButton',background=[('pressed','#343a3d'),('active','#292e31')],foreground=[('disabled','#737980')])
 st.configure('Accent.TButton',background=accent,foreground='#d9fff5',bordercolor='#4c9989');st.map('Accent.TButton',background=[('pressed','#20433f'),('active','#356b62')])
 st.configure('Danger.TButton',foreground='#ff9ba8');rounded_buttons(root,st)
 st.configure('TEntry',fieldbackground=field,foreground=fg,insertcolor=fg,padding=5);st.map('TEntry',fieldbackground=[('readonly',panel)])
 st.configure('TCheckbutton',background=bg,foreground=fg);st.map('TCheckbutton',background=[('active',panel)],indicatorcolor=[('selected',accent),('!selected',field)])
 st.configure('Treeview',background=field,fieldbackground=field,foreground=fg,rowheight=max(26,tkfont.Font(root=root,family=family,size=10).metrics('linespace')+10),borderwidth=0)
 st.map('Treeview',background=[('selected',accent)],foreground=[('selected','white')])
 st.configure('Treeview.Heading',background=panel,foreground=muted,padding=(6,7),relief='flat');st.map('Treeview.Heading',background=[('active','#292e31')])
 st.configure('TLabelframe',background=bg,bordercolor='#303437');st.configure('TLabelframe.Label',background=bg,foreground='#65dfc4',font=(family,10,'bold'))
 for orientation in ('Vertical','Horizontal'):
  style=orientation+'.TScrollbar'
  st.configure(style,background='#37454A',troughcolor=FIELD,arrowcolor=MUTED,bordercolor=FIELD,lightcolor='#37454A',darkcolor='#37454A',relief='flat',troughrelief='flat',arrowsize=12)
  st.map(style,background=[('pressed',ACCENT),('active','#4A6767')],lightcolor=[('active','#4A6767')],darkcolor=[('active','#4A6767')])
 st.configure('Status.TLabel',background=panel,foreground=muted,padding=(8,3))
 st.configure('Header.TFrame',background=panel)
 st.configure('Header.TLabel',background=panel,foreground=fg,font=(family,15,'bold'))
 st.configure('HeaderMuted.TLabel',background=panel,foreground=muted,font=(family,9))
 st.configure('Section.TLabel',background=bg,foreground=MINT,font=(family,10,'bold'))
 st.configure('Muted.TLabel',background=bg,foreground=muted,font=(family,9))
 st.configure('Footer.TFrame',background=panel)
 st.configure('Horizontal.TScale',background='#4A6767',troughcolor=FIELD,bordercolor=FIELD,lightcolor='#4A6767',darkcolor='#4A6767');st.map('Horizontal.TScale',background=[('active',MINT)])
 st.configure('TMenubutton',background=panel,foreground=fg,padding=(8,4),arrowcolor=fg);st.map('TMenubutton',background=[('active','#263236')])
 st.configure('Preview.TLabel',background=field,foreground=muted,padding=8)
 st.configure('TProgressbar',background='#65dfc4',troughcolor=field);st.configure('TCombobox',fieldbackground=field,foreground=fg,arrowcolor=fg);st.map('TCombobox',fieldbackground=[('readonly',field)],foreground=[('readonly',fg)]);st.configure('TPanedwindow',background=bg);st.configure('Sash',sashthickness=6)

