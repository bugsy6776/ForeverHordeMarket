import json, os, threading, time, urllib.request, urllib.parse, webbrowser, sys, subprocess, hashlib, math
from datetime import datetime
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox, filedialog
from profiteer_scan import find_saved_variables, read_saved_scan

API='https://umbralmarket.com/api/forever/v1'; HOME='https://umbralmarket.com/forever'
VERSION='1.0.15'; DEFAULT_UPDATE_REPO='bugsy6776/ForeverHordeMarket'
APPDIR=os.path.join(os.environ.get('LOCALAPPDATA',os.path.expanduser('~')),'ForeverHordeMarket')
STORE=os.path.join(APPDIR,'history.json'); USERSTORE=os.path.join(APPDIR,'portfolio.json')
APP_ICON=os.path.join(getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__))),'ForeverHordeMarket.ico')

# WoW item classes and their classic-era subclasses. Keeping this mapping in
# the app means filters remain useful even when only a subset is listed today.
ITEM_CLASSES={0:'Consumables',1:'Containers',2:'Weapons',3:'Gems',4:'Armor',5:'Reagents',6:'Projectiles',7:'Trade Goods',8:'Item Enhancements',9:'Recipes',10:'Currency (obsolete)',11:'Quivers (obsolete)',12:'Quest Items',13:'Keys',14:'Permanent Items (obsolete)',15:'Miscellaneous',16:'Glyphs',17:'Battle Pets',18:'WoW Tokens',19:'Profession Items'}
ITEM_SUBCLASSES={
    0:{0:'Consumable',1:'Potion',2:'Elixir',3:'Flask',4:'Scroll',5:'Food & Drink',6:'Item Enhancement',7:'Bandage',8:'Other'},
    1:{0:'Bag',1:'Soul Bag',2:'Herb Bag',3:'Enchanting Bag',4:'Engineering Bag',5:'Gem Bag',6:'Mining Bag',7:'Leatherworking Bag',8:'Inscription Bag'},
    2:{0:'One-Handed Axes',1:'Two-Handed Axes',2:'Bows',3:'Guns',4:'One-Handed Maces',5:'Two-Handed Maces',6:'Polearms',7:'One-Handed Swords',8:'Two-Handed Swords',9:'Obsolete Weapons',10:'Staves',11:'Exotic Weapons',12:'Exotic Weapons',13:'Fist Weapons',14:'Tools',15:'Daggers',16:'Thrown',17:'Spears',18:'Crossbows',19:'Wands',20:'Fishing Poles'},
    3:{0:'Red Gems',1:'Blue Gems',2:'Yellow Gems',3:'Purple Gems',4:'Green Gems',5:'Orange Gems',6:'Meta Gems',7:'Simple Gems',8:'Prismatic Gems'},
    4:{0:'Miscellaneous Armor',1:'Cloth',2:'Leather',3:'Mail',4:'Plate',6:'Shields',7:'Librams',8:'Idols',9:'Totems',10:'Sigils',11:'Relics'},
    6:{0:'Wands & Ammo',1:'Bolts',2:'Arrows',3:'Bullets',4:'Thrown'},
    7:{0:'Trade Goods',1:'Parts',2:'Explosives',3:'Devices',4:'Jewelcrafting',5:'Cloth',6:'Leather',7:'Metal & Stone',8:'Meat',9:'Herbs',10:'Elemental',11:'Other Materials',12:'Enchanting',13:'Materials',14:'Armor Enchantments',15:'Weapon Enchantments'},
    8:{0:'Head',1:'Neck',2:'Shoulders',3:'Cloaks',4:'Chest',5:'Wrists',6:'Hands',7:'Waist',8:'Legs',9:'Feet',10:'Fingers',11:'Trinkets',12:'One-Handed',13:'Off-Hand',14:'Ranged',15:'Two-Handed'},
    9:{0:'Books',1:'Leatherworking',2:'Tailoring',3:'Engineering',4:'Blacksmithing',5:'Cooking',6:'Alchemy',7:'First Aid',8:'Enchanting',9:'Fishing',10:'Jewelcrafting'},
    10:{0:'Currency'},11:{0:'Obsolete Quiver',1:'Obsolete Bolt',2:'Quivers',3:'Ammo Pouches'},12:{0:'Quest Items'},13:{0:'Keys',1:'Lockpicks'},14:{0:'Permanent Items'},
    15:{0:'Junk',1:'Reagents',2:'Companion Pets',3:'Holiday',4:'Other',5:'Mounts',6:'Mount Equipment'},16:{1:'Warrior Glyphs',2:'Paladin Glyphs',3:'Hunter Glyphs',4:'Rogue Glyphs',5:'Priest Glyphs',6:'Death Knight Glyphs',7:'Shaman Glyphs',8:'Mage Glyphs',9:'Warlock Glyphs',11:'Druid Glyphs'},17:{0:'Battle Pets'},18:{0:'WoW Tokens'},19:{0:'Profession Items'}
}
MATERIAL_CLASS_IDS={5,7}
MARKET_VIEWS=('Overview','Buy','Sell','Watchlist','Trades')

def money(c):
    if c is None: return '—'
    c=int(c); sign='-' if c<0 else ''; c=abs(c); return f'{sign}{c//10000}g {(c//100)%100:02d}s {c%100:02d}c'
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'ForeverHordeMarket/1.0','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=35) as r: return json.loads(r.read().decode())

class Market(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('Horde Market · Forever Market Desk'); self.geometry('1530x900'); self.minsize(1120,700); self.configure(bg='#080e19')
        try: self.iconbitmap(APP_ICON)
        except tk.TclError: pass
        self.rows=[]; self.busy=False; self.mode=tk.StringVar(value='Overview'); self.query=tk.StringVar(); self.category=tk.StringVar(value='All categories'); self.subcategory=tk.StringVar(value='All types'); self.demand_filter=tk.StringVar(value='Any demand'); self.status=tk.StringVar(value='Connecting to the live EU PvP Horde market…'); self.toast_after=None
        try: self.history=json.load(open(STORE,encoding='utf8'))
        except Exception: self.history={}
        try: self.user=json.load(open(USERSTORE,encoding='utf8'))
        except Exception: self.user={'watch':{},'inventory':{},'ledger':[],'alerted':{}}
        self.user.setdefault('watch',{}); self.user.setdefault('inventory',{}); self.user.setdefault('ledger',[]); self.user.setdefault('alerted',{}); self.user.setdefault('update_repo',DEFAULT_UPDATE_REPO)
        self.user.setdefault('settings',{})
        defaults={'budget_gold':0.0,'item_cap_gold':0.0,'ah_cut_pct':5.0,'deposit_gold':0.0,'target_roi_pct':20.0}
        for key,value in defaults.items(): self.user['settings'].setdefault(key,value)
        saved_columns=self.user.get('visible_columns')
        if not isinstance(saved_columns,dict):saved_columns={}
        self.column_visibility={c:bool(saved_columns.get(c,True)) for c in ('name','category','type','buy','target','expected','margin','qty','demand','confidence','trend','signal')}
        if not any(self.column_visibility.values()):self.column_visibility['name']=True
        self.table_density=self.user.get('table_density','Comfortable') if self.user.get('table_density') in ('Comfortable','Compact') else 'Comfortable'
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
        s.configure('Sidebar.TFrame',background='#0b1421'); s.configure('SidebarBrand.TLabel',background='#0b1421',foreground='#f1f7fd',font=('Segoe UI Semibold',12)); s.configure('SidebarMuted.TLabel',background='#0b1421',foreground='#7890a8',font=('Segoe UI',8))
        s.configure('PanelTitle.TLabel',background='#111c2b',foreground='#f4f8fc',font=('Segoe UI Semibold',13)); s.configure('DetailKey.TLabel',background='#111c2b',foreground='#8fa4bc',font=('Segoe UI',9)); s.configure('DetailValue.TLabel',background='#111c2b',foreground='#e5eef8',font=('Segoe UI Semibold',9))
        s.configure('Status.TFrame',background='#101b2a'); s.configure('Status.TLabel',background='#101b2a',foreground='#a9bbce',font=('Segoe UI',9)); s.configure('Toolbar.TLabel',background='#080e19',foreground='#90a3bc',font=('Segoe UI',9)); s.configure('Toast.TLabel',background='#153b35',foreground='#c4ffeb',padding=(14,9),font=('Segoe UI Semibold',9))
        s.configure('Tool.TMenubutton',background='#182638',foreground='#c9d6e6',padding=(13,9),font=('Segoe UI Semibold',9),borderwidth=0); s.map('Tool.TMenubutton',background=[('active','#253a51')],foreground=[('active','#ffffff')])
        s.configure('TEntry',fieldbackground='#101b2a',foreground='#edf4fb',insertcolor='white',padding=9,bordercolor='#26384e')
        s.configure('TCombobox',background='#182638',fieldbackground='#101b2a',foreground='#edf4fb',padding=8,bordercolor='#26384e',lightcolor='#26384e',darkcolor='#26384e',arrowcolor='#75e5c8')
        s.map('TCombobox',background=[('active','#253a51'),('readonly','#182638')],fieldbackground=[('readonly','#101b2a'),('focus','#132538')],foreground=[('readonly','#edf4fb'),('disabled','#7c8ea3')],arrowcolor=[('disabled','#708398')],selectbackground=[('readonly','#174941')],selectforeground=[('readonly','#ffffff')])
        scrollbar_base={'troughcolor':'#0b1421','background':'#1b4842','bordercolor':'#0b1421','lightcolor':'#1b4842','darkcolor':'#102d2d','arrowcolor':'#8fa4bc','arrowsize':8,'relief':'flat'}
        for orientation,width in [('Vertical',11),('Horizontal',10)]:
            style_name=f'Market.{orientation}.TScrollbar'
            s.configure(style_name,**scrollbar_base,width=width)
            s.map(style_name,background=[('pressed','#33d3ae'),('active','#34756b')],arrowcolor=[('active','#75e5c8')],bordercolor=[('active','#0b1421')])
        # Tk renders the dropdown choices as a Listbox inside the themed widget.
        # Style that popup separately so it does not fall back to Windows white.
        for option,value in [('Background','#101b2a'),('Foreground','#edf4fb'),('selectBackground','#174941'),('selectForeground','#ffffff'),('highlightColor','#33d3ae'),('highlightBackground','#26384e')]:
            self.option_add(f'*TCombobox*Listbox*{option}',value)
        s.configure('Treeview',background='#0d1725',fieldbackground='#0d1725',foreground='#dce7f3',rowheight=39,borderwidth=0,font=('Segoe UI',9)); s.configure('Treeview.Heading',background='#152337',foreground='#94aac2',padding=(10,12),font=('Segoe UI Semibold',9),relief='flat'); s.map('Treeview',background=[('selected','#174941')],foreground=[('selected','#ffffff')]); s.map('Treeview.Heading',background=[('active','#1e3048')])
    def ui(self):
        shell=ttk.Frame(self); shell.pack(fill='both',expand=True)
        sidebar=ttk.Frame(shell,style='Sidebar.TFrame',padding=(14,18)); sidebar.pack(side='left',fill='y'); sidebar.configure(width=196); sidebar.pack_propagate(False)
        brandrow=ttk.Frame(sidebar,style='Sidebar.TFrame'); brandrow.pack(fill='x',pady=(2,20))
        brand=tk.Canvas(brandrow,width=44,height=44,bg='#0b1421',highlightthickness=0); brand.pack(side='left',padx=(0,10))
        try:
            self.brand_image=tk.PhotoImage(file=os.path.join(getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__))),'ForeverHordeMarket-Logo.png')).subsample(21,21)
            brand.create_image(22,22,image=self.brand_image)
        except tk.TclError:
            brand.create_oval(2,2,42,42,fill='#153b3b',outline='#32d0ad',width=2); brand.create_text(22,22,text='H',fill='#74e8cc',font=('Segoe UI Semibold',19))
        brandtext=ttk.Frame(brandrow,style='Sidebar.TFrame'); brandtext.pack(side='left',fill='x',expand=True)
        ttk.Label(brandtext,text='MARKET DESK',style='SidebarBrand.TLabel').pack(anchor='w')
        ttk.Label(brandtext,text='FOREVER · EU PVP HORDE',style='SidebarMuted.TLabel').pack(anchor='w',pady=(2,0))
        ttk.Separator(sidebar).pack(fill='x',pady=(0,16))
        ttk.Label(sidebar,text='WORKSPACE',style='SidebarMuted.TLabel').pack(anchor='w',padx=7,pady=(0,8))
        self.nav_buttons={}
        for label in MARKET_VIEWS:
            b=ttk.Button(sidebar,text=label,style='Nav.TButton',command=lambda m=label:self.set_mode(m)); b.pack(fill='x',pady=2); self.nav_buttons[label]=b
        ttk.Frame(sidebar,style='Sidebar.TFrame').pack(fill='both',expand=True)
        ttk.Separator(sidebar).pack(fill='x',pady=(0,10))
        ttk.Label(sidebar,text='Targets include fees and ROI\nestimates only · no guaranteed sale',style='SidebarMuted.TLabel',wraplength=155,justify='left').pack(anchor='w',padx=7,pady=(0,8))

        content=ttk.Frame(shell,padding=(24,17,24,12)); content.pack(side='left',fill='both',expand=True)
        head=ttk.Frame(content); head.pack(fill='x',pady=(0,10))
        titlebox=ttk.Frame(head); titlebox.pack(side='left',fill='x',expand=True)
        ttk.Label(titlebox,text='FOREVER MARKET  /  EU PVP · HORDE',style='Muted.TLabel').pack(anchor='w')
        self.page_heading=ttk.Label(titlebox,text='Overview',style='Title.TLabel'); self.page_heading.pack(anchor='w',pady=(1,0))
        ttk.Label(titlebox,text='Find a safe entry price. Track demand. Plan your next trade.',style='Muted.TLabel').pack(anchor='w')
        right=ttk.Frame(head); right.pack(side='right',anchor='center')
        ttk.Label(right,text='v'+VERSION,style='Muted.TLabel').pack(side='right',padx=(10,0))
        ttk.Button(right,text='Check updates',command=self.check_updates).pack(side='right',padx=(7,0))
        ttk.Button(right,text='↻  Refresh',style='Accent.TButton',command=self.refresh).pack(side='right',padx=(0,7))
        more=ttk.Menubutton(right,text='Tools  ▾',style='Tool.TMenubutton'); more.pack(side='right',padx=(0,7))
        tool_menu=tk.Menu(more,tearoff=0,bg='#111c2b',fg='#dce7f3',activebackground='#1b4842',activeforeground='#a5ffe9',font=('Segoe UI',9),borderwidth=0)
        for label,fn in [('Portfolio, gold budget & targets',self.settings_dialog),('My stock / sell planner',self.show_inventory),('Import Forever Profiteer scan file…',self.choose_profiteer_file),('Recheck local scan',lambda:self.poll_profiteer(force=True,schedule=False)),('Trade history',self.show_trades),('Flip calculator for selected item',self.flip_dialog),('Price history for selected item',self.chart_dialog),('Connect WoW trades',self.connect_bridge)]: tool_menu.add_command(label=label,command=fn)
        more.configure(menu=tool_menu)
        statusbar=ttk.Frame(content,style='Status.TFrame',padding=(11,8)); statusbar.pack(fill='x',pady=(0,12))
        self.status_dot=ttk.Label(statusbar,text='●',background='#101b2a',foreground='#32d3ae',font=('Segoe UI',10)); self.status_dot.pack(side='left')
        ttk.Label(statusbar,textvariable=self.status,style='Status.TLabel').pack(side='left',padx=(7,0))

        cards=ttk.Frame(content); cards.pack(fill='x',pady=(0,12)); self.cards={}; self.card_buttons={}
        specs=[('items','ITEMS TRACKED','Overview','#48a9ff'),('buys','BUY TARGETS','Buy','#33d3ae'),('watch','WATCHLIST','Watchlist','#b397ff'),('profit','REALIZED NET P/L','Trades','#f2bd62')]
        for k,label,target,color in specs:
            c=ttk.Frame(cards,style='Card.TFrame',padding=(15,12)); c.pack(side='left',fill='x',expand=True,padx=(0,9)); c.configure(cursor='hand2')
            accent=tk.Frame(c,bg=color,width=3); accent.pack(side='left',fill='y',padx=(0,11))
            body=ttk.Frame(c,style='Card.TFrame'); body.pack(side='left',fill='x')
            ttk.Label(body,text=label,style='CardLabel.TLabel').pack(anchor='w')
            v=ttk.Label(body,text='—',style='CardValue.TLabel'); v.pack(anchor='w',pady=(3,0)); self.cards[k]=v
            self.card_buttons[k]=c
            for widget in (c,accent,body,*body.winfo_children()): widget.bind('<Button-1>',lambda e,m=target:self.set_mode(m))
        self.update_nav()
        filter_card=ttk.Frame(content,style='Card.TFrame',padding=(12,11)); filter_card.pack(fill='x',pady=(0,9))
        ttk.Label(filter_card,text='SEARCH',style='CardLabel.TLabel').pack(side='left',padx=(2,7))
        self.search_entry=ttk.Entry(filter_card,textvariable=self.query,width=22); self.search_entry.pack(side='left',fill='x',expand=True,padx=(0,13))
        ttk.Label(filter_card,text='CATEGORY',style='CardLabel.TLabel').pack(side='left',padx=(0,6))
        self.category_box=ttk.Combobox(filter_card,textvariable=self.category,state='readonly',width=16,values=self.category_options()); self.category_box.pack(side='left',padx=(0,10)); self.category_box.bind('<<ComboboxSelected>>',self.category_changed)
        ttk.Label(filter_card,text='TYPE',style='CardLabel.TLabel').pack(side='left',padx=(0,6))
        self.type_box=ttk.Combobox(filter_card,textvariable=self.subcategory,state='readonly',width=16,values=('All types',)); self.type_box.pack(side='left',padx=(0,10)); self.type_box.bind('<<ComboboxSelected>>',lambda _e:self.render())
        ttk.Label(filter_card,text='DEMAND',style='CardLabel.TLabel').pack(side='left',padx=(0,6))
        ttk.Combobox(filter_card,textvariable=self.demand_filter,state='readonly',width=12,values=('Any demand','High','Steady','Occasional','Slow','Unknown')).pack(side='left')
        self.query.trace_add('write',lambda *_:self.render())
        self.demand_filter.trace_add('write',lambda *_:self.render())
        filter_actions=ttk.Frame(content); filter_actions.pack(fill='x',pady=(0,7))
        ttk.Button(filter_actions,text='Clear filters',command=self.clear_filters).pack(side='left')
        self.result_label=ttk.Label(filter_actions,text='Loading market items…',style='Toolbar.TLabel'); self.result_label.pack(side='left',padx=10)
        density_button=ttk.Menubutton(filter_actions,text='Rows: '+self.table_density,style='Tool.TMenubutton'); density_button.pack(side='right',padx=(7,0))
        density_menu=tk.Menu(density_button,tearoff=0,bg='#111c2b',fg='#dce7f3',activebackground='#1b4842',activeforeground='#a5ffe9',font=('Segoe UI',9),borderwidth=0)
        for density in ('Comfortable','Compact'): density_menu.add_command(label=density,command=lambda value=density:self.set_table_density(value))
        density_button.configure(menu=density_menu); self.density_button=density_button
        columns_button=ttk.Menubutton(filter_actions,text='Columns  ▾',style='Tool.TMenubutton'); columns_button.pack(side='right')
        columns_menu=tk.Menu(columns_button,tearoff=0,bg='#111c2b',fg='#dce7f3',activebackground='#1b4842',activeforeground='#a5ffe9',font=('Segoe UI',9),borderwidth=0)
        labels=[('name','Item'),('category','Category'),('type','Type'),('buy','Lowest buyout'),('target','Buy target'),('expected','Expected sale'),('margin','Net / unit'),('qty','Listed'),('demand','Demand'),('confidence','Confidence'),('trend','24h trend'),('signal','Signal')]
        self.column_vars={}
        for key,label in labels:
            var=tk.BooleanVar(value=self.column_visibility[key]); self.column_vars[key]=var; columns_menu.add_checkbutton(label=label,variable=var,command=self.update_visible_columns)
        columns_button.configure(menu=columns_menu)
        market_area=ttk.Frame(content); market_area.pack(fill='both',expand=True,pady=(0,9))
        self.build_details_panel(market_area)
        table_shell=ttk.Frame(market_area,style='Card.TFrame',padding=1); table_shell.pack(side='left',fill='both',expand=True)
        grid=ttk.Frame(table_shell,style='Card.TFrame'); grid.pack(fill='both',expand=True,padx=1,pady=1)
        cols=('name','category','type','buy','target','expected','margin','qty','demand','confidence','trend','signal'); self.table=ttk.Treeview(grid,columns=cols,show='headings')
        labels=['Item','Category','Type','Lowest buyout','Buy target','Expected sale','Net / unit','Listed','Demand estimate','Confidence','24h','Signal']; widths=[220,112,130,105,105,105,95,65,115,95,60,170]
        for c,l,w in zip(cols,labels,widths): self.table.heading(c,text=l,command=lambda col=c:self.sort(col)); self.table.column(c,width=w,anchor='w' if c in ('name','category','type','signal') else 'center')
        self.table.configure(displaycolumns=tuple(c for c in cols if self.column_visibility.get(c,True)))
        ttk.Style(self).configure('Treeview',rowheight=29 if self.table_density=='Compact' else 39)
        self.table.tag_configure('buy',foreground='#70e1c2'); self.table.tag_configure('sell',foreground='#f5c66d'); self.table.tag_configure('watch',foreground='#b9c6d7'); self.table.tag_configure('loss',foreground='#ff8c92')
        scroll=ttk.Scrollbar(grid,orient='vertical',style='Market.Vertical.TScrollbar',command=self.table.yview); scroll.pack(side='right',fill='y'); xscroll=ttk.Scrollbar(grid,orient='horizontal',style='Market.Horizontal.TScrollbar',command=self.table.xview); xscroll.pack(side='bottom',fill='x'); self.table.pack(side='left',fill='both',expand=True); self.table.configure(yscrollcommand=scroll.set,xscrollcommand=xscroll.set); self.table.bind('<Double-1>',self.open_item); self.table.bind('<<TreeviewSelect>>',self.update_selection)
        self.table.bind('<Button-3>',self.item_context_menu)
        self.empty_state=tk.Frame(grid,bg='#0d1725'); self.empty_title=tk.Label(self.empty_state,text='Waiting for a market snapshot…',bg='#0d1725',fg='#e9eff8',font=('Segoe UI Semibold',15)); self.empty_title.pack(pady=(28,5)); self.empty_note=tk.Label(self.empty_state,text='Market items will appear here when data is ready.',bg='#0d1725',fg='#90a3bc',font=('Segoe UI',9)); self.empty_note.pack(); ttk.Button(self.empty_state,text='Clear filters',command=self.clear_filters).pack(pady=(14,28)); self.empty_state.place_forget()
        foot=ttk.Frame(content); foot.pack(fill='x'); ttk.Label(foot,text='Estimated market signals · verify prices in game before trading',style='Muted.TLabel').pack(side='left'); self.source_link=ttk.Label(foot,text='Data by Umbral Market',style='Muted.TLabel',cursor='hand2'); self.source_link.pack(side='right'); self.source_link.bind('<Button-1>',lambda e:webbrowser.open(HOME))
        self.toast_label=tk.Label(content,text='',bg='#153b35',fg='#c4ffeb',font=('Segoe UI Semibold',9),padx=14,pady=9)
        self.update_subcategories(); self.bind('<Escape>',lambda _e:self.clear_filters())
    def clear_search_hint(self,_event=None): pass
    def restore_search_hint(self,_event=None): pass
    def clear_filters(self):
        self.query.set(''); self.category.set('All categories'); self.demand_filter.set('Any demand'); self.update_subcategories(); self.render()
    def category_options(self):
        observed=sorted({self.category_name(x) for x in self.rows if self.class_id(x) not in ITEM_CLASSES and self.class_id(x)>=0})
        return ('All categories','Materials')+tuple(ITEM_CLASSES.values())+tuple(observed)+('Other / Unknown',)
    def category_changed(self,_event=None):
        self.update_subcategories(); self.render()
    def update_subcategories(self):
        selected=self.category.get(); options=['All types']
        if selected=='Materials': options.extend(['Reagents']+list(ITEM_SUBCLASSES.get(7,{}).values()))
        else:
            class_id=next((k for k,v in ITEM_CLASSES.items() if v==selected),None)
            if class_id is not None: options.extend(ITEM_SUBCLASSES.get(class_id,{}).values())
            observed=sorted({self.type_name(x) for x in self.rows if self.category_name(x)==selected and self.type_name(x)})
            options.extend(observed)
        self.type_box.configure(values=tuple(dict.fromkeys(options))); self.subcategory.set('All types')
    def set_mode(self,mode):
        if mode=='Trades':
            self.show_trades(); return
        self.mode.set(mode); self.update_nav(); self.render()
    def update_nav(self):
        for mode,button in getattr(self,'nav_buttons',{}).items(): button.configure(style='NavActive.TButton' if mode==self.mode.get() else 'Nav.TButton')
        if hasattr(self,'page_heading'): self.page_heading.config(text=self.mode.get())
    def build_details_panel(self,parent):
        panel=ttk.Frame(parent,style='Card.TFrame',padding=(14,9)); panel.pack(side='right',fill='y',padx=(12,0)); panel.configure(width=294); panel.pack_propagate(False)
        ttk.Label(panel,text='ITEM OPPORTUNITY',style='CardLabel.TLabel').pack(anchor='w')
        self.detail_title=ttk.Label(panel,text='Select an item',style='PanelTitle.TLabel',wraplength=255,justify='left'); self.detail_title.pack(anchor='w',pady=(5,2))
        self.detail_meta=ttk.Label(panel,text='Choose a row to see its market context.',style='Muted.TLabel',wraplength=255,justify='left'); self.detail_meta.pack(anchor='w')
        self.detail_signal=ttk.Label(panel,text='NO ITEM SELECTED',style='CardLabel.TLabel'); self.detail_signal.pack(anchor='w',pady=(8,5))
        ttk.Separator(panel).pack(fill='x',pady=(0,5))
        self.detail_values={}
        for key,label in [('target','Buy at or below'),('buy','Lowest buyout'),('expected','Expected sale'),('profit','Net per item'),('demand','Demand / listings'),('fees','Fee allowance')]:
            row=ttk.Frame(panel,style='Card.TFrame'); row.pack(fill='x',pady=1)
            ttk.Label(row,text=label,style='DetailKey.TLabel').pack(side='left')
            value=ttk.Label(row,text='—',style='DetailValue.TLabel',wraplength=165,justify='right'); value.pack(side='right'); self.detail_values[key]=value
        ttk.Separator(panel).pack(fill='x',pady=(5,6))
        self.detail_note=ttk.Label(panel,text='Select a market item to see its recommendation and freshness.',style='Muted.TLabel',wraplength=255,justify='left'); self.detail_note.pack(anchor='w',fill='x')
        self.detail_freshness=ttk.Label(panel,text='',style='Muted.TLabel',wraplength=255); self.detail_freshness.pack(anchor='w',pady=(3,4))
        self.watch_button=ttk.Button(panel,text='☆  Watch at target',command=self.watch_dialog,state='disabled'); self.watch_button.pack(fill='x',pady=(1,4))
        row=ttk.Frame(panel,style='Card.TFrame'); row.pack(fill='x',pady=(0,5))
        self.trade_button=ttk.Button(row,text='Record trade',command=self.trade_dialog,state='disabled'); self.trade_button.pack(side='left',fill='x',expand=True,padx=(0,4))
        self.stock_button=ttk.Button(row,text='Track stock',command=self.sell_dialog,state='disabled'); self.stock_button.pack(side='left',fill='x',expand=True,padx=(4,0))
        row=ttk.Frame(panel,style='Card.TFrame'); row.pack(fill='x')
        self.detail_button=ttk.Button(row,text='Full breakdown',command=self.item_dialog,state='disabled'); self.detail_button.pack(side='left',fill='x',expand=True,padx=(0,4))
        self.history_button=ttk.Button(row,text='Price history',command=self.chart_dialog,state='disabled'); self.history_button.pack(side='left',fill='x',expand=True,padx=(4,0))
    def set_status(self,text,kind='info'):
        self.status.set(text)
        colors={'ok':'#32d3ae','loading':'#62b5ff','warning':'#f2bd62','error':'#ff8c92','info':'#32d3ae'}
        if hasattr(self,'status_dot'): self.status_dot.configure(foreground=colors.get(kind,'#32d3ae'))
    def show_toast(self,text):
        if not hasattr(self,'toast_label'):return
        if self.toast_after:
            try:self.after_cancel(self.toast_after)
            except tk.TclError:pass
        self.toast_label.configure(text=text); self.toast_label.place(relx=1.0,rely=1.0,x=-10,y=-8,anchor='se'); self.toast_label.lift()
        self.toast_after=self.after(2600,lambda:self.toast_label.place_forget())
    def update_visible_columns(self):
        visible=[c for c,var in self.column_vars.items() if var.get()]
        if not visible:
            self.column_vars['name'].set(True); visible=['name']
        self.column_visibility={c:c in visible for c in self.column_vars}
        self.table.configure(displaycolumns=tuple(c for c in self.table['columns'] if c in visible))
        self.user['visible_columns']=self.column_visibility.copy(); self.save_user(); self.show_toast(f'{len(visible)} table columns visible')
    def set_table_density(self,density):
        self.table_density=density; self.user['table_density']=density; self.save_user()
        ttk.Style(self).configure('Treeview',rowheight=29 if density=='Compact' else 39)
        if hasattr(self,'density_button'):self.density_button.configure(text='Rows: '+density)
        self.show_toast(density+' row spacing selected')
    def set_empty_state(self,title,note):
        self.empty_title.configure(text=title); self.empty_note.configure(text=note); self.empty_state.place(relx=0,rely=0,relwidth=1,relheight=1); self.empty_state.lift()
    def update_selection(self,_event=None):
        x=self.selected_item(silent=True)
        if not x:
            self.detail_title.config(text='Select an item'); self.detail_meta.config(text='Choose a row to see its market context.'); self.detail_signal.config(text='NO ITEM SELECTED',foreground='#8fa4bc')
            for value in self.detail_values.values():value.config(text='—')
            self.detail_note.config(text='The panel will explain the buy target, estimated return, and main risks for the selected item.'); self.detail_freshness.config(text='')
            for button in (self.watch_button,self.trade_button,self.stock_button,self.detail_button,self.history_button):button.config(state='disabled')
            return
        p=self.pricing(x); settings=self.user['settings']; name=self.item_name(x)
        self.detail_title.config(text=name); self.detail_meta.config(text=self.category_name(x)+((' · '+self.type_name(x)) if self.type_name(x) else '')+' · item '+str(x.get('id','')))
        signal_color='#70e1c2' if p['signal'].startswith('BUY') else ('#f5c66d' if p['signal'].startswith('SELL') else '#b9c6d7')
        self.detail_signal.config(text=p['signal'],foreground=signal_color)
        fee=f"{float(settings.get('ah_cut_pct',5)):g}% AH cut + {float(settings.get('deposit_gold',0)):g}g deposit"
        listed=f"{int(x.get('qty') or 0):,} listed"
        demand=f"{p['demand']} · {p['sold']:,.1f}/day · {listed}" if p['sold'] else f"{p['demand']} · {listed}"
        values={'target':money(round(p['target'])),'buy':money(round(p['buy'])),'expected':money(round(p['expected'])),'profit':money(round(p['profit'])),'demand':demand,'confidence':p['confidence'],'fees':fee}
        for key,value in values.items():self.detail_values[key].config(text=value)
        if p['confidence']=='Low': note='Limited or stale data. Verify prices and keep any test position small.'
        elif p['signal'].startswith('BUY'): note='At or below your target. Verify sale comparables and demand before buying.'
        elif p['signal'].startswith('SELL'): note='Possible exit. Check your actual cost basis and current listings.'
        elif p['demand'] in ('Slow','Unknown'): note='Weak or unknown demand can tie up gold despite an apparent margin.'
        else: note='Wait for target price or set a watch alert.'
        self.detail_note.config(text=f'{note} Confidence: {p["confidence"]}.')
        if p['age']>10**11: freshness='Data age unavailable'
        elif p['age']<60:freshness='Data updated less than a minute ago'
        elif p['age']<3600:freshness=f"Data updated {int(p['age']//60)} min ago"
        else:freshness=f"Data updated {p['age']/3600:.1f} hr ago"
        source='Forever Profiteer scan' if x.get('_profiteer_scan_time') else 'online market snapshot'
        self.detail_freshness.config(text=f'{source} · {freshness}')
        for button in (self.watch_button,self.trade_button,self.stock_button,self.detail_button,self.history_button):button.config(state='normal')
    def item_context_menu(self,event):
        row=self.table.identify_row(event.y)
        if not row:return
        self.table.selection_set(row)
        menu=tk.Menu(self,tearoff=0,bg='#111c2b',fg='#dce7f3',activebackground='#1b4842',activeforeground='#a5ffe9',font=('Segoe UI',9),borderwidth=0)
        menu.add_command(label='Watch item and set alerts',command=self.watch_dialog)
        menu.add_command(label='Record a trade',command=self.trade_dialog)
        menu.add_command(label='Calculate a flip',command=self.flip_dialog)
        menu.add_command(label='View price history',command=self.chart_dialog)
        menu.add_command(label='View item details',command=self.item_dialog)
        menu.add_command(label='Open market item page',command=lambda:webbrowser.open(HOME+'/item/'+str(self.selected_item(silent=True).get('id')) if self.selected_item(silent=True) else HOME))
        menu.tk_popup(event.x_root,event.y_root)
    @staticmethod
    def item_key(x):
        return str(x.get('id',''))+':'+str(x.get('bkey',''))+':'+str(x.get('sfx',''))
    @staticmethod
    def row_iid(x):
        return str(x.get('id',''))+'|'+str(x.get('bkey',''))+'|'+str(x.get('sfx',''))
    @staticmethod
    def item_name(x):
        name=str(x.get('name') or 'Unknown'); suffix=str(x.get('sfx') or '')
        return name+(' '+suffix if suffix and suffix.casefold() not in name.casefold() else '')
    @staticmethod
    def class_id(x):
        try:return int(x.get('cls'))
        except (TypeError,ValueError):return -1
    @staticmethod
    def subclass_id(x):
        try:return int(x.get('sub'))
        except (TypeError,ValueError):return -1
    def category_name(self,x):
        class_id=self.class_id(x)
        return ITEM_CLASSES.get(class_id,('Other / Unknown' if class_id<0 else f'Class {class_id}'))
    def type_name(self,x):
        class_id=self.class_id(x); subclass=self.subclass_id(x); mapping=ITEM_SUBCLASSES.get(class_id,{})
        if subclass in mapping:return mapping[subclass]
        return f'Other {self.category_name(x)} type ({subclass})' if mapping and subclass>=0 else ''
    def selected_item(self,silent=False):
        sel=self.table.selection()
        if not sel:
            if not silent: messagebox.showinfo('Select an item','Choose an item in the market table first.')
            return None
        iid=sel[0]
        return next((x for x in self.rows if self.row_iid(x)==iid),None)
    def refresh(self):
        if self.busy:return
        self.busy=True; self.set_status('Fetching the latest market snapshot…','loading')
        if not self.api_rows:self.render()
        threading.Thread(target=self.load,daemon=True).start()
    def load(self):
        try:
            houses=get(API+'/houses?region=eu'); p=next(x for x in houses['sets'] if x.get('ruleset')=='pvp'); d=get(API+'/items?'+urllib.parse.urlencode({'region':'eu','set':p['set'],'faction':'horde'})); fields=d['fields']; now=int(d.get('ts') or d.get('scanned') or time.time()); rows=[dict(zip(fields,x)) for x in d['rows'] if len(x)==len(fields) and x[fields.index('minp')] is not None]
            def done():
                for x in rows:
                    x['_snapshot_time']=now
                self.record_history(rows,now,'online');
                self.api_rows=rows; self.apply_profiteer_scan(); self.category_box.configure(values=self.category_options()); self.update_subcategories(); self.update_data_status(); self.busy=False; self.render()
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
                            self.set_status('Could not read the Profiteer scan file · '+error,'error')
                            return
                        new_scan=bool(stamp and stamp!=self.profiteer_last_scan)
                        self.profiteer_path=path; self.profiteer_mtime=mtime; self.profiteer_prices=prices; self.profiteer_last_scan=stamp; self.apply_profiteer_scan()
                        if new_scan and self.profiteer_applied:
                            self.record_history(self.rows,stamp,'local'); self.check_alerts()
                        self.update_data_status(); self.render()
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
    def record_history(self,rows,stamp,source):
        changed=False
        for x in rows:
            key=self.item_key(x); seq=self.history.setdefault(key,[])
            entry={'t':int(stamp),'source':source,'m':x.get('mkt') if source=='online' else None,'p':x.get('minp')}
            if seq and seq[-1].get('t')==entry['t'] and seq[-1].get('source')==source: continue
            seq.append(entry); self.history[key]=seq[-720:]; changed=True
        if changed:
            try:
                os.makedirs(os.path.dirname(STORE),exist_ok=True); tmp=STORE+'.tmp'
                with open(tmp,'w',encoding='utf8') as f: json.dump(self.history,f,separators=(',',':'))
                os.replace(tmp,STORE)
            except OSError: pass
    def update_data_status(self):
        if not self.api_rows:return
        if self.profiteer_applied:
            self.set_status(f"Profiteer local scan · {len(self.rows):,} items · {datetime.fromtimestamp(self.profiteer_last_scan).strftime('%d %b %H:%M')} · EU PvP Horde",'ok')
        elif self.profiteer_last_scan:
            self.set_status('Online snapshot · Profiteer scan is older than 24 hours; scan in game then /reload · EU PvP Horde','warning')
        else:self.set_status(f"Updated {datetime.now().strftime('%H:%M:%S')} · {len(self.api_rows):,} online items · EU PvP Horde",'ok')
    def failed(self,e): self.busy=False; self.set_status('Could not load market data · check internet and refresh · '+e,'error'); self.render()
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
    def history_for(self,x):
        key=self.item_key(x)
        legacy=str(x.get('id'))+':'+str(x.get('bkey',''))
        points=list(self.history.get(legacy,[]))
        if key!=legacy:points.extend(self.history.get(key,[]))
        unique={(int(a.get('t',0)),a.get('source','')):a for a in points}
        return sorted(unique.values(),key=lambda a:int(a.get('t',0)))
    def pricing(self,x):
        p=max(0.0,float(x.get('minp') or 0)); market=max(0.0,float(x.get('mkt') or 0)); avg=max(0.0,float(x.get('avg_sale') or 0)); sold=max(0.0,float(x.get('sold_per_day') or 0))
        hist=self.history_for(x); history=[float(a.get('m') or 0) for a in hist[-168:] if float(a.get('m') or 0)>0]
        history_median=sorted(history)[len(history)//2] if history else 0
        # Use the lowest reliable signal as the expected sale price. This is
        # deliberately conservative when TSM, history and the live market differ.
        references=[v for v in (market,avg,history_median if len(history)>=4 else 0) if v>0]
        expected=min(references) if references else 0
        settings=self.user['settings']; cut=max(0,min(50,float(settings.get('ah_cut_pct',5))))/100; deposit=max(0,float(settings.get('deposit_gold',0)))*10000
        roi=max(0,min(500,float(settings.get('target_roi_pct',20))))/100; min_profit=max(0,float(settings.get('min_profit_gold',0)))*10000
        net_sale=expected*(1-cut)-deposit
        target=max(0,min(net_sale-min_profit,net_sale/(1+roi))) if expected else 0
        profit=net_sale-p; sample_count=len(hist); local_stamp=float(x.get('_profiteer_scan_time') or 0); snap=float(local_stamp or x.get('_snapshot_time') or 0)
        age=max(0,time.time()-snap) if snap else 10**12; fresh=age<=86400 if local_stamp else age<=7200
        if sold>=100:demand='High'
        elif sold>=10:demand='Steady'
        elif sold>=1:demand='Occasional'
        elif sold>0:demand='Slow'
        else:demand='Unknown'
        if not fresh or sample_count<4 or expected<=0: confidence='Low'
        elif sample_count>=24 and sold>=5 and market>0: confidence='High'
        else: confidence='Medium'
        reference=history_median if len(history)>=4 and history_median else market
        discount=p/reference if p and reference else 1
        held=self.inventory_for(x) or {}; cost=float(held.get('cost_each',held.get('price',0)) or 0)
        if p and target and p<=target:
            signal='BUY · at target' if confidence!='Low' and demand not in ('Slow','Unknown') else 'BUY · test small'
        elif held.get('qty',0)>0 and cost>0 and net_sale>cost:
            signal='SELL · stock profitable'
        elif market and p>market*1.15:
            signal='SELL · elevated'
        else: signal='WATCH'
        if confidence=='Low': timing='Wait for more data' if sample_count<4 or not fresh else 'Check comparable prices'
        elif p and target and p<=target: timing='At / below target'
        elif discount<=0.9: timing='Near target · watch'
        elif demand in ('Slow','Unknown'): timing='Slow demand · limit stock'
        elif signal.startswith('SELL'): timing='Review your stock'
        else: timing='Wait for target price'
        supply_days=(float(x.get('qty') or 0)/sold) if sold>0 else None
        return {'buy':p,'market':market,'expected':expected,'target':target,'net_sale':net_sale,'profit':profit,'history':hist,'history_count':sample_count,'history_median':history_median,'sold':sold,'demand':demand,'confidence':confidence,'signal':signal,'timing':timing,'age':age,'fresh':fresh,'supply_days':supply_days,'discount':discount}
    def budget_capacity(self,x):
        settings=self.user['settings']; budget=max(0,float(settings.get('budget_gold',0)))*10000; cap=max(0,float(settings.get('item_cap_gold',0)))*10000
        invested=0.0; item_invested=0.0
        for key,v in self.user['inventory'].items():
            try:value=max(0,float(v.get('cost_each',v.get('price',0))))*max(0,int(v.get('qty',0)))
            except (TypeError,ValueError):continue
            invested+=value
            if key in (self.item_key(x),str(x.get('id'))):item_invested+=value
        global_left=max(0,budget-invested) if budget else float('inf'); item_left=max(0,cap-item_invested) if cap else float('inf'); available=min(global_left,item_left)
        price=max(1,float(x.get('minp') or 0)); quantity=int(available//price) if available!=float('inf') else 0
        return {'gold_left':global_left/10000 if global_left!=float('inf') else None,'item_gold_left':item_left/10000 if item_left!=float('inf') else None,'max_quantity':quantity if available!=float('inf') else None}
    def realized_profit(self):
        lots={}; profit=0.0; matched=0
        for trade in sorted(self.user.get('ledger',[]),key=lambda a:int(a.get('t',0))):
            key=str(trade.get('name','')).casefold().strip(); qty=max(0,int(trade.get('qty',0))); unit=max(0,float(trade.get('unit',0)))
            if not key or qty<=0:continue
            if trade.get('side')=='Buy':lots.setdefault(key,[]).append([qty,unit]);continue
            if trade.get('side')!='Sell':continue
            remaining=qty; sale_net=unit if trade.get('source')=='WoW receipt' else unit*(1-float(self.user['settings'].get('ah_cut_pct',5))/100)
            queue=lots.setdefault(key,[])
            while remaining and queue:
                take=min(remaining,queue[0][0]); profit+=(sale_net-queue[0][1])*take; matched+=take; remaining-=take; queue[0][0]-=take
                if queue[0][0]<=0:queue.pop(0)
        return profit,matched
    def save_user(self):
        os.makedirs(APPDIR,exist_ok=True); tmp=USERSTORE+'.tmp'
        with open(tmp,'w',encoding='utf8') as f: json.dump(self.user,f,indent=2)
        os.replace(tmp,USERSTORE)
    def settings_dialog(self):
        d=tk.Toplevel(self); d.title('Portfolio, gold budget & targets'); d.configure(bg='#0b1220'); d.resizable(False,False)
        ttk.Label(d,text='Set your trading limits',style='Title.TLabel').pack(anchor='w',padx=20,pady=(18,4))
        ttk.Label(d,text='Zero disables a budget cap. These settings guide estimates only; the app never places auctions.',style='Muted.TLabel',wraplength=560).pack(anchor='w',padx=20,pady=(0,12))
        form=ttk.Frame(d,padding=(20,0,20,12)); form.pack(fill='x'); settings=self.user['settings']
        fields=[('Gold available for AH trading', 'budget_gold'),('Maximum gold per item', 'item_cap_gold'),('Auction house cut (%)','ah_cut_pct'),('Typical deposit per item (gold)','deposit_gold'),('Target return on cost (%)','target_roi_pct'),('Minimum profit per item (gold)','min_profit_gold')]
        vars={key:tk.StringVar(value=str(settings.get(key,0))) for _,key in fields}
        for row,(label,key) in enumerate(fields):
            ttk.Label(form,text=label).grid(row=row,column=0,sticky='w',pady=5); ttk.Entry(form,textvariable=vars[key],width=18).grid(row=row,column=1,padx=12,sticky='e')
        def save():
            try: values={key:float(value.get()) for key,value in vars.items()}
            except ValueError:return messagebox.showerror('Check the values','Enter numbers only, using gold for gold values.',parent=d)
            if any(not math.isfinite(value) or value<0 for value in values.values()) or values['ah_cut_pct']>50 or values['target_roi_pct']>500:
                return messagebox.showerror('Check the limits','Values must be zero or higher. Keep the auction cut at 50% or less and target return at 500% or less.',parent=d)
            self.user['settings'].update(values); self.save_user(); d.destroy(); self.render(); self.set_status('Budget and buy-target settings saved','ok'); self.show_toast('Portfolio targets saved')
        buttons=ttk.Frame(d,padding=(20,0,20,18)); buttons.pack(fill='x'); ttk.Button(buttons,text='Save settings',style='Accent.TButton',command=save).pack(side='right'); ttk.Button(buttons,text='Cancel',command=d.destroy).pack(side='right',padx=(0,8))
        d.transient(self); d.grab_set()
    def connect_bridge(self):
        path=filedialog.askopenfilename(title='Select ForeverHordeTradeBridge.lua in your WoW SavedVariables folder',filetypes=[('WoW SavedVariables','*.lua'),('All files','*.*')])
        if not path:return
        self.user['bridge_path']=path; self.save_user(); self.import_bridge(); self.set_status('WoW trade bridge connected · automatic imports are checked every 15 seconds','ok'); self.show_toast('WoW trade bridge connected')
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
                self.user['bridge_seen']=list(self.imported_bridge)[-10000:]; self.save_user(); self.set_status(f'Imported {found} confirmed auction receipt(s) from WoW','ok'); self.show_toast(f'Imported {found} auction receipt(s)'); self.render()
        except Exception as e:self.set_status('WoW trade import issue · '+str(e),'error')
    def watch_for(self,x):
        return self.user['watch'].get(self.item_key(x)) or self.user['watch'].get(str(x.get('id')))
    def inventory_for(self,x):
        return self.user['inventory'].get(self.item_key(x)) or self.user['inventory'].get(str(x.get('id')))
    def watch_dialog(self):
        x=self.selected_item()
        if not x:return
        key=self.item_key(x); pricing=self.pricing(x); d=tk.Toplevel(self); d.title('Watch item · price alerts'); d.configure(bg='#0b1220'); d.resizable(False,False)
        ttk.Label(d,text=self.item_name(x),style='Title.TLabel').pack(anchor='w',padx=20,pady=(18,4)); ttk.Label(d,text='Use the suggested buy target or set your own alert price.',style='Muted.TLabel').pack(anchor='w',padx=20,pady=(0,12))
        old=self.watch_for(x) or {}; auto_buy=tk.BooleanVar(value=bool(old.get('auto_buy',not old))); buy=tk.StringVar(value=str(old.get('buy',pricing['target'])/10000)); sell=tk.StringVar(value=str(old.get('sell',pricing['expected']*1.1)/10000))
        form=ttk.Frame(d,padding=(20,0,20,12)); form.pack(fill='x')
        ttk.Label(form,text=f"Recommended buy target · {money(pricing['target'])}",style='Muted.TLabel').grid(row=0,column=0,columnspan=2,sticky='w',pady=(0,7))
        buy_entry=ttk.Entry(form,textvariable=buy,width=16)
        def toggle_buy():
            buy_entry.configure(state='disabled' if auto_buy.get() else 'normal')
            if auto_buy.get():buy.set(str(self.pricing(x)['target']/10000))
        ttk.Checkbutton(form,text='Follow the live suggested buy target',variable=auto_buy,command=toggle_buy).grid(row=1,column=0,columnspan=2,sticky='w',pady=3)
        ttk.Label(form,text='Custom buy alert at or below (gold)').grid(row=2,column=0,sticky='w',pady=5); buy_entry.grid(row=2,column=1,padx=10); toggle_buy()
        ttk.Label(form,text='Sell alert at or above (gold)').grid(row=3,column=0,sticky='w',pady=5); ttk.Entry(form,textvariable=sell,width=16).grid(row=3,column=1,padx=10)
        def save():
            try: buy_value=float(buy.get())*10000; sell_value=float(sell.get())*10000
            except ValueError: return messagebox.showerror('Invalid price','Enter prices as numbers in gold.')
            if not math.isfinite(buy_value) or not math.isfinite(sell_value) or buy_value<0 or sell_value<0:return messagebox.showerror('Invalid price','Alert prices must be valid numbers at zero or higher.')
            self.user['watch'][key]={'id':str(x.get('id')),'name':self.item_name(x),'buy':buy_value,'sell':sell_value,'auto_buy':auto_buy.get()}; self.save_user(); d.destroy(); self.render(); self.set_status('Watch alert saved for '+self.item_name(x),'ok'); self.show_toast('Watch alert saved')
        def remove():
            self.user['watch'].pop(key,None); self.user['watch'].pop(str(x.get('id')),None); self.save_user(); d.destroy(); self.render(); self.show_toast('Watch alert removed')
        buttons=ttk.Frame(form); buttons.grid(row=4,column=0,columnspan=2,sticky='ew',pady=10); ttk.Button(buttons,text='Save alert',style='Accent.TButton',command=save).pack(side='left'); ttk.Button(buttons,text='Remove',command=remove).pack(side='right')
        d.transient(self); d.grab_set()
    def check_alerts(self):
        fired=[]; now=int(time.time())
        for x in self.rows:
            k=self.item_key(x); w=self.watch_for(x); p=float(x.get('minp') or 0)
            if not w:continue
            buy_limit=self.pricing(x)['target'] if w.get('auto_buy') else float(w.get('buy') or 0)
            side='buy' if buy_limit and p<=buy_limit else ('sell' if w.get('sell') and p>=w['sell'] else None)
            if side and now-float(self.user['alerted'].get(k+side,0))>3600:
                fired.append(f"{w.get('name',self.item_name(x))}: {side.upper()} threshold reached at {money(p)}"); self.user['alerted'][k+side]=now
        if fired:
            self.save_user(); self.bell(); messagebox.showinfo('Horde Market price alert','\n'.join(fired[:12]))
    def sell_dialog(self):
        x=self.selected_item()
        if not x:return
        old=self.inventory_for(x) or {}; self.stock_dialog(x,old)
    def stock_dialog(self,x,old=None):
        old=old or {}; d=tk.Toplevel(self); d.title('Track item stock'); d.configure(bg='#0b1220'); d.resizable(False,False)
        ttk.Label(d,text=self.item_name(x),style='Title.TLabel').pack(anchor='w',padx=20,pady=(18,4)); ttk.Label(d,text='Track stock and average buy cost for your sell planner.',style='Muted.TLabel').pack(anchor='w',padx=20,pady=(0,12))
        f=ttk.Frame(d,padding=(20,0,20,16)); f.pack(fill='x'); qty=tk.StringVar(value=str(old.get('qty',0))); cost=tk.StringVar(value=str(float(old.get('cost_each',old.get('price',0)))/10000))
        ttk.Label(f,text='Quantity owned').grid(row=0,column=0,sticky='w',pady=5); ttk.Entry(f,textvariable=qty,width=18).grid(row=0,column=1,padx=12)
        ttk.Label(f,text='Average cost each (gold)').grid(row=1,column=0,sticky='w',pady=5); ttk.Entry(f,textvariable=cost,width=18).grid(row=1,column=1,padx=12)
        def save():
            try:q=int(qty.get()); c=float(cost.get())*10000
            except ValueError:return messagebox.showerror('Check the values','Enter a whole quantity and a numeric cost.',parent=d)
            if q<0 or not math.isfinite(c) or c<0:return messagebox.showerror('Check the values','Quantity and cost must be valid numbers at zero or higher.',parent=d)
            key=self.item_key(x)
            if q:self.user['inventory'][key]={'id':str(x.get('id')),'name':self.item_name(x),'qty':q,'cost_each':c}
            else:self.user['inventory'].pop(key,None); self.user['inventory'].pop(str(x.get('id')),None)
            self.save_user(); d.destroy(); self.render(); self.show_inventory(); self.show_toast('Stock position saved')
        ttk.Button(f,text='Save stock',style='Accent.TButton',command=save).grid(row=2,column=0,columnspan=2,sticky='ew',pady=(12,0)); d.transient(self); d.grab_set()
    def show_inventory(self):
        d=tk.Toplevel(self);d.title('Portfolio · stock & sell planner');d.geometry('1040x550');d.configure(bg='#0b1220')
        settings=self.user['settings']; budget=float(settings.get('budget_gold',0)); cap=float(settings.get('item_cap_gold',0))
        ttk.Label(d,text='My stock & sell planner',style='Title.TLabel').pack(anchor='w',padx=18,pady=(16,4)); ttk.Label(d,text=f"Budget {budget:g}g · per-item cap {cap:g}g · net values include {float(settings.get('ah_cut_pct',5)):g}% AH cut and {float(settings.get('deposit_gold',0)):g}g deposit each",style='Muted.TLabel').pack(anchor='w',padx=18,pady=(0,12))
        cols=('item','category','qty','cost','sell','net','profit'); t=ttk.Treeview(d,columns=cols,show='headings')
        for c,l,w in [('item','Item',250),('category','Category',130),('qty','Owned',75),('cost','Cost each',120),('sell','Expected sale',125),('net','Net total',125),('profit','Est. P/L',125)]:t.heading(c,text=l);t.column(c,width=w,anchor='w' if c in ('item','category') else 'center')
        t.pack(fill='both',expand=True,padx=18,pady=(0,8)); self.stock_tree=t
        for k,v in self.user['inventory'].items():
            x=next((i for i in self.rows if self.item_key(i)==k or str(i.get('id'))==k),None); p=self.pricing(x) if x else {'expected':float(v.get('price',0)),'net_sale':float(v.get('price',0))*.95-float(settings.get('deposit_gold',0))*10000}; qty=max(0,int(v.get('qty',0))); cost=float(v.get('cost_each',v.get('price',0))); net=p['net_sale']*qty; pl=net-cost*qty
            t.insert('','end',iid=k,values=(self.item_name(x) if x else v.get('name','Unknown item'),self.category_name(x) if x else 'Unknown',qty,money(cost),money(p['expected']),money(round(net)),money(round(pl))))
        buttons=ttk.Frame(d,padding=(18,0,18,16)); buttons.pack(fill='x'); ttk.Button(buttons,text='Edit selected stock',command=lambda:self.edit_selected_stock(d)).pack(side='left'); ttk.Button(buttons,text='Set budget & targets',command=self.settings_dialog).pack(side='left',padx=8); ttk.Button(buttons,text='Close',command=d.destroy).pack(side='right')
        t.bind('<Double-1>',lambda _e:self.edit_selected_stock(d))
    def edit_selected_stock(self,parent=None):
        if not hasattr(self,'stock_tree'):return
        sel=self.stock_tree.selection()
        if not sel:return
        key=sel[0]; entry=self.user['inventory'].get(key,{})
        x=next((i for i in self.rows if self.item_key(i)==key or str(i.get('id'))==key),None)
        if not x:
            x={'id':entry.get('id',''),'name':entry.get('name','Unknown'),'bkey':'','sfx':''}
        self.stock_dialog(x,entry)
    def trade_dialog(self):
        x=self.selected_item()
        if not x:return
        d=tk.Toplevel(self);d.title('Record a trade');d.configure(bg='#0b1220');d.resizable(False,False)
        ttk.Label(d,text='Record a trade',style='Title.TLabel').pack(anchor='w',padx=18,pady=(16,4));ttk.Label(d,text=self.item_name(x),style='Muted.TLabel').pack(anchor='w',padx=18)
        f=ttk.Frame(d,padding=18);f.pack(); side=tk.StringVar(value='Buy'); qty=tk.StringVar(value='1')
        initial_price=max(0,int(round(float(x.get('minp') or 0)))); gold=tk.StringVar(value=str(initial_price//10000)); silver=tk.StringVar(value=str(initial_price//100%100)); copper=tk.StringVar(value=str(initial_price%100))
        ttk.Label(f,text='Action').grid(row=0,column=0,sticky='w',pady=5);ttk.Combobox(f,textvariable=side,values=['Buy','Sell'],state='readonly',width=15).grid(row=0,column=1,padx=10)
        ttk.Label(f,text='Quantity').grid(row=1,column=0,sticky='w',pady=5);ttk.Entry(f,textvariable=qty).grid(row=1,column=1,padx=10)
        ttk.Label(f,text='Price per item').grid(row=2,column=0,sticky='w',pady=5)
        ttk.Entry(f,textvariable=gold,width=8).grid(row=2,column=1,padx=(10,2));ttk.Label(f,text='g').grid(row=2,column=2,sticky='w')
        ttk.Entry(f,textvariable=silver,width=4).grid(row=2,column=3,padx=(5,2));ttk.Label(f,text='s').grid(row=2,column=4,sticky='w')
        ttk.Entry(f,textvariable=copper,width=4).grid(row=2,column=5,padx=(5,2));ttk.Label(f,text='c').grid(row=2,column=6,sticky='w')
        def add():
            try:q=int(qty.get());g=int(gold.get());s=int(silver.get());c=int(copper.get())
            except ValueError:return messagebox.showerror('Check values','Enter whole numbers for quantity, gold, silver, and copper.',parent=d)
            if q<=0 or g<0 or not 0<=s<100 or not 0<=c<100:return messagebox.showerror('Check values','Quantity must be positive, gold cannot be negative, and silver/copper must be from 0 to 99.',parent=d)
            p=g*10000+s*100+c
            self.user['ledger'].append({'t':int(time.time()),'id':str(x['id']),'name':self.item_name(x),'side':side.get(),'qty':q,'unit':p,'source':'Manual'});self.save_user();d.destroy();self.render();self.show_toast('Trade saved');self.show_trades()
        ttk.Button(f,text='Save trade',style='Accent.TButton',command=add).grid(row=3,column=0,columnspan=7,pady=10,sticky='ew')
    def show_trades(self):
        d=tk.Toplevel(self);d.title('Trade history & results');d.geometry('920x520');d.configure(bg='#0b1220');profit,matched=self.realized_profit()
        ttk.Label(d,text='Trade history & results',style='Title.TLabel').pack(anchor='w',padx=18,pady=(16,4));ttk.Label(d,text=f"Realized P/L on matched buy/sell quantities: {money(round(profit))} · {matched:,} units matched · receipt imports are marked WoW receipt",style='Muted.TLabel').pack(anchor='w',padx=18,pady=(0,12))
        t=ttk.Treeview(d,columns=('date','side','item','qty','unit','total','source'),show='headings')
        for c,l,w in [('date','Date',145),('side','Action',75),('item','Item',255),('qty','Qty',70),('unit','Unit price',120),('total','Net total',125),('source','Source',105)]:t.heading(c,text=l);t.column(c,width=w,anchor='w' if c in ('item','date','source') else 'center')
        t.pack(fill='both',expand=True,padx=18,pady=(0,9));cash=0
        for a in reversed(self.user['ledger'][-1000:]):
            gross=a['qty']*a['unit'];net=(gross if a.get('source')=='WoW receipt' else gross*(1-float(self.user['settings'].get('ah_cut_pct',5))/100)) if a['side']=='Sell' else gross;cash+=net if a['side']=='Sell' else -net
            t.insert('','end',values=(datetime.fromtimestamp(a['t']).strftime('%d %b %H:%M'),a['side'],a['name'],a['qty'],money(a['unit']),money(round(net)),a.get('source','Manual')))
        ttk.Label(d,text='Net cash flow: '+money(round(cash))+' · P/L excludes unmatched sales and unsold stock.',style='Muted.TLabel').pack(anchor='w',padx=18,pady=(0,12))
    def flip_dialog(self):
        x=self.selected_item()
        if not x:return
        p=self.pricing(x); settings=self.user['settings']; d=tk.Toplevel(self);d.title('Flip calculator');d.configure(bg='#0b1220');d.resizable(False,False);ttk.Label(d,text='Flip calculator',style='Title.TLabel').pack(anchor='w',padx=18,pady=(16,4));ttk.Label(d,text=self.item_name(x),style='Muted.TLabel').pack(anchor='w',padx=18)
        f=ttk.Frame(d,padding=18);f.pack(); qty=tk.StringVar(value='1');buy=tk.StringVar(value=f"{float(x.get('minp') or 0)/10000:.4f}");sell=tk.StringVar(value=f"{p['expected']/10000:.4f}");dep=tk.StringVar(value=str(float(settings.get('deposit_gold',0))))
        for n,(lab,var) in enumerate([('Quantity',qty),('Buy price each (gold)',buy),('Sell price each (gold)',sell),('Deposit per item (gold)',dep)]):ttk.Label(f,text=lab).grid(row=n,column=0,sticky='w',pady=5);ttk.Entry(f,textvariable=var,width=18).grid(row=n,column=1,padx=10)
        out=ttk.Label(f,text='',style='CardValue.TLabel');out.grid(row=5,column=0,columnspan=2,pady=12)
        def calc():
            try:q=int(qty.get());b=float(buy.get())*10000;s=float(sell.get())*10000;deposit=float(dep.get())*10000
            except ValueError:return out.config(text='Enter valid numbers')
            cut=float(settings.get('ah_cut_pct',5))/100;profit=s*q*(1-cut)-b*q-deposit*q;out.config(text=f"Net {money(round(profit))}  ·  ROI {profit/(b*q)*100:.1f}%" if b*q else f'Net {money(round(profit))}')
            target=self.pricing(x)['target']/10000; ttk_target.config(text=f"Suggested buy target: {target:.2f}g each · fee: {float(settings.get('ah_cut_pct',5)):g}%")
        ttk_target=ttk.Label(f,text='',style='Muted.TLabel');ttk_target.grid(row=6,column=0,columnspan=2,pady=(0,8))
        ttk.Button(f,text='Calculate net profit',style='Accent.TButton',command=calc).grid(row=4,column=0,columnspan=2,sticky='ew');calc()
    def item_dialog(self):
        x=self.selected_item()
        if not x:return
        p=self.pricing(x); cap=self.budget_capacity(x); d=tk.Toplevel(self); d.title('Item opportunity · '+self.item_name(x)); d.geometry('620x620'); d.configure(bg='#0b1220')
        ttk.Label(d,text=self.item_name(x),style='Title.TLabel',wraplength=570).pack(anchor='w',padx=20,pady=(18,3)); ttk.Label(d,text=self.category_name(x)+((' · '+self.type_name(x)) if self.type_name(x) else '')+' · item '+str(x.get('id')),style='Muted.TLabel').pack(anchor='w',padx=20,pady=(0,12))
        panel=ttk.Frame(d,style='Card.TFrame',padding=16); panel.pack(fill='x',padx=20,pady=(0,12))
        supply=(f"~{p['supply_days']:.1f} days of TSM average demand" if p['supply_days'] is not None else 'Not enough sales data')
        details=[('Buy at or below',money(p['target'])),('Current lowest buyout',money(p['buy'])),('Conservative expected sale',money(p['expected'])),('Estimated net per unit now',money(round(p['profit']))),('Current listings',f"{int(x.get('qty') or 0):,}"),('Demand estimate',f"{p['demand']} · {p['sold']:,.2f} items/day" if p['sold'] else 'Unknown'),('Listed supply estimate',supply),('Confidence',p['confidence']),('Suggested stock by budget',f"Up to {cap['max_quantity']} at current buyout" if cap['max_quantity'] is not None else 'Set a budget in Tools & settings')]
        for i,(label,value) in enumerate(details):
            ttk.Label(panel,text=label,style='CardLabel.TLabel').grid(row=i,column=0,sticky='w',pady=5); ttk.Label(panel,text=value,style='TLabel').grid(row=i,column=1,sticky='e',padx=(20,0),pady=5)
        source='Forever Profiteer local scan' if x.get('_profiteer_scan_time') else 'Umbral Market online snapshot'; age=p['age']
        age_text='unknown age' if age>10**11 else ('under a minute' if age<60 else (f'{age/3600:.1f} hours' if age<86400 else f'{age/86400:.1f} days'))
        note=(f"Buy target uses the lower available sale reference from current market value, recent median ({p['history_count']} saved snapshots), and TSM average sale; it subtracts the configured AH cut and deposit, then applies your {float(self.user['settings'].get('target_roi_pct',20)):g}% target return.\n\nDemand is TSM's regional estimate, not a guaranteed sale rate for this auction house. {source} · data age: {age_text}. Confidence is {p['confidence'].lower()} because history, freshness and demand can be incomplete.")
        ttk.Label(d,text=note,style='Muted.TLabel',wraplength=570,justify='left').pack(anchor='w',padx=20,pady=(0,12))
        buttons=ttk.Frame(d,padding=(20,0,20,18)); buttons.pack(fill='x'); ttk.Button(buttons,text='Watch at target',command=lambda:(d.destroy(),self.watch_dialog())).pack(side='left'); ttk.Button(buttons,text='Price history',command=lambda:(d.destroy(),self.chart_dialog())).pack(side='left',padx=7); ttk.Button(buttons,text='Close',command=d.destroy).pack(side='right')
    def chart_dialog(self):
        x=self.selected_item()
        if not x:return
        pts=self.history_for(x);d=tk.Toplevel(self);d.title('Price history · '+self.item_name(x));d.geometry('820x470');d.configure(bg='#0b1220');ttk.Label(d,text=self.item_name(x),style='Title.TLabel').pack(anchor='w',padx=18,pady=(16,0));ttk.Label(d,text=f'{len(pts)} saved snapshots · market value and lowest buyout',style='Muted.TLabel').pack(anchor='w',padx=18,pady=5)
        c=tk.Canvas(d,bg='#101a2a',highlightthickness=0);c.pack(fill='both',expand=True,padx=18,pady=18)
        def draw(_e=None):
            c.delete('all');w=c.winfo_width();h=c.winfo_height(); market=[float(a.get('m') or 0)/10000 for a in pts if a.get('m')]; buy=[float(a.get('p') or 0)/10000 for a in pts if a.get('p')]
            vals=market+buy
            if len(vals)<2:return c.create_text(w/2,h/2,text='Collect more hourly or local scan snapshots to build a chart.',fill='#b9c8db',font=('Segoe UI',12))
            lo=min(vals);hi=max(vals);span=max(hi-lo,0.01)
            def line(series,color):
                if len(series)<2:return
                coords=[]
                for i,v in enumerate(series):coords.extend([30+i*(w-60)/(len(series)-1),h-30-(v-lo)*(h-60)/span])
                c.create_line(*coords,fill=color,width=3,smooth=True)
            line(market,'#32d0ad');line(buy,'#5aa8ff');c.create_text(40,18,anchor='w',text=f'Low {lo:.2f}g',fill='#91a2b9');c.create_text(w-40,18,anchor='e',text=f'High {hi:.2f}g',fill='#91a2b9');c.create_text(w/2,18,text='Market value · teal     Lowest buyout · blue',fill='#b9c8db')
        c.bind('<Configure>',draw);d.after(100,draw)
    def render(self):
        if not hasattr(self,'table'):return
        buy_count=sum(self.pricing(x)['signal'].startswith('BUY') for x in self.rows); watched=sum(bool(self.watch_for(x)) for x in self.rows); profit,_=self.realized_profit()
        self.cards['items'].config(text=f'{len(self.rows):,}'); self.cards['buys'].config(text=f'{buy_count:,}'); self.cards['watch'].config(text=f'{watched:,}'); self.cards['profit'].config(text=money(round(profit)))
        mode=self.mode.get(); q=self.query.get().strip().casefold(); chosen=[]
        for x in self.rows:
            p=self.pricing(x); category=self.category_name(x); item_type=self.type_name(x); class_id=self.class_id(x); sub_id=self.subclass_id(x)
            if q and q not in ' '.join((self.item_name(x),category,item_type,str(x.get('id','')))).casefold():continue
            selected_category=self.category.get()
            if selected_category=='Materials' and class_id not in MATERIAL_CLASS_IDS:continue
            if selected_category not in ('All categories','Materials') and category!=selected_category:continue
            selected_type=self.subcategory.get()
            if selected_type!='All types':
                if selected_category=='Materials':
                    if selected_type=='Reagents' and class_id!=5:continue
                    if selected_type!='Reagents' and not (class_id==7 and item_type==selected_type):continue
                elif item_type!=selected_type:continue
            if mode=='Buy' and not p['signal'].startswith('BUY'):continue
            if mode=='Sell' and not p['signal'].startswith('SELL'):continue
            if mode=='Watchlist' and not self.watch_for(x):continue
            if mode=='Trades':continue
            demand_choice=self.demand_filter.get()
            if demand_choice!='Any demand' and p['demand']!=demand_choice:continue
            chosen.append((x,p))
        chosen.sort(key=lambda a:(a[1]['signal'].startswith('BUY'),a[1]['profit'],a[1]['sold']),reverse=True); self.table.delete(*self.table.get_children())
        for x,p in chosen[:2500]:
            ch=x.get('chg24'); tag='buy' if p['signal'].startswith('BUY') else ('sell' if p['signal'].startswith('SELL') else ('loss' if p['profit']<0 else 'watch')); iid=self.row_iid(x)
            demand=f"{p['demand']} · {p['sold']:,.1f}/d" if p['sold'] else p['demand']
            self.table.insert('','end',iid=iid,tags=(tag,),values=(self.item_name(x),self.category_name(x),self.type_name(x) or '—',money(p['buy']),money(round(p['target'])),money(round(p['expected'])),money(round(p['profit'])),f"{int(x.get('qty') or 0):,}",demand,p['confidence'],'—' if ch is None else f'{float(ch):+.1f}%',p['signal']))
        if not chosen:
            if mode=='Trades':
                title='Trade history is open separately'; note='Close the trade history window, then choose another workspace section to return to market items.'
            elif not self.rows and self.busy:
                title='Loading the latest market data…'; note='Your item list will appear here as soon as the snapshot is ready.'
            elif not self.rows:
                title='No market data available'; note='Check your connection, then use Refresh to try again.'
            else:
                title='No items match these filters'; note='Try another category or demand level, or clear filters to see the full market list.'
            self.set_empty_state(title,note)
            self.result_label.config(text='0 items shown')
        else:
            self.empty_state.place_forget()
            self.result_label.config(text=f'{len(chosen):,} items · {mode} view')
        self.update_selection()
    def sort(self,col):
        items=[(self.table.set(i,col),i) for i in self.table.get_children('')]; reverse=getattr(self,'rev',{}).get(col,False)
        def key(a):
            v=a[0]
            if col in ('qty','trend'):
                try:return float(v.replace(',','').replace('%',''))
                except:return 0
            if col in ('buy','target','expected','margin'):
                try:g,s,c=v.replace('g',' ').replace('s',' ').replace('c',' ').split();return int(g)*10000+int(s)*100+int(c)
                except:return 0
            if col=='demand':return {'High':5,'Steady':4,'Occasional':3,'Slow':2,'Unknown':1}.get(v.split(' · ')[0],0)
            if col=='confidence':return {'High':3,'Medium':2,'Low':1}.get(v,0)
            return v.casefold()
        items.sort(key=key,reverse=reverse); self.rev=getattr(self,'rev',{});self.rev[col]=not reverse
        for i,(_,iid) in enumerate(items):self.table.move(iid,'',i)
    def open_item(self,e=None):
        sel=self.table.selection()
        if sel and sel[0]!='empty':self.item_dialog()
    def auto(self):self.refresh();self.after(3600000,self.auto)

if __name__=='__main__':Market().mainloop()
