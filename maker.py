import io, warnings, math, os, json, re, textwrap, subprocess, tempfile, threading, shutil, queue
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk, filedialog, messagebox, colorchooser
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageTk, ImageCms
from i18n import tr, event_text, filetypes as localized_types, Choice, LANGUAGE, save_language
from localcut import NAME, VERSION, caption_font, ffmpeg_path
from brand import BG, PANEL, FIELD, BORDER, TEXT, MUTED, MINT, ACCENT, header_badge, window_icon, set_app_identity
from project_paths import resolve_project_media, portable_project_data
FF=ffmpeg_path()
W,H=1920,1080
FLAGS=getattr(subprocess,'CREATE_NO_WINDOW',0)
def run(args):
 p=subprocess.run([FF,'-hide_banner','-loglevel','error','-y',*map(str,args)],capture_output=True,creationflags=FLAGS)
 if p.returncode: raise RuntimeError(p.stderr.decode(errors='replace')[-3000:])
def probe(p):
 r=subprocess.run([FF,'-hide_banner','-i',str(p)],capture_output=True,creationflags=FLAGS).stderr.decode(errors='replace')
 m=re.search(r'Duration: (\d+):(\d+):([\d.]+)',r)
 return (int(m[1])*3600+int(m[2])*60+float(m[3]) if m else 0, 'Audio:' in r)
def fontpath():
 return caption_font()
def photo_rgb(path):
 with Image.open(path) as source:
  im=ImageOps.exif_transpose(source)
  alpha=im.convert('RGBA').getchannel('A') if 'A' in im.getbands() or 'transparency' in im.info else None
  profile=im.info.get('icc_profile')
  if profile:
   try:
    base=im if im.mode in ('RGB','CMYK','LAB','L') else im.convert('RGB')
    rgb=ImageCms.profileToProfile(base,ImageCms.ImageCmsProfile(io.BytesIO(profile)),ImageCms.createProfile('sRGB'),outputMode='RGB')
   except (OSError,ValueError,ImageCms.PyCMSError) as exc:
    warnings.warn(f'ICC 변환 실패: {path}: {exc}');rgb=im.convert('RGB')
  else:rgb=im.convert('RGB')
  if alpha is not None:
   bg=Image.new('RGB',rgb.size);bg.paste(rgb,mask=alpha);rgb=bg
  return rgb

def caption_layer(text,s,W,H):
 scale=H/1080; im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im)
 if not text.strip():return im,0
 size=max(12,round(int(s.get('caption_size',48))*scale));f=ImageFont.truetype(fontpath(),size)
 lines=[]
 for line in text.splitlines():
  while d.textlength(line,font=f)>W-160*scale:
   n=len(line)
   while n>1 and d.textlength(line[:n],font=f)>W-160*scale:n-=1
   lines.append(line[:n]);line=line[n:]
  lines.append(line)
 step=round(size*1.3); band=step*len(lines)+round(110*scale)
 if band>H*.8:raise ValueError('자막이 너무 깁니다. 글자 크기를 줄이세요.')
 separate=s.get('caption_mode')=='별도 하단 영역' and s.get('kind')=='사진'
 pos='하단' if separate else s.get('caption_position','하단')
 y=round(70*scale) if pos=='상단' else (H-step*len(lines))//2 if pos=='중앙' else H-round(70*scale)-step*len(lines)
 d.rounded_rectangle((round(45*scale),y-round(15*scale),W-round(45*scale),y+step*len(lines)+round(30*scale)),radius=round(15*scale),fill=(0,0,0,round(255*float(s.get('caption_opacity',65))/100)))
 for line in lines:d.text((W/2,y),line,font=f,anchor='mt',fill='white');y+=step
 return im,band if separate else 0

def photo_canvas(s,W,H,band=0):
 available=H-band;ratio=float(s.get('photo_scale',100))/100
 im=ImageOps.contain(photo_rgb(s['path']),(max(1,round(W*ratio)),max(1,round(available*ratio))),method=Image.Resampling.LANCZOS)
 pos=s.get('photo_position','중앙');y=0 if pos=='상단' else available-im.height if pos=='하단' else (available-im.height)//2
 bg=Image.new('RGB',(W,H));bg.paste(im,((W-im.width)//2,y));return bg

def is_still(s): return s['kind'] in ('사진','메시지')
def card_image(s,W=1920,H=1080):
 scale=H/1080
 im=Image.new('RGB',(W,H),s.get('background','#131922'));d=ImageDraw.Draw(im)
 for text,y,size,color in [(s.get('title',''),470 if s.get('subtitle') else 540,int(s.get('title_size',64)),s.get('title_color','white')),(s.get('subtitle',''),610,int(s.get('subtitle_size',42)),s.get('subtitle_color','#d9c49b'))]:
  if not text:continue
  text='\n'.join('\n'.join(textwrap.wrap(line,30)) if line.strip() else '' for line in text.split('\n'))
  size=round(size*scale);y=round(y*scale);f=ImageFont.truetype(fontpath(),size)
  while size>16 and (d.multiline_textbbox((0,0),text,font=f)[2]>W-round(160*H/1080) or d.multiline_textbbox((0,0),text,font=f)[3]>H-round(180*scale)):
   size-=2;f=ImageFont.truetype(fontpath(),size)
  d.multiline_text((W/2,y),text,font=f,fill=color,anchor='mm',align='center',spacing=round(15*scale))
 return im
def migrate(d):
 if 'scenes' in d and isinstance(d.get('music'),list):return d['scenes'],d['music'],False
 if d.get('version')!=1:raise ValueError('지원하지 않는 프로젝트 형식')
 names=sorted(d['selected'],key=str.lower);n=len(names)
 if not n:raise ValueError('선택된 사진이 없습니다.')
 mids=[x.strip() for x in d['middle'][:int(d['midcount'])] if x.strip()];ends=[(x,t) for x,t in zip(d['ending'],[5,6,7,5]) if x.strip()]
 seconds=int(d['duration']);frames=(seconds-5-4*len(mids)-sum(t for _,t in ends))*30
 if frames<n:raise ValueError('영상 길이가 너무 짧습니다.')
 base,extra=divmod(frames,n);sc=[]
 def card(text,t,sub=''):sc.append(dict(path='',kind='메시지',duration=t,caption='',fade=True,title=text,subtitle=sub))
 card(d['title'],5,d['subtitle']);positions=[n*j//(len(mids)+1) for j in range(1,len(mids)+1)]
 for i,name in enumerate(names):
  for pos,text in zip(positions,mids):
   if i==pos:card(text,4)
  sc.append(dict(path=str(Path(d['folder'])/name),kind='사진',duration=(base+(i<extra))/30,caption='',fade=True))
 for text,t in ends:card(text,t)
 cursor=0
 for scene in sc:
  dur=scene['duration'];caps=[]
  for a,b,txt,pos,size,color in d.get('captions',[]):
   lo=max(0,round(a*30)-cursor);hi=min(round(dur*30),round(b*30)-cursor)
   if hi>lo:caps.append([lo/30,hi/30,txt,pos,size,color])
  scene['timed_captions']=caps;cursor+=round(dur*30)
 mu=[dict(path=d['music'],start=0,end=seconds,volume=100,duck=15)] if d.get('music') else []
 return sc,mu,True

def timed_overlay(c,path,W=1920,H=1080):
 scale=H/1080
 a,b,txt,pos,size,color=c;im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im);f=ImageFont.truetype(fontpath(),size)
 lines='\n'.join(textwrap.wrap(txt,width=max(12,int(1600/size)),break_long_words=True))
 size=round(size*scale);f=ImageFont.truetype(fontpath(),size)
 while d.multiline_textbbox((0,0),lines,font=f,stroke_width=3)[2]>W-round(100*scale) and size>16:
  size-=2;f=ImageFont.truetype(fontpath(),size)
 d.multiline_text((W/2,round({'상단':120,'중앙':540,'하단':920}[pos]*scale)),lines,font=f,fill=color,anchor='mm',align='center',spacing=round(10*scale),stroke_width=round(3*scale),stroke_fill='black');im.save(path)
def render(scenes,music,out,notify=lambda x:None,resolution=(1920,1080),crf=14,preset="medium"):
 W,H=resolution
 if resolution not in ((1920,1080),(2560,1440),(3840,2160)) or crf not in (19,16,14,10) or preset not in ("veryfast","medium","slow"):raise ValueError("출력 설정 오류")
 if not scenes:raise ValueError('장면을 추가하세요.')
 if Path(out).exists():raise ValueError('새 출력 파일명을 지정하세요.')
 for s in scenes+music:
  if s.get('kind')!='메시지' and not Path(s['path']).is_file():raise ValueError('파일 없음: '+s['path'])
 with tempfile.TemporaryDirectory(prefix='localcut_') as td:
  t=Path(td); parts=[]; durations=[]; cursor=0; interviews=[]
  for i,s in enumerate(scenes):
   notify(f'장면 {i+1}/{len(scenes)} 변환 중'); photo=is_still(s); dur=float(s['duration']) if photo else probe(s['path'])[0]
   if dur<=0:raise ValueError('재생 시간 오류: '+s['path'])
   dur=round(dur*30)/30; durations.append(dur)
   if not photo:interviews.append((cursor,cursor+dur))
   cursor+=dur; dest=t/f's{i:04}.mp4'; parts.append(dest); ov=t/'caption.png';layer,band=caption_layer(s.get('caption',''),s,W,H);layer.save(ov)
   if photo:
    im=card_image(s,W,H) if s['kind']=='메시지' else photo_canvas(s,W,H,band); bg=Image.new('RGB',(W,H));bg.paste(im,((W-im.width)//2,(H-im.height)//2));bg.save(t/'photo.png'); inp=['-loop','1','-framerate','30','-i',t/'photo.png']; audio=False
   else:inp=['-i',s['path']];audio=probe(s['path'])[1]
   inp+=['-i',ov]
   if not audio:inp+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
   vf=f'[0:v]scale={W}:{H}:flags=lanczos:out_color_matrix=bt709:out_range=tv:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[v];[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[cap];[v][cap]overlay=0:0'
   if s.get('fade'):vf+=f',fade=t=in:st=0:d={min(.35,dur/3)},fade=t=out:st={max(0,dur-min(.35,dur/3))}:d={min(.35,dur/3)}'
   vf+='[v0]'; prev='v0'
   for k,c in enumerate(s.get('timed_captions',[])):
    layer=t/f'timed{k}.png';timed_overlay(c,layer,W,H);ix=3+k if not audio else 2+k;inp+=['-i',layer];nxt=f'vc{k}';vf+=f";[{ix}:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[tc{k}];[{prev}][tc{k}]overlay=0:0:enable='gte(t,{c[0]})*lt(t,{c[1]})'[{nxt}]";prev=nxt
   vf+=f';[{prev}]null[outv]';run([*inp,'-filter_complex_threads','2','-filter_complex',vf,'-map','[outv]','-map','0:a:0' if audio else '2:a:0','-af','aresample=48000,apad','-t',dur,'-c:v','libx264','-preset',preset,'-crf',crf,'-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-threads','4','-c:a','aac','-b:a','192k','-ar','48000','-ac','2',dest])
  listing=t/'list.txt';listing.write_text(''.join(f"file '{p.name}'\n" for p in parts),encoding='utf8'); joined=t/'joined.mp4';notify('장면 연결 중');run(['-f','concat','-safe','0','-i',listing,'-c','copy',joined])
  final=t/'final.mp4'
  if music:
   args=['-i',joined]; filters=[]; labels=['[0:a]']
   for j,m in enumerate(music,1):
    start=float(m['start']);end=min(cursor,float(m['end']));vol=float(m['volume'])/100;duck=float(m['duck'])/100
    if start<0 or end<=start or not 0<=vol<=1 or not 0<=duck<=1:raise ValueError('BGM 시간 또는 볼륨 오류')
    args+=['-stream_loop','-1','-i',m['path']]; length=end-start; f=min(1,length/3)
    expr='+'.join(f'between(t,{max(0,a-start):.3f},{b-start:.3f})' for a,b in interviews if b>start and a<end) or '0'
    filters.append(f"[{j}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={length},asetpts=PTS-STARTPTS,volume='{vol}*if(gt({expr},0),{duck},1)':eval=frame,afade=t=in:d={f},afade=t=out:st={length-f}:d={f},adelay={round(start*1000)}:all=1[m{j}]");labels.append(f'[m{j}]')
   filters.append(''.join(labels)+f'amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.95:latency=1[a]');notify('BGM 믹싱 중');run([*args,'-filter_complex',';'.join(filters),'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',final])
  else:final=joined
  with open(out,'xb') as dst,open(final,'rb') as src:shutil.copyfileobj(src,dst)
  notify('완료: '+str(out))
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

def auto_xscroll(tree,bar):
 def update(first,last):
  bar.set(first,last)
  if float(first)<=0.0001 and float(last)>=0.9999:
   if bar.winfo_manager():bar.grid_remove()
  elif not bar.winfo_manager():bar.grid()
 tree.configure(xscrollcommand=update)

def module_header(window,title,subtitle=''):
 header=ttk.Frame(window,style='Header.TFrame',padding=(12,8))
 header.pack(fill='x')
 header.brand=header_badge(header,36)
 ttk.Label(header,image=header.brand,style='Header.TLabel').pack(side='left',padx=(0,8))
 names=ttk.Frame(header,style='Header.TFrame');names.pack(side='left')
 ttk.Label(names,text=tr(title),style='Header.TLabel').pack(anchor='w')
 if subtitle:ttk.Label(names,text=tr(subtitle),style='HeaderMuted.TLabel').pack(anchor='w')
 return header

def scroll_panel(parent):
 outer=ttk.Frame(parent);outer.pack(fill='both',expand=True)
 canvas=tk.Canvas(outer,bg=BG,highlightthickness=0,bd=0)
 sb=ttk.Scrollbar(outer,orient='vertical',command=canvas.yview);sb.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True);canvas.configure(yscrollcommand=sb.set)
 body=ttk.Frame(canvas);item=canvas.create_window(0,0,window=body,anchor='nw')
 body.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
 canvas.bind('<Configure>',lambda e:canvas.itemconfigure(item,width=e.width))
 def wheel(e):
  canvas.yview_scroll(-1 if getattr(e,'num',0)==4 or getattr(e,'delta',0)>0 else 1,'units');return 'break'
 def bind_children(w):
  if not isinstance(w,tk.Text):
   for event in ('<MouseWheel>','<Button-4>','<Button-5>'):w.bind(event,wheel,add='+')
  for child in w.winfo_children():bind_children(child)
 parent.after_idle(lambda:bind_children(outer) if outer.winfo_exists() else None)
 return body

class App:
 def __init__(self,root):
  setup_theme(root);self.r=root;root.title(tr(f'{NAME} | {VERSION}'))
  sw,sh=root.winfo_screenwidth(),root.winfo_screenheight()
  root.geometry(f'{min(1360,max(820,sw-80))}x{min(820,max(570,sh-110))}')
  root.minsize(min(820,max(640,sw-40)),min(560,max(440,sh-100)))
  root.columnconfigure(0,weight=1);root.rowconfigure(2,weight=1)
  self.scenes=[];self.music=[];self.busy=False;self.selected=None;self.drag=None
  self.editor_window=None;self.smart_window=None;self.preview_source=None;self._preview_size=None
  self.status=tk.StringVar(value=tr('준비'))
  # In-app header eliminates the light native menu strip without replacing the
  # native window caption or losing any commands from the old Tools menu.
  header=ttk.Frame(root,style='Header.TFrame',padding=(12,6));header.grid(row=0,column=0,sticky='ew')
  self.brand_image=header_badge(header,38)
  ttk.Label(header,image=self.brand_image,style='Header.TLabel').pack(side='left')
  identity=ttk.Frame(header,style='Header.TFrame');identity.pack(side='left',padx=(7,14))
  ttk.Label(identity,text=tr(NAME),style='Header.TLabel').pack(anchor='w')
  ttk.Label(identity,text=tr(VERSION),style='HeaderMuted.TLabel').pack(anchor='w')
  tools=tk.Menu(root,tearoff=False,background=PANEL,foreground=TEXT,activebackground=ACCENT,activeforeground='white')
  tools.add_command(label=tr('인터뷰 영상 편집기 열기'),command=self.open_editor)
  tools.add_command(label=tr('AI 인터뷰 자동 축약'),command=self.open_smart)
  tools.add_separator();tools.add_command(label=tr('사진 / 자막 배치 설정'),command=self.layout_dialog)
  language=tk.Menu(tools,tearoff=False,background=PANEL,foreground=TEXT,activebackground=ACCENT,activeforeground='white')
  language.add_command(label='한국어 (KO)',command=lambda:self.change_language('ko'))
  language.add_command(label='English (EN)',command=lambda:self.change_language('en'))
  tools.add_cascade(label=tr('언어 / Language'),menu=language)
  tools_button=ttk.Menubutton(header,text=tr('도구'),menu=tools);tools_button.pack(side='right',padx=(6,0))
  ttk.Button(header,text=tr('AI 축약'),command=self.open_smart,style='Accent.TButton').pack(side='right',padx=3)
  ttk.Button(header,text=tr('인터뷰 편집'),command=self.open_editor).pack(side='right',padx=3)
  self.summary=tk.StringVar(value=tr('장면 {scenes}개 · BGM {music}곡 · {minutes:02}:{seconds:02}',scenes=0,music=0,minutes=0,seconds=0))
  ttk.Label(header,textvariable=self.summary,style='HeaderMuted.TLabel').pack(side='left',fill='x',expand=True)

  # Reflow toolbar to one row on wide desktops or two compact rows on laptops.
  bar=ttk.Frame(root,padding=(10,5));bar.grid(row=1,column=0,sticky='ew')
  self.toolbar_buttons=[]
  for title,fn,style in [
   ('＋ 사진/영상 추가',self.add,'Accent.TButton'),('▣ 인트로',lambda:self.message_dialog('intro'),'TButton'),
   ('◆ 중간 메시지',lambda:self.message_dialog('middle'),'TButton'),('■ 마지막 메시지',lambda:self.message_dialog('end'),'TButton'),
   ('✎ 메시지 수정',lambda:self.message_dialog('edit'),'TButton'),('↑ 위로',lambda:self.move(-1),'TButton'),
   ('↓ 아래로',lambda:self.move(1),'TButton'),('× 삭제',self.delete,'Danger.TButton')]:
   self.toolbar_buttons.append(ttk.Button(bar,text=tr(title),command=fn,style=style))
  self._toolbar_cols=0
  def reflow(event=None):
   width=bar.winfo_width()
   need=8*(max(w.winfo_reqwidth() for w in self.toolbar_buttons)+8)+20
   cols=8 if width>=need else 4
   if cols==self._toolbar_cols:return
   self._toolbar_cols=cols
   for col in range(8):bar.columnconfigure(col,weight=1 if col<cols else 0,uniform='actions' if col<cols else '')
   for index,widget in enumerate(self.toolbar_buttons):
    widget.grid(row=index//cols,column=index%cols,sticky='ew',padx=3,pady=2)
  reflow();bar.bind('<Configure>',reflow,add='+')

  # Grid assigns only the central workspace stretchable height. The footer is
  # always in its own row, including on shorter displays and at high DPI.
  footer=ttk.Frame(root,style='Footer.TFrame',padding=(10,5));footer.grid(row=3,column=0,sticky='ew')
  footer.columnconfigure(0,weight=1)
  ttk.Label(footer,textvariable=self.status,style='Status.TLabel').grid(row=0,column=0,sticky='ew')
  actions=ttk.Frame(footer,style='Footer.TFrame');actions.grid(row=0,column=1,sticky='e')
  ttk.Button(actions,text=tr('프로젝트 저장'),command=self.save).pack(side='left',padx=3)
  ttk.Button(actions,text=tr('불러오기'),command=self.load).pack(side='left',padx=3)
  self.export_button=ttk.Button(actions,text=tr('▶ MP4 출력'),command=self.export,style='Accent.TButton');self.export_button.pack(side='left',padx=3)
  self.export_progress=ttk.Progressbar(footer,mode='determinate')
  self.export_progress.grid(row=1,column=0,columnspan=2,sticky='ew',pady=(4,0));self.export_progress.grid_remove()
  root.bind('<Control-s>',lambda e:self.save());root.bind('<Control-o>',lambda e:self.load());root.bind('<Control-Shift-E>',lambda e:self.export())

  split=tk.PanedWindow(root,orient='vertical',bg=BORDER,sashwidth=8,sashrelief='flat',showhandle=True,handlesize=6,opaqueresize=True,bd=0);split.grid(row=2,column=0,sticky='nsew',padx=10,pady=(0,5));self.vertical_split=split
  pane=ttk.Panedwindow(split,orient='horizontal');split.add(pane,minsize=120,stretch='always')
  left=ttk.Frame(pane,padding=(0,0,5,0));right_frame=ttk.Frame(pane,padding=(5,0,0,0));pane.add(left,weight=3);pane.add(right_frame,weight=2)
  left.columnconfigure(0,weight=1);left.rowconfigure(1,weight=1)
  ttk.Label(left,text=tr('장면 목록'),style='Section.TLabel').grid(row=0,column=0,sticky='w',pady=(3,6))
  self.tree=ttk.Treeview(left,columns=('start','kind','name','dur','caption'),show='headings',selectmode='extended',height=6)
  for c,l,w,m,stretch in [('start','시작',65,55,False),('kind','종류',80 if LANGUAGE=='en' else 65,55,False),('name','파일 / 메시지',210,110,True),('dur','초',60,45,False),('caption','자막',200,100,True)]:
   self.tree.heading(c,text=tr(l));self.tree.column(c,width=w,minwidth=m,stretch=stretch,anchor='center' if c in ('start','kind','dur') else 'w')
  sb=ttk.Scrollbar(left,orient='vertical',command=self.tree.yview);sb.grid(row=1,column=1,sticky='ns')
  sx=ttk.Scrollbar(left,orient='horizontal',command=self.tree.xview);sx.grid(row=2,column=0,sticky='ew')
  self.tree.configure(yscrollcommand=sb.set);auto_xscroll(self.tree,sx);self.tree.grid(row=1,column=0,sticky='nsew')
  self.tree.bind('<<TreeviewSelect>>',self.select);self.tree.bind('<ButtonPress-1>',self.dragstart,add='+');self.tree.bind('<ButtonRelease-1>',self.dragend,add='+');self.tree.bind('<B1-Motion>',self.dragmotion);self.tree.bind('<Control-a>',self.selectall);self.tree.bind('<Control-A>',self.selectall);self.tree.bind('<Double-Button-1>',self.edit_message_click);self.tree.bind('<F2>',lambda e:self.message_dialog('edit'));self.tree.bind('<Button-3>',self.message_context)

  preview_head=ttk.Frame(right_frame);preview_head.pack(fill='x',pady=(3,6))
  ttk.Label(preview_head,text=tr('미리보기 · 장면 설정'),style='Section.TLabel').pack(side='left')
  self.preview_height=tk.DoubleVar(value=150)
  size=ttk.Frame(preview_head);size.pack(side='right')
  ttk.Label(size,text=tr('크기'),style='Muted.TLabel').pack(side='left',padx=(2,5))
  ttk.Scale(size,from_=90,to=300,variable=self.preview_height,length=90,command=lambda _:self.resize_preview()).pack(side='left')
  right=scroll_panel(right_frame)
  preview_frame=ttk.Frame(right);preview_frame.pack(fill='x',padx=4,pady=(0,5))
  self.preview=ttk.Label(preview_frame,text=tr('장면을 선택하세요'),style='Preview.TLabel',anchor='center')
  self.preview.pack(fill='x')
  preview_frame.bind('<Configure>',self.resize_preview,add='+')
  ttk.Button(right,text=tr('원본 재생 / 열기'),command=self.open_scene).pack(fill='x',padx=4,pady=(0,5))
  timing=ttk.Frame(right);timing.pack(fill='x',padx=4,pady=4);ttk.Label(timing,text=tr('재생 시간 (초)')).pack(side='left');self.dur=ttk.Entry(timing,width=10);self.dur.pack(side='right')
  ttk.Label(right,text=tr('자막 (줄바꿈 가능)')).pack(anchor='w',padx=4,pady=(4,2))
  self.cap=tk.Text(right,height=4,width=24,wrap='word');self.cap.pack(fill='x',padx=4)
  self.fade=tk.BooleanVar();ttk.Checkbutton(right,text=tr('장면 시작/끝 페이드 (검정)'),variable=self.fade).pack(anchor='w',padx=4,pady=5)
  ttk.Button(right,text=tr('장면 설정 적용'),command=self.apply,style='Accent.TButton').pack(fill='x',padx=4,pady=(0,5))
  ttk.Button(right,text=tr('사진 / 자막 배치 설정'),command=self.layout_dialog).pack(fill='x',padx=4,pady=2)
  ttk.Button(right,text=tr('메시지 내용 / 디자인 수정'),command=lambda:self.message_dialog('edit')).pack(fill='x',padx=4,pady=2)
  ttk.Button(right,text=tr('이전 버전 시간 지정 자막 수정'),command=self.edit_timed).pack(fill='x',padx=4,pady=(2,6))

  b=ttk.Frame(split,padding=(0,4,0,0));split.add(b,minsize=92,height=140,stretch='never')
  b.columnconfigure(0,weight=1);b.rowconfigure(1,weight=1)
  music_header=ttk.Frame(b);music_header.grid(row=0,column=0,columnspan=2,sticky='ew',pady=(0,4))
  ttk.Label(music_header,text=tr('BGM 트랙'),style='Section.TLabel').pack(side='left')
  ttk.Label(music_header,text=tr(' · 인터뷰 구간 자동 감쇠'),style='Muted.TLabel').pack(side='left')
  bb=ttk.Frame(music_header);bb.pack(side='right')
  ttk.Button(bb,text=tr('＋ 추가'),command=self.addmusic).pack(side='left',padx=2);ttk.Button(bb,text=tr('수정'),command=self.editmusic).pack(side='left',padx=2);ttk.Button(bb,text=tr('삭제'),command=self.delmusic,style='Danger.TButton').pack(side='left',padx=2)
  self.mt=ttk.Treeview(b,columns=('name','start','end','vol','duck'),show='headings',height=2,selectmode='browse')
  for c,l,w,stretch in [('name','곡',260,True),('start','시작 초',100,False),('end','종료 초',100,False),('vol','볼륨 %',100,False),('duck','인터뷰 중 비율 %',145,True)]:
   self.mt.heading(c,text=tr(l));self.mt.column(c,width=w,minwidth=75,stretch=stretch,anchor='w' if c=='name' else 'center')
  ms=ttk.Scrollbar(b,orient='vertical',command=self.mt.yview);ms.grid(row=1,column=1,sticky='ns');mx=ttk.Scrollbar(b,orient='horizontal',command=self.mt.xview);mx.grid(row=2,column=0,sticky='ew')
  self.mt.configure(yscrollcommand=ms.set);auto_xscroll(self.mt,mx);self.mt.grid(row=1,column=0,sticky='nsew')
  self.mt.bind('<Double-Button-1>',lambda e:self.editmusic() if self.mt.identify_row(e.y) else None)
  def initial_music_height():
   if split.winfo_height()<250:return
   # Fit the header + two table rows. Horizontal scrollbar only if required.
   extra=mx.winfo_reqheight() if mx.winfo_manager() else 0
   height=music_header.winfo_reqheight()+self.mt.winfo_reqheight()+extra+10
   height=min(height,max(92,round(split.winfo_height()*.38)))
   split.sash_place(0,0,max(120,split.winfo_height()-height-8))
  root.after(120,initial_music_height)
  root.protocol('WM_DELETE_WINDOW',self.close)
  self.refresh()
 def resize_preview(self,event=None):
  if self.preview_source is None:return
  width=max(100,min(600,self.preview.master.winfo_width()-16))
  target=(width,max(90,round(self.preview_height.get())))
  if target==self._preview_size:return
  self._preview_size=target
  image=self.preview_source.copy();image.thumbnail(target,Image.Resampling.LANCZOS)
  self.pic=ImageTk.PhotoImage(image,master=self.r);self.preview.configure(image=self.pic,text=tr(''))
 def change_language(self,language):
  try:
   save_language(language)
   messagebox.showinfo(tr('언어 설정'),tr('언어 변경을 저장했습니다. 현재 프로젝트를 저장한 뒤 앱을 다시 실행하면 적용됩니다.'),parent=self.r)
  except Exception as e:messagebox.showerror(tr('언어 설정 저장 실패'),str(e),parent=self.r)
 def close(self):
  if self.busy:
   messagebox.showinfo(tr('출력 중'),event_text('MP4 출력이 끝난 후 프로그램을 닫아 주세요.'),parent=self.r);return
  self.r.destroy()
 def open_smart(self):
  import smart_editor
  if self.smart_window is not None and self.smart_window.winfo_exists():
   self.smart_window.lift();return
  self.smart_window=smart_editor.open_window(self.r)
 def open_editor(self):
  import editor
  if self.editor_window is not None and self.editor_window.winfo_exists():
   self.editor_window.deiconify();self.editor_window.lift();return
  self.editor_window=editor.open_window(self.r)
 def refresh(self,idx=None):
  self.tree.delete(*self.tree.get_children());total=0
  self.tree.tag_configure('even',background=FIELD);self.tree.tag_configure('odd',background=PANEL);self.tree.tag_configure('message',foreground=MINT);self.tree.tag_configure('video',foreground='#B3D8F2')
  for i,s in enumerate(self.scenes):self.tree.insert('', 'end',iid=str(i),tags=('even' if i%2==0 else 'odd','message' if s['kind']=='메시지' else 'video' if s['kind']=='인터뷰' else 'photo'),values=(f'{int(total)//60}:{int(total)%60:02}',tr(s['kind']),(s.get('title','').replace('\n',' / ') if s['kind']=='메시지' else Path(s['path']).name),round(s['duration'],2),(s['caption'] or ' / '.join(c[2] for c in s.get('timed_captions',[]))).replace('\n',' ')));total+=s['duration']
  self.mt.delete(*self.mt.get_children())
  for i,m in enumerate(self.music):self.mt.insert('','end',iid=str(i),values=(Path(m['path']).name,m['start'],m['end'],m['volume'],m['duck']))
  self.summary.set(tr('장면 {scenes}개 · BGM {music}곡 · {minutes:02}:{seconds:02}',scenes=len(self.scenes),music=len(self.music),minutes=int(total)//60,seconds=int(total)%60))
  if not self.busy:self.status.set(tr('전체 재생 시간 {minutes}분 {seconds}초 ({total:.1f}초)',minutes=int(total)//60,seconds=int(total)%60,total=total))
  if idx is not None:
   ids=[idx] if isinstance(idx,int) else idx;ids=[str(i) for i in ids if 0<=i<len(self.scenes)]
   if ids:self.tree.selection_set(ids);self.tree.focus(ids[0]);self.tree.see(ids[0])
 def indices(self):return sorted(map(int,self.tree.selection()))
 def idx(self):
  ids=self.indices();return ids[0] if len(ids)==1 else None
 def selectall(self,e=None):
  self.tree.selection_set(self.tree.get_children());return 'break'
 def add(self):
  for p in filedialog.askopenfilenames(filetypes=localized_types([('미디어','*.jpg *.jpeg *.png *.webp *.bmp *.mp4 *.mov *.mkv')])):
   photo=Path(p).suffix.lower() in ('.jpg','.jpeg','.png','.webp','.bmp');d=4 if photo else probe(p)[0]
   if d:self.scenes.append(dict(path=p,kind='사진' if photo else '인터뷰',duration=d,caption='',fade=False))
  self.refresh()
 def select(self,e=None):
  i=self.idx();
  if i is None:
   self.preview_source=None;self._preview_size=None;self.preview.configure(image='',text=tr('장면을 선택하세요') if not self.indices() else tr('{count}개 선택 — 순서 이동 가능',count=len(self.indices())));self.fade.set(False);self.dur.configure(state='normal');self.dur.delete(0,'end');self.cap.delete('1.0','end');return
  s=self.scenes[i];self.dur.configure(state='normal');self.dur.delete(0,'end');self.dur.insert(0,str(s['duration']));self.cap.delete('1.0','end');self.cap.insert('1.0',s['caption']);self.fade.set(s['fade']);self.dur.configure(state='normal' if is_still(s) else 'readonly')
  try:
   if s['kind']=='메시지':im=card_image(s)
   elif s['kind']=='사진':
    layer,band=caption_layer(s.get('caption',''),s,1920,1080);im=photo_canvas(s,1920,1080,band);im.paste(layer,mask=layer.getchannel('A'))
   else:
    with tempfile.TemporaryDirectory() as td:
     p=Path(td)/'preview.jpg';run(['-i',s['path'],'-frames:v','1','-vf','scale=480:-2',p]);im=Image.open(p).copy()
   self.preview_source=im;self._preview_size=None;self.resize_preview()
  except Exception:self.preview_source=None;self._preview_size=None;self.preview.configure(image='',text=tr('미리보기 불가'))
 def apply(self):
  i=self.idx();
  if i is None:return
  try:
   s=self.scenes[i];d=float(self.dur.get()) if is_still(s) else s['duration'];assert d>=0.1;s.update(duration=d,caption=self.cap.get('1.0','end-1c'),fade=self.fade.get());self.refresh(i)
  except Exception:messagebox.showerror(tr('오류'),event_text('재생 시간을 확인하세요.'))
 def layout_dialog(self):
  ids=[i for i in self.indices() if self.scenes[i]['kind']=='사진']
  if not ids:messagebox.showinfo(tr('사진 배치'),event_text('사진을 하나 이상 선택하세요.'));return
  win=tk.Toplevel(self.r);dark_titlebar(win);win.title(tr('사진 / 자막 배치 설정'));win.transient(self.r);win.grab_set()
  first=self.scenes[ids[0]];fields={};checks={}
  specs=[('caption_mode','자막 배치','기존 오버레이',['기존 오버레이','별도 하단 영역']),('caption_position','자막 위치','하단',['상단','중앙','하단']),('photo_scale','사진 크기 (%)',100,None),('photo_position','사진 위치','중앙',['상단','중앙','하단']),('caption_size','자막 크기 (FHD 기준)',48,None),('caption_opacity','자막 배경 불투명도 (%)',65,None)]
  ttk.Label(win,text=tr('사진 {count}장 선택 · 체크한 항목만 적용',count=len(ids))).pack(padx=12,pady=8)
  for key,label,default,options in specs:
   row=ttk.Frame(win);row.pack(fill='x',padx=12,pady=3);v=Choice(win,options,str(first.get(key,default))) if options else tk.StringVar(value=str(first.get(key,default)));fields[key]=v;check=tk.BooleanVar(value=len(ids)==1 or key=='caption_mode');checks[key]=check
   ttk.Checkbutton(row,text=tr(label),variable=check).pack(side='left')
   widget=ttk.Combobox(row,textvariable=v.var,values=v.display,state='readonly',width=22) if options else ttk.Entry(row,textvariable=v,width=20);widget.pack(side='right')
  def ok():
   try:
    vals={k:v.get() for k,v in fields.items() if checks[k].get()}
    for k,lo,hi in [('photo_scale',10,100),('caption_size',16,100),('caption_opacity',0,100)]:
     if k in vals:
      vals[k]=int(vals[k]);assert lo<=vals[k]<=hi
    for i in ids:
     trial=dict(self.scenes[i],**vals);caption_layer(trial.get('caption',''),trial,1920,1080)
    for i in ids:self.scenes[i].update(vals)
    self.refresh(ids);win.destroy()
   except Exception as e:messagebox.showerror(tr('설정 오류'),event_text(str(e) or '숫자 범위를 확인하세요.'),parent=win)
  ttk.Label(win,text=tr('별도 하단 영역은 자막 위치를 하단으로 고정합니다.')).pack(padx=12,pady=5)
  ttk.Button(win,text=tr('적용'),command=ok,style='Accent.TButton').pack(pady=5);ttk.Button(win,text=tr('취소'),command=win.destroy).pack(pady=5)
 def message_context(self,e):
  row=self.tree.identify_row(e.y)
  if row and self.scenes[int(row)]['kind']=='메시지':
   self.tree.selection_set(row);self.tree.focus(row);self.message_dialog('edit')
  return 'break'
 def edit_message_click(self,e):
  row=self.tree.identify_row(e.y)
  if row and self.scenes[int(row)]['kind']=='메시지':
   self.drag=None;self.tree.selection_set(row);self.tree.focus(row);self.message_dialog('edit');return 'break'
 def message_dialog(self,mode):
  i=self.idx()
  if mode in ('middle','edit') and len(self.indices())>1:
   messagebox.showinfo(tr('메시지'),event_text('기준 장면 하나만 선택하세요.'));return
  if mode=='edit' and (i is None or self.scenes[i]['kind']!='메시지'):
   messagebox.showinfo(tr('메시지'),event_text('메시지 장면을 선택하세요.'));return
  scene=dict(self.scenes[i]) if mode=='edit' else dict(path='',kind='메시지',duration=5 if mode!='middle' else 4,caption='',fade=True,title=tr(''),subtitle='',background='#131922',title_color='#ffffff',subtitle_color='#d9c49b',title_size=64,subtitle_size=42)
  win=tk.Toplevel(self.r);dark_titlebar(win);win.title(tr('기존 메시지 수정' if mode=='edit' else '메시지 추가'));win.transient(self.r);win.resizable(True,True);win.geometry(f'{min(650,win.winfo_screenwidth()-80)}x{min(650,win.winfo_screenheight()-100)}');win.grab_set()
  buttons=ttk.Frame(win);buttons.pack(side='bottom',fill='x',pady=4);body=scroll_panel(win)
  texts={};entries={};colors={}
  for key,label in [('title','메인 메시지'),('subtitle','보조 메시지 (선택)')]:
   ttk.Label(body,text=tr(label)).pack();w=tk.Text(body,width=52,height=3);w.insert('1.0',scene.get(key,''));w.pack(padx=10);texts[key]=w
  for key,label,default in [('duration','표시 시간 (초)',5),('title_size','메인 글자 크기',64),('subtitle_size','보조 글자 크기',42)]:
   row=ttk.Frame(body);row.pack(fill='x',padx=10);ttk.Label(row,text=tr(label)).pack(side='left');e=ttk.Entry(row,width=12);e.insert(0,str(scene.get(key,default)));e.pack(side='right');entries[key]=e
  for key,label,default in [('background','배경색','#131922'),('title_color','메인 글자색','#ffffff'),('subtitle_color','보조 글자색','#d9c49b')]:
   row=ttk.Frame(body);row.pack(fill='x',padx=10);ttk.Label(row,text=tr(label)).pack(side='left');v=tk.StringVar(value=scene.get(key,default));colors[key]=v
   def pick(v=v):
    c=colorchooser.askcolor(color=v.get(),parent=win)[1]
    if c:v.set(c)
   ttk.Button(row,textvariable=v,command=pick).pack(side='right')
  fade=tk.BooleanVar(value=scene.get('fade',True));ttk.Checkbutton(body,text=tr('페이드 효과'),variable=fade).pack()
  def ok():
   try:
    d=float(entries['duration'].get());a=int(entries['title_size'].get());b=int(entries['subtitle_size'].get())
    if not math.isfinite(d) or d<0.1 or not 16<=a<=200 or not 16<=b<=200:raise ValueError('시간 또는 글자 크기를 확인하세요.')
    scene.update(duration=d,title_size=a,subtitle_size=b,fade=fade.get(),**{k:w.get('1.0','end-1c') for k,w in texts.items()},**{k:v.get() for k,v in colors.items()})
    if not (scene['title'].strip() or scene['subtitle'].strip()):raise ValueError('메시지를 입력하세요.')
    card_image(scene)
    if mode=='edit':pos=i;self.scenes[pos]=scene
    else:
     pos=0 if mode=='intro' else len(self.scenes) if mode=='end' or i is None else i+1
     self.scenes.insert(pos,scene)
    self.refresh(pos);self.select();win.destroy()
   except Exception as e:messagebox.showerror(tr('오류'),event_text(str(e)),parent=win)
  ttk.Button(buttons,text=tr('수정 적용' if mode=='edit' else '추가'),command=ok,style='Accent.TButton').pack(side='left',expand=True);ttk.Button(buttons,text=tr('취소'),command=win.destroy).pack(side='left',expand=True);win.bind('<Escape>',lambda e:win.destroy());texts['title'].focus_set()
 def edit_timed(self):
  i=self.idx()
  if i is None:return
  scene=self.scenes[i];caps=scene.get('timed_captions',[])
  if not caps:messagebox.showinfo(tr('자막'),event_text('이 장면에 이전 버전 시간 지정 자막이 없습니다.'));return
  win=tk.Toplevel(self.r);dark_titlebar(win);win.title(tr('이전 버전 자막 수정'));win.transient(self.r);win.grab_set();widgets=[]
  for c in caps:
   ttk.Label(win,text=f'{c[0]:.2f} ~ {c[1]:.2f} {tr("초")} / {tr(c[3])} / {c[4]}pt').pack();w=tk.Text(win,height=3,width=55);w.insert('1.0',c[2]);w.pack();widgets.append(w)
  def ok():
   for c,w in zip(caps,widgets):c[2]=w.get('1.0','end-1c')
   self.refresh(i);win.destroy()
  ttk.Button(win,text=tr('저장'),command=ok).pack()
 def move(self,n):
  ids=self.indices();chosen=set(ids)
  if not ids or (n<0 and ids[0]==0) or (n>0 and ids[-1]==len(self.scenes)-1):return
  for i in (ids if n<0 else reversed(ids)):
   j=i+n
   if j not in chosen:
    self.scenes[i],self.scenes[j]=self.scenes[j],self.scenes[i];chosen.remove(i);chosen.add(j)
  self.refresh(sorted(chosen))
 def dragstart(self,e):
  self.drag=None
  row=self.tree.identify_row(e.y)
  if not row or e.state & 0x5:return
  ids=self.indices();i=int(row);self.drag=(ids if i in ids else [i],e.x,e.y);self.dragged=False
  if i in ids and len(ids)>1:return 'break'
 def dragmotion(self,e):
  if not self.drag:return
  ids,x,y=self.drag
  if abs(e.x-x)+abs(e.y-y)>5:self.dragged=True
  if self.dragged:
   if e.y<25:self.tree.yview_scroll(-1,'units')
   elif e.y>self.tree.winfo_height()-25:self.tree.yview_scroll(1,'units')
   return 'break'
 def dragend(self,e):
  data=self.drag if hasattr(self,'drag') else None;self.drag=None
  if not data:return
  ids,x,y=data;dest=self.tree.identify_row(e.y)
  if not self.dragged:
   if dest:self.tree.selection_set(dest);self.tree.focus(dest)
   return 'break'
  if not dest:return 'break'
  j=int(dest)
  if j in ids:return 'break'
  box=self.tree.bbox(dest);boundary=j+(1 if box and e.y>=box[1]+box[3]/2 else 0)
  chosen=set(ids);block=[self.scenes[i] for i in ids];rest=[s for i,s in enumerate(self.scenes) if i not in chosen];pos=boundary-sum(i<boundary for i in ids)
  self.scenes=rest[:pos]+block+rest[pos:];self.refresh(list(range(pos,pos+len(block))));return 'break'
 def delete(self):
  ids=self.indices()
  if not ids:return
  if len(ids)>1 and not messagebox.askyesno(tr('삭제 확인'),tr('선택한 {count}개 장면을 목록에서 삭제할까요? 원본 파일은 유지됩니다.',count=len(ids))):return
  for i in reversed(ids):self.scenes.pop(i)
  self.refresh(min(ids[0],len(self.scenes)-1))
 def open_scene(self):
  i=self.idx();
  if i is not None and self.scenes[i]['kind']!='메시지':
   try:
    if os.name=='nt':os.startfile(self.scenes[i]['path'])
    else:subprocess.Popen(['xdg-open',self.scenes[i]['path']])
   except OSError as e:messagebox.showerror(tr('원본 열기 오류'),event_text(str(e)))
 def musicdialog(self,m,i=None):
  win=tk.Toplevel(self.r);dark_titlebar(win);win.title(tr('BGM 설정'));entries={}
  for k,l in [('start','시작 초'),('end','종료 초'),('volume','볼륨 %'),('duck','인터뷰 중 볼륨 비율 %')]:ttk.Label(win,text=tr(l)).pack();e=ttk.Entry(win);e.insert(0,str(m[k]));e.pack();entries[k]=e
  def ok():
   try:
    vals={k:float(e.get()) for k,e in entries.items()};assert 0<=vals['start']<vals['end'] and 0<=vals['volume']<=100 and 0<=vals['duck']<=100;m.update(vals)
    if i is None:self.music.append(m)
    else:self.music[i]=m
    self.refresh();win.destroy()
   except Exception:messagebox.showerror(tr('오류'),event_text('시간/볼륨 값을 확인하세요.'),parent=win)
  ttk.Button(win,text=tr('적용'),command=ok).pack();win.transient(self.r);win.grab_set()
 def addmusic(self):
  p=filedialog.askopenfilename(filetypes=localized_types([('음악','*.mp3 *.wav *.m4a *.flac *.aac')]));
  if p:self.musicdialog(dict(path=p,start=0,end=sum(s['duration'] for s in self.scenes),volume=25,duck=15))
 def editmusic(self):
  if self.mt.selection():i=int(self.mt.selection()[0]);self.musicdialog(dict(self.music[i]),i)
 def delmusic(self):
  if self.mt.selection():self.music.pop(int(self.mt.selection()[0]));self.refresh()
 def save(self):
  p=filedialog.asksaveasfilename(defaultextension='.json',filetypes=localized_types([('프로젝트','*.json')]));
  if p:
   try:
    target=Path(p)
    if target.exists():raise ValueError('기존 프로젝트 보존을 위해 새 파일명을 지정하세요.')
    data=portable_project_data(self.scenes,self.music,target)
    with target.open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
   except Exception as e:messagebox.showerror(tr('저장 오류'),event_text(str(e)))
 def load(self):
  p=filedialog.askopenfilename(filetypes=localized_types([('프로젝트 V1.7 / V2','*.json')]));
  if p:
   try:
    d=json.loads(Path(p).read_text(encoding='utf-8-sig'));sc,mu,legacy=migrate(d);sc,mu=resolve_project_media(sc,mu,p)
    if self.scenes and not messagebox.askyesno(tr('확인'),event_text('현재 편집 내용을 교체할까요?')):return
    missing=[x['path'] for x in sc+mu if x.get('kind')!='메시지' and not Path(x['path']).is_file()]
    self.scenes=sc;self.music=mu;self.refresh(0)
    if legacy:messagebox.showinfo(tr('이전 프로젝트 변환'),event_text('메시지와 시간 지정 자막을 장면별로 변환했습니다. 자막은 목록에 표시되며 기존 위치와 시간을 유지합니다. 새 이름으로 저장하세요.'))
    if missing:messagebox.showwarning(tr('파일 누락'),tr('아래 미디어 파일을 찾을 수 없습니다. 프로젝트 폴더 또는 원래 위치를 확인하세요.')+'\n'+'\n'.join(missing[:8]))
   except Exception as e:messagebox.showerror(tr('불러오기 오류'),event_text(str(e)))
 def export(self):
  if self.busy:return
  if not self.scenes:messagebox.showwarning(tr('출력'),event_text('장면을 추가하세요.'));return
  win=tk.Toplevel(self.r);dark_titlebar(win);win.title(tr('고화질 MP4 출력 설정'));win.transient(self.r);win.grab_set()
  res=tk.StringVar(value='4K UHD (3840 × 2160)');quality=None;speed=tk.StringVar(value='medium')
  resolutions={'FHD (1920 × 1080)':(1920,1080),'QHD (2560 × 1440)':(2560,1440),'4K UHD (3840 × 2160)':(3840,2160)}
  qualities={'표준 (CRF 19)':19,'고화질 (CRF 16)':16,'최고화질 (CRF 14)':14,'초고화질 (CRF 10)':10}
  quality=Choice(win,list(qualities),'최고화질 (CRF 14)')
  for label,var,values in [('출력 해상도',res,list(resolutions)),('압축 품질',quality.var,quality.display),('인코딩 프리셋',speed,['veryfast','medium','slow'])]:
   ttk.Label(win,text=tr(label)).pack(padx=20,pady=(12,3));ttk.Combobox(win,textvariable=var,values=values,state='readonly',width=30).pack(padx=20)
  ttk.Label(win,text=tr('Lanczos 리사이징 · H.264 · 30fps\n4K 및 slow는 처리 시간과 임시 디스크 사용량이 증가합니다.'),justify='center').pack(padx=20,pady=12)
  def go():
   settings=(resolutions[res.get()],qualities[quality.get()],speed.get());win.destroy();self.export_file(*settings)
  ttk.Button(win,text=tr('출력 파일 선택'),command=go,style='Accent.TButton').pack(pady=5);ttk.Button(win,text=tr('취소'),command=win.destroy).pack(pady=(0,10))
 def export_file(self,resolution,crf,preset):
  if self.busy:return
  p=filedialog.asksaveasfilename(defaultextension='.mp4',filetypes=localized_types([('MP4','*.mp4')]));
  if not p:return
  self.busy=True;sc=json.loads(json.dumps(self.scenes));mu=json.loads(json.dumps(self.music))
  events=queue.Queue()
  self.status.set(tr('MP4 출력 준비 중…'))
  self.export_button.configure(state='disabled',text=tr('출력 중…'))
  self.export_progress.configure(maximum=len(sc),value=0);self.export_progress.grid()
  def work():
   try:
    render(sc,mu,p,lambda x:events.put(('progress',x)),resolution,crf,preset);events.put(('done',p))
   except Exception as e:events.put(('error',str(e)))
  def poll():
   while not events.empty():
    kind,value=events.get()
    if kind=='progress':
     self.status.set(event_text(value) if not value.startswith('완료:') else tr('MP4 파일 저장 완료'))
     match=re.match(r'장면 (\d+)/(\d+) 변환 중',value)
     if match:self.export_progress.configure(value=int(match[1])-1)
     elif value.startswith(('장면 연결','BGM 믹싱','완료:')):self.export_progress.configure(value=len(sc))
    else:
     self.busy=False;self.export_button.configure(state='normal',text=tr('▶ MP4 출력'));self.export_progress.grid_remove()
     self.status.set(tr('MP4 출력 완료' if kind=='done' else 'MP4 출력 실패'))
     if kind=='done':messagebox.showinfo(tr('출력 완료'),event_text(value),parent=self.r)
     else:messagebox.showerror(tr('출력 오류'),event_text(value),parent=self.r)
     return
   if self.busy:self.r.after(100,poll)
  threading.Thread(target=work,daemon=True).start();self.r.after(100,poll)
if __name__=='__main__':
 set_app_identity();root=tk.Tk();App(root);root.mainloop()
