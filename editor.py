import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import subprocess as sp, re, threading, pathlib, tempfile, os, queue
from i18n import tr, event_text, filetypes as localized_types, Choice, LANGUAGE, save_language
from localcut import NAME, VERSION, ffmpeg_path
import shutil, webbrowser
FF=ffmpeg_path()
q=queue.Queue(); files=[]
def run(args):
 p=sp.run([FF,*args],stdout=sp.PIPE,stderr=sp.PIPE,encoding='utf-8',errors='replace',creationflags=getattr(sp,'CREATE_NO_WINDOW',0)); return p

def ai_process(src,dst,threshold,minimum,pad,speed,noise,volume,silence,mode,exe,model):
 with tempfile.TemporaryDirectory() as folder:
  tmp=pathlib.Path(folder); wav=tmp/'input.wav'; cleaned=tmp/'cleaned'; cleaned.mkdir()
  p=run(['-hide_banner','-i',str(src),'-map','0:a:0','-vn','-ar','48000','-ac','1','-c:a','pcm_s16le',str(wav)])
  if p.returncode: raise RuntimeError(p.stderr[-1500:])
  cmd=[str(exe),'-D','-o',str(cleaned)]
  if model: cmd+=['-m',str(model)]
  if mode=='AI 강력': cmd+=['--pf']
  p=sp.run(cmd+[str(wav)],cwd=folder,stdout=sp.PIPE,stderr=sp.STDOUT,encoding='utf-8',errors='replace',creationflags=getattr(sp,'CREATE_NO_WINDOW',0))
  outputs=list(cleaned.rglob('*.wav'))
  if p.returncode or len(outputs)!=1: raise RuntimeError('AI 처리 실패: '+p.stdout[-1800:])
  intermediate=tmp/'audio_clean.mp4'
  p=run(['-hide_banner','-i',str(src),'-i',str(outputs[0]),'-map','0:v:0','-map','1:a:0','-c:v','copy','-af','apad','-c:a','aac','-b:a','192k','-shortest',str(intermediate)])
  if p.returncode: raise RuntimeError(p.stderr[-1500:])
  return process(intermediate,dst,threshold,minimum,pad,speed,6 if mode=='복합' else 0,volume,silence)

def process(src,dst,threshold,minimum,pad,speed,noise=0,volume="자동 평준화", silence=True):
 denoise=f'afftdn=nr={noise}:nf=-40:tn=1,' if noise else ''
 gain={'원본 유지':1,'125%':1.25,'150%':1.5,'200%':2,'300%':3}.get(volume)
 audio='loudnorm=I=-16:TP=-2:LRA=11,aresample=48000' if gain is None else (f'volume={gain},alimiter=limit=0.79:level=0:latency=1' if gain!=1 else 'anull')
 args=['-hide_banner','-i',str(src)]
 if silence: args+=['-vn','-af',f'{denoise}silencedetect=noise={threshold}dB:d={minimum}','-f','null','-']
 else: args+=['-t','0.01','-f','null','-']
 p=run(args)
 if p.returncode: raise RuntimeError(p.stderr[-1500:])
 m=re.search(r'Duration: (\d+):(\d+):([\d.]+)',p.stderr)
 if not m: raise RuntimeError('영상 길이 확인 실패')
 h,mi,s=map(float,m.groups()); duration=h*3600+mi*60+s
 if not silence and speed==1:
  with tempfile.TemporaryDirectory() as tmp:
   target=pathlib.Path(tmp)/'result.mp4'
   p=run(['-hide_banner','-i',str(src),'-map','0:v:0','-map','0:a:0','-c:v','copy','-af',denoise+audio,'-c:a','aac','-b:a','192k','-movflags','+faststart',str(target)])
   if p.returncode: raise RuntimeError(p.stderr[-1500:])
   import shutil
   with open(dst,'xb') as out, open(target,'rb') as inp: shutil.copyfileobj(inp,out)
  return duration,duration
 start=None; cuts=[]
 for m in re.finditer(r'silence_(start|end):\s*([\d.]+)',p.stderr):
  typ,t=m.group(1),float(m.group(2))
  if typ=='start': start=t
  elif start is not None:
   a,b=start+pad,t-pad
   if b>a: cuts.append((a,b))
   start=None
 if start is not None and duration-pad>start+pad: cuts.append((start+pad,duration-pad))
 spans=[]; pos=0
 for a,b in cuts:
  if a>pos: spans.append((pos,a))
  pos=max(pos,b)
 if duration>pos: spans.append((pos,duration))
 if not spans or sum(b-a for a,b in spans)<.5: raise RuntimeError('남은 영상이 너무 짧습니다')
 with tempfile.TemporaryDirectory() as tmp:
  tmp=pathlib.Path(tmp); graph=[]
  for i,(a,b) in enumerate(spans):
   graph.extend([f'[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}]',f'[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}]'])
  graph.append(''.join(f'[v{i}][a{i}]' for i in range(len(spans)))+f'concat=n={len(spans)}:v=1:a=1[v][a]')
  graph.extend([f'[v]setpts=PTS/{speed},scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30[outv]',f'[a]{denoise}atempo={speed},{audio}[outa]'])
  script=tmp/'filter.txt'; script.write_text(';\n'.join(graph),encoding='ascii')
  target=tmp/'result.mp4'; p=run(['-y','-hide_banner','-i',str(src),'-filter_complex',';'.join(graph),'-map','[outv]','-map','[outa]','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(target)])
  if p.returncode: raise RuntimeError(p.stderr[-1500:])
  import shutil
  with open(dst,'xb') as out, open(target,'rb') as inp: shutil.copyfileobj(inp,out)
 return duration,sum(b-a for a,b in spans)/speed

def add():
 for f in filedialog.askopenfilenames(parent=root,filetypes=localized_types([('영상','*.mp4 *.mov *.mkv *.avi'),('모든 파일','*.*')])):
  if f not in files: files.append(f); listing.insert('end',pathlib.Path(f).name)
 listing.selection_set(0,'end')
def start():
 selected=[files[i] for i in listing.curselection()]
 if not selected: return messagebox.showwarning(tr('안내'),event_text('영상을 선택하세요'))
 try:
  th,mi,pa=[float(v.get()) for v in vals[:3]] if silence_var.get() else [-35,.8,.25]
  speed=float(vals[3].get()) if speed_var.get() else 1
  if not(-80<=th<=-10 and .2<=mi<=10 and 0<=pa<=2 and 1<=speed<=1.5): raise ValueError()
 except ValueError: return messagebox.showerror(tr('설정 오류'),event_text('설정 범위를 확인하세요'))
 noise={'끄기':0,'약하게':6,'보통':12,'강하게':18}[noise_var.get()]
 volume=volume_var.get()
 mode=mode_var.get(); exe=exe_var.get(); model=model_var.get()
 if mode!='기존 FFmpeg':
  if not pathlib.Path(exe).is_file(): return messagebox.showerror(tr('AI 설정'),event_text('deep-filter.exe 파일을 선택하세요. 공식 다운로드 버튼을 이용하세요.'))
  if model and not pathlib.Path(model).is_file(): return messagebox.showerror(tr('AI 설정'),event_text('모델 파일 경로를 확인하세요.'))
  exe=str(pathlib.Path(exe).resolve()); model=str(pathlib.Path(model).resolve()) if model else '' 
 silence=silence_var.get()
 if mode=='기존 FFmpeg' and not silence and speed==1 and not noise and volume=='원본 유지': return messagebox.showwarning(tr('안내'),event_text('적용할 기능을 선택하세요'))
 out=filedialog.askdirectory(parent=root,title=tr('결과 저장 폴더'));
 if not out:return
 btn.config(state='disabled'); progress.config(maximum=len(selected),value=0)
 def worker():
  for i,f in enumerate(selected):
   src=pathlib.Path(f); dst=pathlib.Path(out)/(src.stem+'_편집.mp4'); n=2
   while dst.exists(): dst=pathlib.Path(out)/(src.stem+f'_편집_{n}.mp4'); n+=1
   q.put(('log',f'처리 중: {src.name}'))
   try:
    a,b=(process(src,dst,th,mi,pa,speed,noise,volume,silence) if mode=='기존 FFmpeg' else ai_process(src,dst,th,mi,pa,speed,noise,volume,silence,mode,exe,model)); q.put(('log',f'완료: {a:.1f}초 → {b:.1f}초 / {dst.name}'))
   except Exception as e:q.put(('log',f'실패: {src.name}\n{e}'))
   q.put(('progress',i+1))
  q.put(('done',None))
 threading.Thread(target=worker,daemon=True).start()
def poll():
 while not q.empty():
  typ,v=q.get()
  if typ=='log': log.insert('end',event_text(v)+'\n');log.see('end')
  elif typ=='progress':progress.config(value=v)
  else:btn.config(state='normal');messagebox.showinfo(tr('완료'),event_text('일괄 처리 종료. 결과와 실패 로그를 확인하세요.'))
 root.after(150,poll)
def open_window(parent=None):
 global root, listing, silence_var, speed_var, vals, noise_var, volume_var, mode_var, exe_var, model_var, btn, progress, log
 root=tk.Toplevel(parent) if parent is not None else tk.Tk()
 from maker import setup_theme, scroll_panel, module_header
 from brand import FIELD, TEXT, ACCENT
 setup_theme(root)
 root.title(f'{NAME} | {tr("인터뷰 편집")} · {VERSION}')
 root.geometry(f'{min(1020,max(740,root.winfo_screenwidth()-80))}x{min(750,max(500,root.winfo_screenheight()-110))}')
 root.minsize(700,440)
 module_header(root,'인터뷰 영상 편집','침묵 제거 · 배속 · 잡음 제거 · 음량')
 # Fixed action row first; only the central panes should shrink.
 footer=ttk.Frame(root,style='Footer.TFrame',padding=(10,6));footer.pack(side='bottom',fill='x')
 btn=ttk.Button(footer,text=tr('선택 영상 일괄 편집'),command=start,style='Accent.TButton');btn.pack(side='right')
 progress=ttk.Progressbar(footer,mode='determinate');progress.pack(side='left',fill='x',expand=True,padx=(0,10))
 main=ttk.Panedwindow(root,orient='horizontal');main.pack(fill='both',expand=True,padx=10,pady=6)
 left=ttk.Frame(main);right_frame=ttk.Frame(main);main.add(left,weight=1);main.add(right_frame,weight=1)
 ttk.Label(left,text=tr('영상 목록'),style='Section.TLabel').pack(anchor='w',pady=(2,5))
 bar=ttk.Frame(left);bar.pack(fill='x',pady=(0,5))
 ttk.Button(bar,text=tr('＋ 영상 추가'),command=add,style='Accent.TButton').pack(side='left',padx=(0,3))
 ttk.Button(bar,text=tr('전체 선택'),command=lambda:listing.selection_set(0,'end')).pack(side='left',padx=3)
 ttk.Button(bar,text=tr('NG 제외'),command=lambda:[listing.selection_clear(i) for i,f in enumerate(files) if 'NG' in pathlib.Path(f).name.upper()]).pack(side='left',padx=3)
 list_frame=ttk.Frame(left);list_frame.pack(fill='both',expand=True)
 listing=tk.Listbox(list_frame,selectmode='extended',exportselection=False,height=5,background=FIELD,foreground=TEXT,selectbackground=ACCENT,selectforeground='white',highlightthickness=0,relief='flat')
 listing.pack(side='left',fill='both',expand=True)
 sb=ttk.Scrollbar(list_frame,orient='vertical',command=listing.yview);sb.pack(side='right',fill='y');listing.config(yscrollcommand=sb.set)
 for f in files:listing.insert('end',pathlib.Path(f).name)
 ttk.Label(left,text=tr('처리 로그'),style='Section.TLabel').pack(anchor='w',pady=(8,3))
 log_frame=ttk.Frame(left);log_frame.pack(fill='both',expand=True)
 log=tk.Text(log_frame,height=5,width=24,wrap='word');log.pack(side='left',fill='both',expand=True)
 ls=ttk.Scrollbar(log_frame,orient='vertical',command=log.yview);ls.pack(side='right',fill='y');log.config(yscrollcommand=ls.set)
 ttk.Label(right_frame,text=tr('편집 설정'),style='Section.TLabel').pack(anchor='w',pady=(2,5))
 form=scroll_panel(right_frame)
 silence_var=tk.BooleanVar(value=False);speed_var=tk.BooleanVar(value=False)
 ttk.Checkbutton(form,text=tr('침묵 제거 적용'),variable=silence_var).pack(anchor='w',padx=5,pady=3)
 ttk.Checkbutton(form,text=tr('배속 적용'),variable=speed_var).pack(anchor='w',padx=5,pady=3)
 ttk.Label(form,text=tr('두 항목을 해제하면 기존 길이를 유지합니다.'),style='Muted.TLabel',wraplength=310).pack(anchor='w',padx=5,pady=3)
 vals=[]
 def field(label):
  row=ttk.Frame(form);row.pack(fill='x',padx=5,pady=3)
  ttk.Label(row,text=tr(label)).pack(anchor='w')
  return row
 for label,default in [('침묵 기준 dB (-80~-10)','-35'),('최소 침묵 초 (0.2~10)','0.8'),('앞뒤 유지 초 (0~2)','0.25'),('배속 (1~1.5)','1.1')]:
  row=field(label);v=tk.StringVar(value=default);vals.append(v);ttk.Entry(row,textvariable=v).pack(fill='x')
 noise_var=Choice(root,['끄기','약하게','보통','강하게'],'보통')
 ttk.Combobox(field('잡음 제거 강도'),textvariable=noise_var.var,values=noise_var.display,state='readonly').pack(fill='x')
 volume_var=Choice(root,['원본 유지','125%','150%','200%','300%','자동 평준화'],'자동 평준화')
 ttk.Combobox(field('잡음 제거 후 음량 조절'),textvariable=volume_var.var,values=volume_var.display,state='readonly').pack(fill='x')
 mode_var=Choice(root,['기존 FFmpeg','AI 일반','AI 강력','복합'],'기존 FFmpeg')
 ttk.Combobox(field('잡음 제거 방식'),textvariable=mode_var.var,values=mode_var.display,state='readonly').pack(fill='x')
 ttk.Button(form,text=tr('공식 AI 다운로드'),command=lambda:webbrowser.open('https://github.com/Rikorose/DeepFilterNet/releases/tag/v0.5.6')).pack(fill='x',padx=5,pady=3)
 base=pathlib.Path(__file__).resolve().parent
 exe_var=tk.StringVar(value=str(base/'deep-filter.exe'));model_var=tk.StringVar(value='')
 for label,var,types in [('AI 실행 파일',exe_var,[('실행 파일','*.exe')]),('AI 모델 (선택)',model_var,[('모델','*.tar.gz')])]:
  row=field(label);line=ttk.Frame(row);line.pack(fill='x')
  ttk.Entry(line,textvariable=var,width=12).pack(side='left',fill='x',expand=True)
  def choose(v=var,t=types):
   f=filedialog.askopenfilename(parent=root,filetypes=localized_types(t))
   if f:v.set(f)
  ttk.Button(line,text=tr('찾기'),command=choose).pack(side='left',padx=(4,0))
 ttk.Label(form,text=tr('AI 모드는 음성을 모노로 처리합니다. 복합은 AI + 약한 FFmpeg 필터입니다.'),style='Muted.TLabel',wraplength=310).pack(anchor='w',padx=5,pady=6)
 root.after(150,poll)
 def close():
  if 'disabled' in btn.state():messagebox.showinfo(tr('처리 중'),event_text('편집 완료 후 닫아 주세요.'),parent=root)
  elif parent is not None:root.withdraw()
  else:root.destroy()
 root.protocol('WM_DELETE_WINDOW',close)
 return root

if __name__=='__main__':
 from brand import set_app_identity
 set_app_identity();open_window().mainloop()
