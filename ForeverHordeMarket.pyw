import json, os, threading, time, urllib.request, urllib.parse, webbrowser, sys, subprocess, hashlib
from datetime import datetime
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox, filedialog
from profiteer_scan import find_saved_variables, read_saved_scan

API='https://umbralmarket.com/api/forever/v1'; HOME='https://umbralmarket.com/forever'
VERSION='1.0.8'; DEFAULT_UPDATE_REPO='bugsy6776/ForeverHordeMarket'
APPDIR=os.path.join(os.environ.get('LOCALAPPDATA',os.path.expanduser('~')),'ForeverHordeMarket')
STORE=os.path.join(APPDIR,'history.json'); USERSTORE=os.path.join(APPDIR,'portfolio.json')
APP_ICON=os.path.join(getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__))),'ForeverHordeMarket.ico')

def money(c):
    if c is None: return '—'
    c=int(c); return f'{c//10000}g {(c//100)%100:02d}s {c%100:02d}c'
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'ForeverHordeMarket/1.0','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=35) as r: return json.loads(r.read().decode())

class Market(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('Horde Market · Forever Market Desk'); self.geometry('1360x820'); self.minsize(1080,650); self.configure(bg='#080e19')
        try: self.iconbitmap(APP_ICON)
        except tk.TclError: pass
        self.rows=[]; self.busy=False; self.mode=tk.StringVar(value='All items'); self.query=tk.StringVar(); self.status=tk.StringVar(value='Connecting to the live EU PvP Horde market…')
        try: self.history=json.load(open(STORE,encoding='utf8'))
        except Exception: self.history={}
        try: self.user=json.load(open(USERSTORE,encoding='utf8'))
        except Exception: self.user={'watch':{},'inventory':{},'ledger':[],'alerted':{}}
        self.user.setdefault('watch',{}); self.user.setdefault('inventory',{}); self.user.setdefault('ledger',[]); self.user.setdefault('alerted',{}); self.user.setdefault('update_repo',DEFAULT_UPDATE_REPO)
        self.imported_bridge=set(self.user.get('bridge_seen',[])); self.api_rows=[]; self.profiteer_prices={}; self.profiteer_last_scan=0; self.profiteer_mtime=0; self.profiteer_loading=False; self.profiteer_path=self.user.get('profiteer_file') or find_saved_variables()
        self.style(); self.ui(); self.after(300,self.refresh); self.after(3600000,self.auto); self.after(15000,self.poll_bridge); self.after(1800,self.poll_profiteer)
    def style(self):
        s=ttk.Style(self); s.theme_use('clam')
        s.configure('TFrame',background='#080e19'); s.configure('TLabel',background='#080e19',foreground='#e9eff8',font=('Segoe UI',10))
        s.configure('Muted.TLabel',background='#080e19',foreground='#90a3bc',font=('Segoe UI',9))
        s.configure('Title.TLabel',background='#080e19',foreground='#f7f9fd',font=('Segoe UI Semibold',27))
        s.configure('Card.TFrame',background='#111c2b',relief='flat'); s.configure('CardLabel.TLabel',background='#111c2b',foreground='#8fa4bc',font=('Segoe UI Semibold',9)); s.configure('CardValue.TLabel',background='#111c2b',foreground='#f4f8fc',font=('Segoe UI Semibold',21))
        s.configure('TButton',background='#182638',foreground='#c9d6e6',padding=(12,9),font=('Segoe UI Semibold',9),borderwidth=0); s.map('TButton',background=[('active','#253a51')],foreground=[('active','#ffffff')])
        s.configure('Accent.TButton',background='#33d3ae',foreground='#07161a',padding=(17,10),font=('Segoe UI Semibold',10)); s.map('Accent.TButton',background=[('active','#77edd0')])
        s.configure('Nav.TButton',background='#111c2b',foreground='#a9bbce',padding=(13,8),font=('Segoe UI Semibold',9),borderwidth=0); s.map('Nav.TButton',background=[('active','#1b2a3c')],foreground=[('active','#f5fbff')])
        s.configure('NavActive.TButton',background='#173a38',foreground='#75e5c8',padding=(13,8),font=('Segoe UI Semibold',9),borderwidth=0); s.map('NavActive.TButton',background=[('active','#1b4842')],foreground=[('active','#a5ffe9')])
        s.configure('Tool.TMenubutton',background='#182638',foreground='#c9d6e6',padding=(13,9),font=('Segoe UI Semibold',9),borderwidth=0); s.map('Tool.TMenubutton',background=[('active','#253a51')],foreground=[('active','#ffffff')])
        s.configure('TEntry',fieldbackground='#101b2a',foreground='#edf4fb',insertcolor='white',padding=9,bordercolor='#26384e'); s.configure('TCombobox',fieldbackground='#101b2a',foreground='#edf4fb',padding=8)
        s.configure('Treeview',background='#0d1725',fieldbackground='#0d1725',foreground='#dce7f3',rowheight=39,borderwidth=0,font=('Segoe UI',9)); s.configure('Treeview.Heading',background='#152337',foreground='#94aac2',padding=(10,12),font=('Segoe UI Semibold',9),relief='flat'); s.map('Treeview',background=[('selected','#174941')],foreground=[('selected','#ffffff')]); s.map('Treeview.Heading',background=[('active','#1e3048')])
    def ui(self):
        head=ttk.Frame(self,padding=(26,20,26,5)); head.pack(fill='x')
        left=ttk.Frame(head); left.pack(side='left',fill='x',expand=True)
        brand=tk.Canvas(left,width=50,height=50,bg='#080e19',highlightthickness=0); brand.pack(side='left',padx=(0,13))
        try:
            self.brand_image=tk.PhotoImage(file=os.path.join(getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__))),'ForeverHordeMarket-Logo.png')).subsample(21,21)
            brand.create_image(25,25,image=self.brand_image)
        except tk.TclError:
            brand.create_oval(2,2,48,48,fill='#153b3b',outline='#32d0ad',width=2); brand.create_text(25,25,text='H',fill='#74e8cc',font=('Segoe UI Semibold',21))
        titlebox=ttk.Frame(left); titlebox.pack(side='left',fill='x')
        ttk.Label(titlebox,text='FOREVER MARKET  /  EU PVP · HORDE',style='Muted.TLabel').pack(anchor='w')
        ttk.Label(titlebox,text='Market Desk',style='Title.TLabel').pack(anchor='w',pady=(1,0))
        ttk.Label(titlebox,text='Find value. Track demand. Plan your next trade.',style='Muted.TLabel').pack(anchor='w')
        right=ttk.Frame(head); right.pack(side='right',anchor='center')
        ttk.Label(right,text='v'+VERSION,style='Muted.TLabel').pack(side='right',padx=(12,0))
        ttk.Button(right,text='Check updates',command=self.check_updates).pack(side='right',padx=(8,0))
        ttk.Button(right,text='↻  Refresh market',style='Accent.TButton',command=self.refresh).pack(side='right')
        st=ttk.Frame(self,padding=(29,7,29,13)); st.pack(fill='x')
        ttk.Label(st,text='●',foreground='#32d3ae').pack(side='left')
        ttk.Label(st,textvariable=self.status,style='Muted.TLabel').pack(side='left',padx=7)
        cards=ttk.Frame(self,padding=(26,0,26,14)); cards.pack(fill='x'); self.cards={}; self.card_buttons={}
        specs=[('items','ITEMS TRACKED','All items','#48a9ff'),('buys','BUY SIGNALS','Buy opportunities','#33d3ae'),('sells','SELL SIGNALS','Sell candidates','#f2bd62'),('demand','HIGH DEMAND','High demand','#b397ff')]
        for k,label,target,color in specs:
            c=ttk.Frame(cards,style='Card.TFrame',padding=(15,12)); c.pack(side='left',fill='x',expand=True,padx=(0,9)); c.configure(cursor='hand2')
            accent=tk.Frame(c,bg=color,width=3); accent.pack(side='left',fill='y',padx=(0,11))
            body=ttk.Frame(c,style='Card.TFrame'); body.pack(side='left',fill='x')
            ttk.Label(body,text=label,style='CardLabel.TLabel').pack(anchor='w')
            v=ttk.Label(body,text='—',style='CardValue.TLabel'); v.pack(anchor='w',pady=(3,0)); self.cards[k]=v
            self.card_buttons[k]=c
            for widget in (c,accent,body,*body.winfo_children()): widget.bind('<Button-1>',lambda e,m=target:self.set_mode(m))
        nav=ttk.Frame(self,padding=(26,0,26,8)); nav.pack(fill='x')
        ttk.Label(nav,text='MARKET VIEW',style='Muted.TLabel').pack(side='left',padx=(2,12))
        self.nav_buttons={}
        for label in ('All items','Buy opportunities','Sell candidates','High demand'):
            b=ttk.Button(nav,text=label,style='Nav.TButton',command=lambda m=label:self.set_mode(m)); b.pack(side='left',padx=(0,5)); self.nav_buttons[label]=b
        self.update_nav()
        toolbar=ttk.Frame(self,padding=(26,0,26,12)); toolbar.pack(fill='x')
        ttk.Label(toolbar,text='SEARCH',style='Muted.TLabel').pack(side='left')
        self.search_entry=ttk.Entry(toolbar,textvariable=self.query,width=34); self.search_entry.pack(side='left',padx=(9,6))
        self.search_entry.insert(0,'')
        ttk.Button(toolbar,text='Clear',command=lambda:self.query.set('')).pack(side='left',padx=(0,14))
        self.selected_label=ttk.Label(toolbar,text='Select an item to use trade tools',style='Muted.TLabel'); self.selected_label.pack(side='left',fill='x',expand=True,padx=(0,10))
        self.watch_button=ttk.Button(toolbar,text='☆ Watch',command=self.watch_dialog,state='disabled'); self.watch_button.pack(side='right',padx=(7,0))
        self.trade_button=ttk.Button(toolbar,text='↔ Record trade',command=self.trade_dialog,state='disabled'); self.trade_button.pack(side='right',padx=(7,0))
        more=ttk.Menubutton(toolbar,text='More tools  ▾',style='Tool.TMenubutton'); more.pack(side='right')
        tool_menu=tk.Menu(more,tearoff=0,bg='#111c2b',fg='#dce7f3',activebackground='#1b4842',activeforeground='#a5ffe9',font=('Segoe UI',9),borderwidth=0)
        for label,fn in [('Import Forever Profiteer scan file…',self.choose_profiteer_file),('Recheck local scan',lambda:self.poll_profiteer(force=True,schedule=False)),('Sell planner',self.sell_dialog),('Trade ledger',self.show_trades),('Flip calculator',self.flip_dialog),('Price history for selected item',self.chart_dialog),('Connect WoW trades',self.connect_bridge)]: tool_menu.add_command(label=label,command=fn)
        more.configure(menu=tool_menu)
        self.query.trace_add('write',lambda *a:self.render())
        grid=ttk.Frame(self); grid.pack(fill='both',expand=True,padx=26,pady=(0,10))
        cols=('name','buy','market','margin','qty','sales','trend','confidence','signal','timing'); self.table=ttk.Treeview(grid,columns=cols,show='headings')
        labels=['Item','Lowest buyout','Market value','Flip margin*','Listed','Sold/day†','24h','Confidence','Signal','Buy timing']; widths=[240,105,105,105,65,75,55,90,160,145]
        for c,l,w in zip(cols,labels,widths): self.table.heading(c,text=l,command=lambda col=c:self.sort(col)); self.table.column(c,width=w,anchor='w' if c in ('name','signal','timing') else 'center')
        self.table.tag_configure('buy',foreground='#70e1c2'); self.table.tag_configure('sell',foreground='#f5c66d'); self.table.tag_configure('watch',foreground='#b9c6d7')
        self.table.pack(side='left',fill='both',expand=True); scroll=ttk.Scrollbar(grid,orient='vertical',command=self.table.yview); scroll.pack(side='right',fill='y'); self.table.configure(yscrollcommand=scroll.set); self.table.bind('<Double-1>',self.open_item); self.table.bind('<<TreeviewSelect>>',self.update_selection)
        self.table.bind('<Button-3>',self.item_context_menu)
        foot=ttk.Frame(self,padding=(26,0,26,12)); foot.pack(fill='x'); ttk.Label(foot,text='Market estimate · not a guaranteed sale',style='Muted.TLabel').pack(side='left'); ttk.Label(foot,text='Data by Umbral Market',style='Muted.TLabel',cursor='hand2').pack(side='right'); foot.winfo_children()[-1].bind('<Button-1>',lambda e:webbrowser.open(HOME))
    def set_mode(self,mode):
        self.mode.set(mode); self.update_nav(); self.render()
    def update_nav(self):
        for mode,button in getattr(self,'nav_buttons',{}).items(): button.configure(style='NavActive.TButton' if mode==self.mode.get() else 'Nav.TButton')
    def update_selection(self,_event=None):
        x=self.selected_item(silent=True)
        self.selected_label.config(text=x.get('name','Selected item') if x else 'Select an item to use trade tools')
        state='normal' if x else 'disabled'; self.watch_button.config(state=state); self.trade_button.config(state=state)
    def item_context_menu(self,event):
        row=self.table.identify_row(event.y)
        if not row:return
        self.table.selection_set(row)
        menu=tk.Menu(self,tearoff=0,bg='#111c2b',fg='#dce7f3',activebackground='#1b4842',activeforeground='#a5ffe9',font=('Segoe UI',9),borderwidth=0)
        menu.add_command(label='Watch item and set alerts',command=self.watch_dialog)
        menu.add_command(label='Record a trade',command=self.trade_dialog)
        menu.add_command(label='Calculate a flip',command=self.flip_dialog)
        menu.add_command(label='View price history',command=self.chart_dialog)
        menu.tk_popup(event.x_root,event.y_root)
    def refresh(self):
        if self.busy:return
        self.busy=True; self.status.set('Fetching latest auction snapshot…'); threading.Thread(target=self.load,daemon=True).start()
    def load(self):
        try:
            houses=get(API+'/houses?region=eu'); p=next(x for x in houses['sets'] if x.get('ruleset')=='pvp'); d=get(API+'/items?'+urllib.parse.urlencode({'region':'eu','set':p['set'],'faction':'horde'})); fields=d['fields']; rows=[dict(zip(fields,x)) for x in d['rows'] if len(x)==len(fields) and x[fields.index('minp')] is not None]; now=int(time.time())
            def done():
                for x in rows:
                    key=str(x.get('id'))+':'+str(x.get('bkey','')); seq=self.history.setdefault(key,[]); seq.append({'t':now,'m':x.get('mkt')}); self.history[key]=seq[-720:]
                try:
                    os.makedirs(os.path.dirname(STORE),exist_ok=True); tmp=STORE+'.tmp'; json.dump(self.history,open(tmp,'w',encoding='utf8'),separators=(',',':')); os.replace(tmp,STORE)
                except OSError: pass
                self.api_rows=rows; self.apply_profiteer_scan(); self.update_data_status(); self.busy=False; self.render()
                self.check_alerts()
            self.after(0,done)
        except Exception as e:self.after(0,lambda err=str(e):self.failed(err))
    def choose_profiteer_file(self):
        path=filedialog.askopenfilename(title='Choose ForeverProfiteer.lua',filetypes=[('Forever Profiteer saved scan','ForeverProfiteer.lua'),('Lua SavedVariables','*.lua'),('All files','*.*')])
        if not path:return
        self.profiteer_path=path; self.profiteer_mtime=0; self.user['profiteer_file']=path; self.save_user(); self.poll_profiteer(force=True,schedule=False)
    def poll_profiteer(self,force=False,schedule=True):
        path=self.profiteer_path or find_saved_variables()
        if path and os.path.isfile(path) and not self.profiteer_loading:
            try: mtime=os.path.getmtime(path)
            except OSError: mtime=0
            if force or mtime>self.profiteer_mtime:
                self.profiteer_loading=True
                def worker():
                    try: prices,stamp=read_saved_scan(path); error=None
                    except Exception as e: prices,stamp,error={},0,str(e)
                    def done():
                        self.profiteer_loading=False
                        if error:
                            self.status.set('Could not read the Profiteer scan file · '+error)
                            return
                        self.profiteer_path=path; self.profiteer_mtime=mtime; self.profiteer_prices=prices; self.profiteer_last_scan=stamp; self.apply_profiteer_scan(); self.update_data_status(); self.render()
                    self.after(0,done)
                threading.Thread(target=worker,daemon=True).start()
        if schedule:self.after(15000,self.poll_profiteer)
    def apply_profiteer_scan(self):
        self.rows=[dict(x) for x in self.api_rows]
        stamp=int(self.profiteer_last_scan or 0); age=time.time()-stamp if stamp else 10**12
        self.profiteer_applied=False
        if not stamp or age<0 or age>86400 or not self.profiteer_prices:return
        listed={iid:entry for iid,entry in self.profiteer_prices.items() if entry[0]>0 and entry[1]>0 and entry[2]>0}
        if not listed:return
        fresh=[]
        for x in self.rows:
            entry=listed.get(str(x.get('id')))
            if entry:
                x['minp']=entry[0]; x['qty']=entry[1]; x['_profiteer_scan_time']=entry[2]; fresh.append(x)
        if fresh:
            self.rows=fresh; self.profiteer_applied=True
    def update_data_status(self):
        if not self.api_rows:return
        if self.profiteer_applied:
            self.status.set(f"Profiteer local scan · {len(self.rows):,} items · {datetime.fromtimestamp(self.profiteer_last_scan).strftime('%d %b %H:%M')} · EU PvP Horde")
        elif self.profiteer_last_scan:
            self.status.set('Online snapshot · Profiteer scan is older than 24 hours; scan in game then /reload · EU PvP Horde')
        else:self.status.set(f"Updated {datetime.now().strftime('%H:%M:%S')} · {len(self.api_rows):,} online items · EU PvP Horde")
    def failed(self,e): self.busy=False; self.status.set('Could not load market data · check internet and refresh · '+e)
    @staticmethod
    def version_tuple(text):
        import re
        return tuple(int(v) for v in re.findall(r'\d+',str(text))) or (0,)
    def check_updates(self):
        repo=self.user.get('update_repo') or DEFAULT_UPDATE_REPO
        def worker():
            try:
                req=urllib.request.Request(f'https://api.github.com/repos/{repo}/releases/latest',headers={'User-Agent':'ForeverHordeMarket-Updater','Accept':'application/vnd.github+json'})
                with urllib.request.urlopen(req,timeout=20) as res: release=json.loads(res.read().decode())
                tag=release.get('tag_name','0')
                asset=next((a for a in release.get('assets',[]) if a.get('name','').lower()=='foreverhordemarket.exe'),None)
                def show():
                    if self.version_tuple(tag)<=self.version_tuple(VERSION): return messagebox.showinfo('App is up to date',f'You have version {VERSION}. No newer release was found.')
                    if not asset:return messagebox.showerror('Release is incomplete',f'{tag} is available, but its ForeverHordeMarket.exe asset is missing.')
                    if not messagebox.askyesno('Update available',f'Install Forever Horde Market {tag} now? The app will close and reopen after updating.'):return
                    threading.Thread(target=self.download_update,args=(repo,asset,tag),daemon=True).start()
                self.after(0,show)
            except Exception as e:self.after(0,lambda error=str(e):messagebox.showerror('Update check failed',f'Could not check {repo}.\n\n{error}\n\nMarket data will still refresh normally.'))
        threading.Thread(target=worker,daemon=True).start()
    def download_update(self,repo,asset,tag):
        try:
            app_path=sys.executable if getattr(sys,'frozen',False) else os.path.abspath(__file__)
            if not getattr(sys,'frozen',False):raise RuntimeError('Automatic replacement works from the packaged EXE, not the Python source launcher.')
            os.makedirs(APPDIR,exist_ok=True); staged=os.path.join(APPDIR,'ForeverHordeMarket.update.exe')
            req=urllib.request.Request(asset['browser_download_url'],headers={'User-Agent':'ForeverHordeMarket-Updater'})
            with urllib.request.urlopen(req,timeout=180) as res,open(staged,'wb') as out:
                while True:
                    chunk=res.read(1024*1024)
                    if not chunk:break
                    out.write(chunk)
            digest=asset.get('digest')
            if digest and digest.startswith('sha256:'):
                h=hashlib.sha256()
                with open(staged,'rb') as f:
                    for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
                if h.hexdigest().lower()!=digest[7:].lower():raise RuntimeError('Downloaded file failed GitHub’s SHA-256 check.')
            pid=os.getpid(); batch=os.path.join(APPDIR,'apply-market-update.cmd')
            with open(batch,'w',encoding='ascii',errors='replace') as f:
                f.write('@echo off\r\n:waitapp\r\ntasklist /FI "PID eq '+str(pid)+'" | find "'+str(pid)+'" >nul\r\nif not errorlevel 1 (timeout /t 1 /nobreak >nul & goto waitapp)\r\n')
                f.write('copy /y "'+staged+'" "'+app_path+'" >nul\r\nif errorlevel 1 exit /b 1\r\nstart "" "'+app_path+'"\r\ndel "'+staged+'"\r\ndel "%~f0"\r\n')
            flags=getattr(subprocess,'DETACHED_PROCESS',0x00000008)|getattr(subprocess,'CREATE_NO_WINDOW',0x08000000)
            subprocess.Popen(['cmd.exe','/c',batch],creationflags=flags,close_fds=True)
            self.after(0,self.destroy)
        except Exception as e:self.after(0,lambda error=str(e):messagebox.showerror('Update failed',error))
    def stats(self,x):
        p=float(x.get('minp') or 0); m=float(x.get('mkt') or 0); sold=float(x.get('sold_per_day') or 0); key=str(x.get('id'))+':'+str(x.get('bkey','')); hist=self.history.get(key,[]); vals=[float(a.get('m') or 0) for a in hist[-168:] if a.get('m')]; base=sorted(vals)[len(vals)//2] if len(vals)>=4 else m; margin=m*.95-p
        if len(vals)>=4 and base and p<=base*.82 and sold>=1: signal='BUY · below recent value'; timing='Buy now · local low'
        elif m and p<=m*.75 and sold>=1:signal='BUY · below market';timing='Buy small · confirm listings'
        elif m and p>m*1.15:signal='SELL · price elevated';timing='Sell while elevated'
        else:signal='WATCH';timing='Wait / small test'
        if len(vals)<4: timing='Collecting history'
        return margin,signal,timing
    def save_user(self):
        os.makedirs(APPDIR,exist_ok=True); tmp=USERSTORE+'.tmp'; json.dump(self.user,open(tmp,'w',encoding='utf8'),indent=2); os.replace(tmp,USERSTORE)
    def connect_bridge(self):
        path=filedialog.askopenfilename(title='Select ForeverHordeTradeBridge.lua in your WoW SavedVariables folder',filetypes=[('WoW SavedVariables','*.lua'),('All files','*.*')])
        if not path:return
        self.user['bridge_path']=path; self.save_user(); self.import_bridge(); self.status.set('WoW trade bridge connected · automatic imports are checked every 15 seconds')
    def poll_bridge(self):
        if self.user.get('bridge_path'): self.import_bridge()
        self.after(15000,self.poll_bridge)
    def import_bridge(self):
        path=self.user.get('bridge_path')
        if not path or not os.path.isfile(path):return
        try:
            import re
            raw=open(path,encoding='utf8',errors='ignore').read()
            block=re.search(r'records\s*=\s*\{(.*?)\}',raw,re.S)
            if not block:return
            found=0
            for record in re.findall(r'"((?:v1)\|[^"\r\n]*)"',block.group(1)):
                if record in self.imported_bridge:continue
                parts=record.split('|',5)
                if len(parts)!=6:continue
                _version,side,t,qty,total,name=parts
                if side not in ('Buy','Sell'):continue
                self.user['ledger'].append({'t':int(t),'id':'','name':name,'side':side,'qty':int(qty),'unit':float(total)/max(1,int(qty)),'source':'WoW receipt'})
                self.imported_bridge.add(record); found+=1
            if found:
                self.user['bridge_seen']=list(self.imported_bridge)[-10000:]; self.save_user(); self.status.set(f'Imported {found} confirmed auction receipt(s) from WoW')
        except Exception as e:self.status.set('WoW trade import issue · '+str(e))
    def selected_item(self,silent=False):
        sel=self.table.selection()
        if not sel:
            if not silent: messagebox.showinfo('Select an item','Choose an item in the market table first.')
            return None
        iid=sel[0].split('|')[0]
        return next((x for x in self.rows if str(x.get('id'))==iid),None)
    def watch_dialog(self):
        x=self.selected_item()
        if not x:return
        key=str(x['id']); d=tk.Toplevel(self); d.title('Watch item · price alerts'); d.configure(bg='#0b1220'); d.resizable(False,False)
        ttk.Label(d,text=x.get('name','Item'),style='Title.TLabel').pack(anchor='w',padx=20,pady=(18,4)); ttk.Label(d,text='Set the price levels that should trigger a desktop alert.',style='Muted.TLabel').pack(anchor='w',padx=20,pady=(0,12))
        old=self.user['watch'].get(key,{}); buy=tk.StringVar(value=str(old.get('buy',round(float(x.get('mkt') or 0)*.7)/10000))); sell=tk.StringVar(value=str(old.get('sell',round(float(x.get('mkt') or 0)*1.2)/10000)))
        form=ttk.Frame(d,padding=(20,0,20,12)); form.pack(fill='x')
        ttk.Label(form,text='Alert me to buy at or below (gold)').grid(row=0,column=0,sticky='w',pady=5); ttk.Entry(form,textvariable=buy,width=16).grid(row=0,column=1,padx=10)
        ttk.Label(form,text='Alert me to sell at or above (gold)').grid(row=1,column=0,sticky='w',pady=5); ttk.Entry(form,textvariable=sell,width=16).grid(row=1,column=1,padx=10)
        def save():
            try: self.user['watch'][key]={'name':x.get('name','Item'),'buy':float(buy.get())*10000,'sell':float(sell.get())*10000}
            except ValueError: return messagebox.showerror('Invalid price','Enter prices as numbers in gold.')
            self.save_user();d.destroy();self.status.set('Watch alert saved for '+x.get('name','item'))
        ttk.Button(form,text='Save alert',style='Accent.TButton',command=save).grid(row=2,column=0,pady=8,sticky='w'); ttk.Button(form,text='Remove',command=lambda:(self.user['watch'].pop(key,None),self.save_user(),d.destroy())).grid(row=2,column=1,pady=8)
    def check_alerts(self):
        fired=[]; now=int(time.time())
        for x in self.rows:
            k=str(x.get('id')); w=self.user['watch'].get(k); p=float(x.get('minp') or 0)
            if not w:continue
            side='buy' if w.get('buy') and p<=w['buy'] else ('sell' if w.get('sell') and p>=w['sell'] else None)
            if side and now-float(self.user['alerted'].get(k+side,0))>3600:
                fired.append(f"{w['name']}: {side.upper()} threshold reached at {money(p)}"); self.user['alerted'][k+side]=now
        if fired:
            self.save_user(); self.bell(); messagebox.showinfo('Horde Market price alert','\n'.join(fired[:12]))
    def sell_dialog(self):
        x=self.selected_item()
        if not x:return
        key=str(x['id']); q=simpledialog.askinteger('Sell planner',f"How many {x.get('name','items')} do you own?",parent=self,minvalue=0,initialvalue=self.user['inventory'].get(key,0))
        if q is None:return
        if q:self.user['inventory'][key]={'name':x.get('name','Item'),'qty':q,'price':float(x.get('mkt') or x.get('minp') or 0)}
        else:self.user['inventory'].pop(key,None)
        self.save_user(); self.show_inventory()
    def show_inventory(self):
        d=tk.Toplevel(self);d.title('Sell planner · your stock');d.geometry('720x440');d.configure(bg='#0b1220')
        ttk.Label(d,text='Sell planner',style='Title.TLabel').pack(anchor='w',padx=18,pady=(16,4));ttk.Label(d,text='Suggested gross proceeds use current market value; net subtracts the 5% AH cut and your deposit.',style='Muted.TLabel').pack(anchor='w',padx=18,pady=(0,12))
        cols=('item','qty','target','net');t=ttk.Treeview(d,columns=cols,show='headings');
        for c,l,w in [('item','Item',280),('qty','Quantity',100),('target','Target each',140),('net','Est. net total',150)]:t.heading(c,text=l);t.column(c,width=w,anchor='w' if c=='item' else 'center')
        t.pack(fill='both',expand=True,padx=18,pady=(0,18))
        for k,v in self.user['inventory'].items():
            x=next((i for i in self.rows if str(i.get('id'))==k),None); p=float((x or {}).get('mkt') or v.get('price',0)); qty=int(v.get('qty',0)); t.insert('','end',values=(v.get('name'),qty,money(p),money(p*.95*qty)))
    def trade_dialog(self):
        x=self.selected_item()
        if not x:return
        d=tk.Toplevel(self);d.title('Record a trade');d.configure(bg='#0b1220');d.resizable(False,False)
        ttk.Label(d,text='Record a trade',style='Title.TLabel').pack(anchor='w',padx=18,pady=(16,4));ttk.Label(d,text=x.get('name','Item'),style='Muted.TLabel').pack(anchor='w',padx=18)
        f=ttk.Frame(d,padding=18);f.pack(); side=tk.StringVar(value='Buy'); qty=tk.StringVar(value='1'); price=tk.StringVar(value=f"{float(x.get('minp') or 0)/10000:.4f}")
        ttk.Label(f,text='Action').grid(row=0,column=0,sticky='w',pady=5);ttk.Combobox(f,textvariable=side,values=['Buy','Sell'],state='readonly',width=15).grid(row=0,column=1,padx=10)
        ttk.Label(f,text='Quantity').grid(row=1,column=0,sticky='w',pady=5);ttk.Entry(f,textvariable=qty).grid(row=1,column=1,padx=10)
        ttk.Label(f,text='Price per item (gold)').grid(row=2,column=0,sticky='w',pady=5);ttk.Entry(f,textvariable=price).grid(row=2,column=1,padx=10)
        def add():
            try:q=int(qty.get());p=float(price.get())*10000
            except ValueError:return messagebox.showerror('Check values','Enter a whole quantity and numeric gold price.')
            self.user['ledger'].append({'t':int(time.time()),'id':str(x['id']),'name':x.get('name'),'side':side.get(),'qty':q,'unit':p});self.save_user();d.destroy();self.show_trades()
        ttk.Button(f,text='Save trade',style='Accent.TButton',command=add).grid(row=3,column=0,columnspan=2,pady=10,sticky='ew')
    def show_trades(self):
        d=tk.Toplevel(self);d.title('Trade ledger');d.geometry('760x460');d.configure(bg='#0b1220');ttk.Label(d,text='Trade ledger',style='Title.TLabel').pack(anchor='w',padx=18,pady=16)
        t=ttk.Treeview(d,columns=('date','side','item','qty','unit','total'),show='headings')
        for c,l,w in [('date','Date',150),('side','Action',70),('item','Item',230),('qty','Qty',70),('unit','Unit price',120),('total','Net total',120)]:t.heading(c,text=l);t.column(c,width=w,anchor='w' if c in ('item','date') else 'center')
        t.pack(fill='both',expand=True,padx=18,pady=(0,18));profit=0
        for a in reversed(self.user['ledger'][-500:]):
            gross=a['qty']*a['unit'];net=gross*.95 if a['side']=='Sell' else gross;profit+=net if a['side']=='Sell' else -net;t.insert('','end',values=(datetime.fromtimestamp(a['t']).strftime('%d %b %H:%M'),a['side'],a['name'],a['qty'],money(a['unit']),money(net)))
        ttk.Label(d,text='Recorded net cash flow (excludes deposits and unsold stock): '+money(round(profit)),style='Muted.TLabel').pack(anchor='w',padx=18,pady=(0,12))
    def flip_dialog(self):
        x=self.selected_item()
        if not x:return
        d=tk.Toplevel(self);d.title('Flip calculator');d.configure(bg='#0b1220');d.resizable(False,False);ttk.Label(d,text='Flip calculator',style='Title.TLabel').pack(anchor='w',padx=18,pady=(16,4));ttk.Label(d,text=x.get('name','Item'),style='Muted.TLabel').pack(anchor='w',padx=18)
        f=ttk.Frame(d,padding=18);f.pack(); qty=tk.StringVar(value='1');buy=tk.StringVar(value=f"{float(x.get('minp') or 0)/10000:.4f}");sell=tk.StringVar(value=f"{float(x.get('mkt') or 0)/10000:.4f}");dep=tk.StringVar(value='0')
        for n,(lab,var) in enumerate([('Quantity',qty),('Buy price each (gold)',buy),('Sell price each (gold)',sell),('Deposit total (gold)',dep)]):ttk.Label(f,text=lab).grid(row=n,column=0,sticky='w',pady=5);ttk.Entry(f,textvariable=var,width=18).grid(row=n,column=1,padx=10)
        out=ttk.Label(f,text='',style='CardValue.TLabel');out.grid(row=5,column=0,columnspan=2,pady=12)
        def calc():
            try:q=int(qty.get());b=float(buy.get())*10000;s=float(sell.get())*10000;deposit=float(dep.get())*10000
            except ValueError:return out.config(text='Enter valid numbers')
            profit=s*q*.95-b*q-deposit;out.config(text=f"Net {money(round(profit))}  ·  ROI {profit/(b*q)*100:.1f}%" if b*q else f'Net {money(round(profit))}')
        ttk.Button(f,text='Calculate net profit',style='Accent.TButton',command=calc).grid(row=4,column=0,columnspan=2,sticky='ew');calc()
    def chart_dialog(self):
        x=self.selected_item()
        if not x:return
        key=str(x['id'])+':'+str(x.get('bkey','')); pts=self.history.get(key,[]);d=tk.Toplevel(self);d.title('Price history · '+x.get('name','Item'));d.geometry('760x440');d.configure(bg='#0b1220');ttk.Label(d,text=x.get('name','Item'),style='Title.TLabel').pack(anchor='w',padx=18,pady=(16,0));ttk.Label(d,text=f'{len(pts)} saved snapshots · market value in copper converted to gold',style='Muted.TLabel').pack(anchor='w',padx=18,pady=5)
        c=tk.Canvas(d,bg='#101a2a',highlightthickness=0);c.pack(fill='both',expand=True,padx=18,pady=18)
        def draw(_e=None):
            c.delete('all');w=c.winfo_width();h=c.winfo_height(); vals=[float(a.get('m') or 0)/10000 for a in pts if a.get('m')];
            if len(vals)<2:return c.create_text(w/2,h/2,text='Collect more hourly snapshots to build a chart.',fill='#b9c8db',font=('Segoe UI',12))
            lo=min(vals);hi=max(vals);span=max(hi-lo,0.01);coords=[]
            for i,v in enumerate(vals):coords.extend([30+i*(w-60)/(len(vals)-1),h-30-(v-lo)*(h-60)/span])
            c.create_line(*coords,fill='#32d0ad',width=3,smooth=True);c.create_text(40,18,anchor='w',text=f'Low {lo:.2f}g',fill='#91a2b9');c.create_text(w-40,18,anchor='e',text=f'High {hi:.2f}g',fill='#91a2b9')
        c.bind('<Configure>',draw);d.after(100,draw)
    def render(self):
        if not hasattr(self,'table'):return
        count={'buys':0,'sells':0,'demand':0}
        for x in self.rows:
            _,s,_=self.stats(x); count['buys']+=s.startswith('BUY'); count['sells']+=s.startswith('SELL'); count['demand']+=float(x.get('sold_per_day') or 0)>=100
        self.cards['items'].config(text=f'{len(self.rows):,}');
        for k,v in count.items():self.cards[k].config(text=f'{v:,}')
        mode=self.mode.get(); q=self.query.get().casefold(); chosen=[]
        for x in self.rows:
            name=str(x.get('name') or 'Unknown')
            if q and q not in name.casefold():continue
            margin,s,t=self.stats(x); sold=float(x.get('sold_per_day') or 0)
            if mode=='Buy opportunities' and not s.startswith('BUY'):continue
            if mode=='Sell candidates' and not s.startswith('SELL'):continue
            if mode=='High demand' and sold<100:continue
            chosen.append((x,margin,s,t))
        chosen.sort(key=lambda a: (a[2].startswith('BUY'),float(a[0].get('sold_per_day') or 0)),reverse=True); self.table.delete(*self.table.get_children())
        for x,margin,s,t in chosen[:2500]:
            ch=x.get('chg24'); tag='buy' if s.startswith('BUY') else ('sell' if s.startswith('SELL') else 'watch'); iid=str(x.get('id'))+'|'+str(x.get('bkey',''))
            hist=self.history.get(str(x.get('id'))+':'+str(x.get('bkey','')),[]); confidence='Low · <4 scans' if len(hist)<4 else ('Medium · <24 scans' if len(hist)<24 else 'High · 24+ scans')
            self.table.insert('','end',iid=iid,tags=(tag,),values=(x.get('name','Unknown')+(' '+str(x.get('sfx')) if x.get('sfx') else ''),money(x.get('minp')),money(x.get('mkt')),money(round(margin)),f"{int(x.get('qty') or 0):,}",f"{float(x.get('sold_per_day') or 0):,.1f}",'—' if ch is None else f'{float(ch):+.1f}%',confidence,s,t))
    def sort(self,col):
        items=[(self.table.set(i,col),i) for i in self.table.get_children('')]; reverse=getattr(self,'rev',{}).get(col,False)
        def key(a):
            v=a[0]
            if col in ('qty','sales','trend'):
                try:return float(v.replace(',','').replace('%',''))
                except:return 0
            if col in ('buy','market','margin'):
                try:g,s,c=v.replace('g',' ').replace('s',' ').replace('c',' ').split();return int(g)*10000+int(s)*100+int(c)
                except:return 0
            return v.casefold()
        items.sort(key=key,reverse=reverse); self.rev=getattr(self,'rev',{});self.rev[col]=not reverse
        for i,(_,iid) in enumerate(items):self.table.move(iid,'',i)
    def open_item(self,e=None):
        sel=self.table.selection()
        if sel:webbrowser.open(HOME+'/item/'+sel[0].split('|')[0])
    def auto(self):self.refresh();self.after(3600000,self.auto)

if __name__=='__main__':Market().mainloop()
