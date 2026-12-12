"""Dragon's Dogma Online - Russian UI translation (interface only: no items/weapons/enemies/quests).
Patches the player's OWN game archives locally; no game files are distributed. Backups: <arc>.orig next to each archive.
Usage: GUI (double click) or  ddo_ru_ui.exe --path "<game folder>" --install | --uninstall"""
import sys,os,json,gzip,shutil,struct,threading,argparse,traceback
VERSION='1.2'
HERE=getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,HERE)
from arc import read_arc,get,repack
import gmd,patchfont,wordtex
B=chr(92)
MANIFEST='ddo_ru_ui_manifest.json'
FONT_JPN=('ui/00_font/ddo_font_jpn','ui/00_font/ddo_font_jpn_00_ID_HQ',dict(size=27,H=30,CW=24,BL=25))
FONT_WIN=('ui/00_font/ddo_font_jpn_win','ui/00_font/ddo_font_jpn_win_00_ID_HQ',dict(size=37,H=40,CW=32,BL=33))
GUI_TYPE=0x22948394;GMD_TYPE=0x242BB29A
# profile card: stop auto-squeezing of the six orb labels on the Status tab (object indexes in the .gui)
GUI_PARAM={B+'ui'+B+'uGUIArisenCard.arc':{B.join(['ui','02_character','arisen_card']):[(i,'AutoScale',0) for i in (195,204,213,222,231,240)]}}

def set_obj_param(g,fixes):
    g=bytearray(g);H=struct.unpack('<72I',bytes(g[:288]));SP=H[65]
    def nm(x):
        e=g.find(b'\0',SP+x);return bytes(g[SP+x:e]).decode('latin1')
    for oi,name,val in fixes:
        o=struct.unpack('<9I',bytes(g[H[43]+36*oi:H[43]+36*oi+36]))
        for j in range(o[6],o[6]+(o[1]&0xff)):
            p=H[45]+16*j
            if nm(struct.unpack('<I',bytes(g[p+8:p+12]))[0])==name: g[p+12:p+16]=struct.pack('<I',val);break
        else: raise KeyError((oi,name))
    return bytes(g)

def find_nativepc(path):
    path=os.path.normpath(path.strip().strip('"'))
    for c in (path,os.path.join(path,'nativePC'),os.path.join(path,'Dragon\'s Dogma Online','nativePC')):
        if os.path.isdir(os.path.join(c,'rom')) and os.path.isdir(os.path.join(c,'rom','ui')): return c
    return None

def load_data():
    t=json.load(gzip.open(os.path.join(HERE,'data','translations.json.gz'),'rt',encoding='utf-8'))
    f=json.load(open(os.path.join(HERE,'data','fontarcs.json')))
    w=json.load(open(os.path.join(HERE,'data','word_specs.json'),encoding='utf-8'))   # picture-text (words drawn as textures)
    return t,f,w

def install(np,log=print,progress=lambda i,n:None):
    rom=os.path.join(np,'rom')
    if not os.path.exists(os.path.join(os.environ.get('WINDIR','C:/Windows'),'Fonts','segoeui.ttf')):
        raise RuntimeError('Не найден шрифт Segoe UI (Windows\\Fonts\\segoeui.ttf) / Segoe UI font not found')
    table,fonts,wspecs=load_data()
    wmap={}
    for v in wspecs.values(): wmap.setdefault(B+v['arc'],[]).append(v)
    todo=sorted(set(table)|set(fonts)|set(wmap))
    mp=os.path.join(np,MANIFEST)
    prev=json.load(open(mp)) if os.path.exists(mp) else []
    done=[];fcache={};nstr=0;miss=0
    for i,a in enumerate(todo):
        progress(i,len(todo));p=rom+a
        if not os.path.exists(p): miss+=1;log('нет файла / missing: '+a);continue
        o=p+'.orig'
        if not os.path.exists(o): shutil.copy2(p,o)  # first run: keep pristine copy
        d,m,v,e=read_arc(o);names={x['name']:x for x in e};repl={}
        for f in (FONT_JPN,FONT_WIN):
            k1,k2=f[0].replace('/',B),f[1].replace('/',B)
            if k1 in names and k2 in names:
                g0=get(d,names[k1]);t0=get(d,names[k2]);key=(f[0],g0,t0)
                if key not in fcache: fcache[key]=patchfont.build(g0,t0,**f[2])
                repl[k1],repl[k2]=fcache[key]
        for g,mp2 in table.get(a,{}).items():
            cand=[x for x in e if x['name']==g and x['type']==GMD_TYPE]
            if not cand: log('нет gmd / no gmd: %s %s'%(a,g));continue
            pre,strs=gmd.parse(get(d,cand[0]));ch=0
            for j,s in enumerate(strs):
                t=mp2.get(s)
                if t is not None and t!=s: strs[j]=t;ch+=1
            if ch: repl[(g,GMD_TYPE)]=gmd.build(pre,strs);nstr+=ch
        for gn,fixes in GUI_PARAM.get(a,{}).items():
            ent=[x for x in e if x['name']==gn and x['type']==GUI_TYPE]
            if ent: repl[(gn,GUI_TYPE)]=set_obj_param(get(d,ent[0]),fixes)
        for v in wmap.get(a,[]):   # picture words (HUD/menu banners) redrawn in Russian
            ent=[x for x in e if x['name']==v['entry']]
            if ent: repl[(v['entry'],ent[0]['type'])]=wordtex.patch_tex(get(d,ent[0]),v['size'],v['size'],v['specs']);nstr+=len(v['specs'])
            else: log('нет текстуры / no texture: %s %s'%(a,v['entry']))
        tmp=p+'.ruw'
        repack(o,tmp,repl)
        if os.path.getsize(tmp)<1000: raise RuntimeError('bad archive built: '+a)
        os.replace(tmp,p);done.append(a)
    for a in prev:  # archives from an older version of this patch that are no longer needed
        if a not in todo and os.path.exists(rom+a+'.orig'): shutil.copy2(rom+a+'.orig',rom+a)
    json.dump(done,open(mp,'w'))
    progress(len(todo),len(todo))
    log('Готово: файлов %d, строк %d / Done: %d archives, %d strings'%(len(done),nstr,len(done),nstr))
    return len(done),nstr

def uninstall(np,log=print,progress=lambda i,n:None):
    rom=os.path.join(np,'rom');mp=os.path.join(np,MANIFEST)
    if not os.path.exists(mp): log('Русификатор не установлен / not installed');return 0
    arcs=json.load(open(mp));n=0
    for i,a in enumerate(arcs):
        progress(i,len(arcs));o=rom+a+'.orig'
        if os.path.exists(o): shutil.copy2(o,rom+a);os.remove(o);n+=1
    os.remove(mp);progress(len(arcs),len(arcs))
    log('Оригинальные файлы возвращены: %d / Restored %d archives'%(n,n));return n

def gui():
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    r=tk.Tk();r.title('Dragon\'s Dogma Online — русификатор интерфейса v'+VERSION);r.geometry('640x430')
    tk.Label(r,text='Русификатор интерфейса (меню, окна, подсказки).\nПредметы, оружие, враги, имена, локации и квесты остаются на английском.',justify='left').pack(anchor='w',padx=10,pady=(10,4))
    tk.Label(r,text='Папка игры (где лежит nativePC):').pack(anchor='w',padx=10)
    fr=tk.Frame(r);fr.pack(fill='x',padx=10)
    var=tk.StringVar();ent=tk.Entry(fr,textvariable=var);ent.pack(side='left',fill='x',expand=True)
    for c in (r"A:\Dragon's Dogma Online\Dragon's Dogma Online",r"C:\Dragon's Dogma Online",r"C:\Program Files (x86)\Steam\steamapps\common\Dragon's Dogma Online"):
        if find_nativepc(c): var.set(c);break
    def browse():
        d=filedialog.askdirectory()
        if d: var.set(d)
    tk.Button(fr,text='Обзор…',command=browse).pack(side='left',padx=4)
    bar=ttk.Progressbar(r);bar.pack(fill='x',padx=10,pady=8)
    box=tk.Text(r,height=14,state='disabled');box.pack(fill='both',expand=True,padx=10)
    btns=tk.Frame(r);btns.pack(pady=8)
    def log(s):
        box.config(state='normal');box.insert('end',s+'\n');box.see('end');box.config(state='disabled')
    def prog(i,n):
        bar['maximum']=max(n,1);bar['value']=i
    def run(fn):
        np=find_nativepc(var.get())
        if not np: messagebox.showerror('Ошибка','Не нашёл nativePC\\rom\\ui в этой папке.\nУкажите папку с игрой (в ней лежит nativePC).');return
        for b in (b1,b2): b.config(state='disabled')
        def work():
            try: fn(np,lambda s:r.after(0,log,s),lambda i,n:r.after(0,prog,i,n))
            except PermissionError: r.after(0,log,'ОШИБКА: файл занят. Закройте игру и лаунчер и повторите.')
            except Exception: r.after(0,log,'ОШИБКА:\n'+traceback.format_exc())
            finally: r.after(0,lambda:[b.config(state='normal') for b in (b1,b2)])
        threading.Thread(target=work,daemon=True).start()
    b1=tk.Button(btns,text='Установить',width=18,command=lambda:run(install));b1.pack(side='left',padx=6)
    b2=tk.Button(btns,text='Удалить (вернуть оригинал)',width=26,command=lambda:run(uninstall));b2.pack(side='left',padx=6)
    log('Перед установкой закройте игру и лаунчер. Оригинальные файлы сохраняются рядом (*.orig).')
    r.mainloop()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--path');ap.add_argument('--install',action='store_true');ap.add_argument('--uninstall',action='store_true')
    a=ap.parse_args()
    if a.path and (a.install or a.uninstall):
        np=find_nativepc(a.path)
        if not np: sys.exit('nativePC\\rom\\ui not found in '+a.path)
        (install if a.install else uninstall)(np)
    else: gui()
