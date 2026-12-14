"""ScanRuler AI Studio: optional images, text-first Codex CLI frontend."""
import json, os, queue, shutil, subprocess, threading, time, webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageGrab, ImageDraw

HOME = Path.home() / 'Documents' / 'ScanRuler_AI_Studio'
HOME.mkdir(parents=True, exist_ok=True)
SETTINGS = HOME / 'settings.json'

def load_settings():
    try: return json.loads(SETTINGS.read_text(encoding='utf-8'))
    except (OSError, ValueError): return {}

class Studio:
    def __init__(self, root):
        self.root=root; root.title('ScanRuler AI Studio — Codex + MCP'); root.geometry('1160x820')
        self.q=queue.Queue(); self.proc=None; self.busy=False; self.image=None; self.preview=None
        self.annotations=[]; self.anchor=None; self.temp=None; self.image_path=None
        self.images=[]; self.runs=0; self.settings=load_settings()
        self.url=tk.StringVar(value=self.settings.get('scanruler_url','https://scanruler.com/'))
        self.session_id=self.settings.get('session_id')
        self.use_resume=tk.BooleanVar(value=True)
        self.sandbox=tk.StringVar(value=self.settings.get('sandbox','workspace-write'))
        self.allow_unattended=tk.BooleanVar(value=False)
        self.confirmed_unattended=False
        self.iterations=tk.IntVar(value=self.settings.get('iterations',2))
        self.budget=tk.IntVar(value=self.settings.get('budget',30))
        self.rms=tk.StringVar(value=self.settings.get('rms','0.05'))
        self.mode=tk.StringVar(value='rectangle')
        self.status=tk.StringVar(value='Codex: nie sprawdzono | MCP: nie sprawdzono')
        self.build_ui()
        root.bind('<Control-v>', self.paste_event)
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(120,self.poll)

    def build_ui(self):
        head=ttk.Frame(self.root,padding=9); head.pack(fill='x')
        ttk.Label(head,text='1. ScanRuler',font=('Segoe UI',11,'bold')).pack(side='left')
        ttk.Entry(head,textvariable=self.url,width=30).pack(side='left',padx=7)
        ttk.Button(head,text='Otwórz ScanRuler',command=self.open_scanruler).pack(side='left',padx=3)
        ttk.Button(head,text='Otwórz STL / projekt w ScanRuler',command=self.open_model_help).pack(side='left',padx=3)
        row=ttk.Frame(self.root,padding=(9,0,9,8));row.pack(fill='x')
        ttk.Label(row,text='2. Codex + MCP',font=('Segoe UI',11,'bold')).pack(side='left')
        ttk.Button(row,text='Sprawdź konfigurację',command=self.check).pack(side='left',padx=8)
        ttk.Button(row,text='Test MCP na żywo (Codex)',command=self.live_check).pack(side='left',padx=5)
        ttk.Label(row,textvariable=self.status).pack(side='left')
        pan=ttk.Panedwindow(self.root,orient='horizontal');pan.pack(fill='both',expand=True,padx=9,pady=4)
        left=ttk.Frame(pan,padding=5); right=ttk.Frame(pan,padding=5)
        pan.add(left,weight=3);pan.add(right,weight=2)
        ttk.Label(left,text='3. Instrukcja tekstowa (obraz nie jest wymagany)',font=('Segoe UI',11,'bold')).pack(anchor='w')
        self.prompt=tk.Text(left,height=9,wrap='word',undo=True,font=('Segoe UI',10));self.prompt.pack(fill='x',pady=(7,4))
        self.prompt.insert('1.0','Przeanalizuj aktualnie otwarty model w ScanRuler przez MCP. Zrekonstruuj lub popraw bryłę CAD zgodnie z geometrią STL. Zachowaj poprzedni najlepszy model, sprawdzaj poprawność SOLID i raportuj rzeczywiste wyniki pomiarów.')
        prompt_actions=ttk.Frame(left);prompt_actions.pack(fill='x',pady=(0,7))
        ttk.Button(prompt_actions,text='Wyczyść prompt',command=self.clear_prompt).pack(side='left')
        ttk.Button(prompt_actions,text='Wstaw przykładową instrukcję',command=self.restore_prompt).pack(side='left',padx=6)
        ttk.Label(left,text='4. Opcjonalne obrazy: Ctrl+V, PrtSc → Ctrl+V, Win+Shift+S → Ctrl+V',font=('Segoe UI',10,'bold')).pack(anchor='w',pady=(6,4))
        tools=ttk.Frame(left);tools.pack(fill='x')
        for label,cmd in [('Wklej schowek',self.paste),('Dodaj zdjęcia',self.add_images),('Usuń obraz',self.remove_image),('Wyczyść oznaczenia',self.clear_annotations)]:
            ttk.Button(tools,text=label,command=cmd).pack(side='left',padx=(0,5))
        self.image_list=tk.Listbox(left,height=3,exportselection=False);self.image_list.pack(fill='x',pady=5)
        self.image_list.bind('<<ListboxSelect>>',self.select_image)
        mark=ttk.Frame(left);mark.pack(fill='x')
        ttk.Radiobutton(mark,text='Prostokąt',variable=self.mode,value='rectangle').pack(side='left')
        ttk.Radiobutton(mark,text='Strzałka',variable=self.mode,value='arrow').pack(side='left',padx=8)
        self.canvas=tk.Canvas(left,bg='#25292f',height=290,highlightthickness=0);self.canvas.pack(fill='both',expand=True,pady=5)
        self.canvas.bind('<ButtonPress-1>',self.start);self.canvas.bind('<B1-Motion>',self.drag);self.canvas.bind('<ButtonRelease-1>',self.end)
        self.canvas.bind('<Configure>',lambda _:self.draw())
        ttk.Label(right,text='5. Uruchomienie i kontrola',font=('Segoe UI',11,'bold')).pack(anchor='w')
        for label,var in [('Maks. iteracji w instrukcji',self.iterations),('Budżet uruchomień Codex',self.budget)]:
            r=ttk.Frame(right);r.pack(fill='x',pady=5);ttk.Label(r,text=label).pack(side='left');ttk.Spinbox(r,from_=1,to=100,textvariable=var,width=7).pack(side='right')
        r=ttk.Frame(right);r.pack(fill='x',pady=5);ttk.Label(r,text='Docelowy RMS [mm]').pack(side='left');ttk.Entry(r,textvariable=self.rms,width=9).pack(side='right')
        ttk.Checkbutton(right,text='Kontynuuj poprzednią sesję Codex (resume)',variable=self.use_resume).pack(anchor='w',pady=(9,2))
        r=ttk.Frame(right);r.pack(fill='x',pady=3)
        ttk.Label(r,text='Tryb sandbox Codex').pack(side='left')
        ttk.Combobox(r,textvariable=self.sandbox,values=('workspace-write','read-only'),state='readonly',width=18).pack(side='right')
        ttk.Checkbutton(right,text='Zezwól na automatyczne zapisy MCP (tryb bez zatwierdzeń)',variable=self.allow_unattended,command=self.permission_toggle).pack(anchor='w',pady=(7,2))
        ttk.Button(right,text='Otwórz interaktywny Codex (ręczne zgody)',command=self.open_interactive_codex).pack(fill='x',pady=3)
        ttk.Button(right,text='Nowa sesja Codex (bez usuwania projektu)',command=self.new_session).pack(fill='x',pady=3)
        ttk.Button(right,text='Uruchom Codex z aktualną instrukcją',command=self.run).pack(fill='x',pady=(13,4))
        ttk.Button(right,text='STOP — przerwij proces Codex',command=self.stop).pack(fill='x',pady=4)
        ttk.Button(right,text='Zapisz instrukcję i obrazy (bez uruchamiania)',command=self.prepare_only).pack(fill='x',pady=4)
        ttk.Button(right,text='Otwórz folder wyników',command=self.open_folder).pack(fill='x',pady=4)
        ttk.Label(right,text='Dziennik działania',font=('Segoe UI',10,'bold')).pack(anchor='w',pady=(15,5))
        self.log=tk.Text(right,height=19,wrap='word',state='disabled',font=('Consolas',10));self.log.pack(fill='both',expand=True)
        self.say('Gotowe. ScanRuler działa w przeglądarce: https://scanruler.com/. Otwórz tam STL lub projekt. Obrazy są opcjonalne.')

    def permission_toggle(self):
        if self.allow_unattended.get():
            approved=messagebox.askyesno(
                'Uprawnienia Codex — ostrzeżenie',
                'Tryb automatyczny wyłącza mechanizmy zatwierdzania i izolacji Codex. '
                'Agent może uruchamiać polecenia i modyfikować pliki na Twoim komputerze '
                'bez kolejnych pytań. Korzystaj wyłącznie z zaufanego modelu i instrukcji.\n\n'
                'Czy świadomie zezwalasz na takie działanie dla tej sesji?')
            if not approved:
                self.allow_unattended.set(False)
                self.confirmed_unattended=False
                return
            self.confirmed_unattended=True
            self.say('UWAGA: aktywowano tryb bez zatwierdzeń i sandbox. Włączony tylko do zamknięcia aplikacji.')
        else:
            self.confirmed_unattended=False
            self.say('Przywrócono tryb z ograniczeniami Codex.')

    def open_interactive_codex(self):
        if os.name!='nt':
            self.say('Otwórz ręcznie terminal i wpisz: codex')
            return
        try:
            # Launch an interactive session in a separate Windows console,
            # where Codex can request approvals from the user.
            subprocess.Popen(['cmd.exe','/c','start','"Codex — ScanRuler"','cmd.exe','/k','codex'],
                             cwd=str(HOME),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.say('Uruchomiono interaktywny Codex w nowym oknie. Zatwierdzaj wymagane operacje w terminalu.')
        except Exception as exc:
            self.say('Nie udało się otworzyć terminala: '+str(exc))

    def new_session(self):
        if self.busy:
            self.say('Nie można zmienić sesji w trakcie pracy Codex.')
            return
        self.session_id=None
        self.save_settings()
        self.say('Rozpoczęto nowy wątek Codex. Model ScanRuler pozostaje bez zmian.')

    def save_settings(self):
        SETTINGS.write_text(json.dumps({
            'scanruler_url':self.url.get(),'iterations':self.iterations.get(),
            'budget':self.budget.get(),'rms':self.rms.get(),
            'session_id':self.session_id,'sandbox':self.sandbox.get()
        },indent=2,ensure_ascii=False),encoding='utf-8')

    def codex_command(self,exe,images=None):
        if self.allow_unattended.get() and not self.confirmed_unattended:
            raise RuntimeError('Brak potwierdzenia uprawnień do trybu automatycznego.')
        unattended=self.allow_unattended.get() and self.confirmed_unattended
        # Resume uses a saved Codex thread id. All new runs are machine-readable JSON.
        cmd=[exe,'exec']
        if self.session_id and self.use_resume.get():
            cmd+=['resume','--json',self.session_id]
            if unattended:
                cmd+=['--dangerously-bypass-approvals-and-sandbox']
        else:
            cmd+=['--json','--skip-git-repo-check']
            if unattended:
                cmd+=['--dangerously-bypass-approvals-and-sandbox']
            else:
                cmd+=['--sandbox',self.sandbox.get()]
        for p in images or []:
            cmd+=['--image',str(p)]
        cmd+=['-']
        return cmd

    def consume_codex(self,raw):
        line=self.decode_output(raw).rstrip()
        if not line:
            return
        try:
            obj=json.loads(line)
        except ValueError:
            self.q.put(('log',line))
            return
        if obj.get('type')=='thread.started':
            sid=obj.get('thread_id')
            if sid:
                self.q.put(('session',sid))
                self.q.put(('log','Sesja Codex: '+sid))
        elif obj.get('type') in ('item.completed','item.updated','item.started'):
            item=obj.get('item') or {}
            kind=item.get('type','')
            if kind in ('agent_message','reasoning','command_execution','mcp_tool_call'):
                detail=item.get('text') or item.get('name') or item.get('command') or ''
                if kind=='mcp_tool_call':
                    detail=f"{item.get('server','scanruler')}/{item.get('tool',detail)} "+detail
                if kind=='mcp_tool_call':
                    detail+=' ('+str(item.get('status',''))+')'
                if detail:self.q.put(('log',f'{kind}: {detail}'))
        elif obj.get('type')=='turn.failed':
            self.q.put(('log','BŁĄD CODEX: '+json.dumps(obj,ensure_ascii=False)))
        elif obj.get('type')=='error':
            self.q.put(('log','BŁĄD: '+str(obj.get('message',obj))))
        elif obj.get('type')=='turn.completed':
            usage=obj.get('usage') or {}
            self.q.put(('log','Zakończono turę Codex. '+str(usage)))

    def clear_prompt(self):
        self.prompt.delete('1.0','end')
        self.prompt.focus_set()
        self.say('Wyczyszczono pole instrukcji. Obrazy i aktualny projekt pozostają bez zmian.')

    def restore_prompt(self):
        self.prompt.delete('1.0','end')
        self.prompt.insert('1.0','Przeanalizuj aktualnie otwarty model w ScanRuler przez MCP. Zrekonstruuj lub popraw bryłę CAD zgodnie z geometrią STL. Zachowaj poprzedni najlepszy model, sprawdzaj poprawność SOLID i raportuj rzeczywiste wyniki pomiarów.')
        self.prompt.focus_set()

    def say(self,text):
        self.log.configure(state='normal');self.log.insert('end',str(text)+'\n');self.log.see('end');self.log.configure(state='disabled')
    def open_scanruler(self):
        url=self.url.get().strip()
        if not url.startswith(('http://','https://')):messagebox.showerror('Adres','Podaj adres http:// lub https://');return
        webbrowser.open(url);self.say('Otwarto adres ScanRuler: '+url+' (jeśli nie działa, wpisz właściwy adres).')
    def open_model_help(self):
        self.open_scanruler()
        messagebox.showinfo('Import modelu','W oknie ScanRuler użyj jego funkcji otwierania/importu, aby wczytać STL/OBJ lub wcześniejszy projekt.\n\nAI Studio nie importuje pliku do ScanRuler bezpośrednio: korzysta z aktualnie otwartego modelu przez MCP.')
    def check(self):
        def worker():
            exe=shutil.which('codex') or shutil.which('codex.cmd')
            if not exe:self.q.put(('status','Codex: NIE ZNALEZIONO | MCP: nie sprawdzono'));return
            try:
                kwargs={'capture_output':True,'text':True,'timeout':25,'errors':'replace'}
                version=subprocess.run([exe,'--version'],**kwargs)
                result=subprocess.run([exe,'mcp','list'],**kwargs)
                found='scanruler' in (result.stdout+' '+result.stderr).lower()
                self.q.put(('status',f'Codex: {version.stdout.strip() or "dostępny"} | MCP: {"zapisany w konfiguracji (niezweryfikowany)" if found else "NIE ZNALEZIONO"}'))
                self.q.put(('log','Lista MCP:\n'+(result.stdout or result.stderr).strip()))
            except Exception as exc:self.q.put(('status','Błąd sprawdzania: '+str(exc)))
        threading.Thread(target=worker,daemon=True).start()
    @staticmethod
    def codex_env():
        env=os.environ.copy()
        env['PYTHONIOENCODING']='utf-8'
        env['PYTHONUTF8']='1'
        return env

    @staticmethod
    def decode_output(raw):
        # Codex CLI emits UTF-8; Windows legacy code pages can garble Polish text.
        for encoding in ('utf-8','cp1250','cp852'):
            try: return raw.decode(encoding)
            except UnicodeDecodeError: pass
        return raw.decode('utf-8',errors='replace')

    def live_check(self):
        if self.busy:
            self.say('Najpierw zakończ bieżące zadanie.')
            return
        exe=shutil.which('codex') or shutil.which('codex.cmd')
        if not exe:
            messagebox.showerror('Codex','Nie znaleziono Codex CLI.')
            return
        self.busy=True
        self.say('Test na żywo: uruchamiam Codex. Test może zużyć część limitu ChatGPT Plus.')
        prompt=('Sprawdź połączenie z ScanRuler otwartym w przeglądarce na https://scanruler.com/. '
                'WYWOŁAJ narzędzia MCP scanruler.scanruler_status i scanruler.session_state. '
                'Nie używaj list_mcp_resources do ustalenia, czy istnieją narzędzia. '
                'Podaj stan połączenia, nazwę otwartego modelu i kernel.status/ready. '
                'Nie zmieniaj niczego i nie inicjalizuj kernela. '
                'Jeżeli narzędzia są niedostępne, zgłoś to wprost.')
        def worker():
            try:
                flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
                # Test uses a fresh thread, never overwrites the work session.
                cmd=[exe,'exec','--json','--skip-git-repo-check','--sandbox',self.sandbox.get(),'-']
                self.proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                           cwd=str(HOME),creationflags=flags,env=self.codex_env())
                self.proc.stdin.write(prompt.encode('utf-8'))
                self.proc.stdin.close()
                for raw in self.proc.stdout:
                    self.consume_codex_test(raw)
                self.q.put(('log',f'Test zakończony: kod {self.proc.wait()}. Zweryfikuj wynik narzędzi MCP powyżej.'))
            except Exception as exc:
                self.q.put(('log','Błąd testu MCP: '+str(exc)))
            finally:
                self.q.put(('done',None))
        threading.Thread(target=worker,daemon=True).start()

    def consume_codex_test(self,raw):
        line=self.decode_output(raw).rstrip()
        try:
            obj=json.loads(line)
        except ValueError:
            if line:self.q.put(('log',line))
            return
        if obj.get('type')=='item.completed':
            item=obj.get('item') or {}
            if item.get('type')=='mcp_tool_call':
                self.q.put(('log','MCP: '+str(item.get('server',''))+'/'+str(item.get('tool',''))+' '+str(item.get('status',''))))
            elif item.get('type')=='agent_message':
                self.q.put(('log',str(item.get('text',''))))
        elif obj.get('type')=='turn.failed':
            self.q.put(('log','Test MCP nieudany: '+str(obj)))

    def paste_event(self,event):
        if isinstance(event.widget,(tk.Text,tk.Entry,ttk.Entry)):
            try:
                clip=ImageGrab.grabclipboard()
                if not isinstance(clip,Image.Image) and not (isinstance(clip,list) and clip):return
            except Exception:return
        self.paste();return 'break'
    def paste(self):
        try:
            obj=ImageGrab.grabclipboard()
            if isinstance(obj,Image.Image):self.add_image(obj,'Schowek')
            elif isinstance(obj,list):
                n=0
                for path in obj:
                    try:self.add_image(Image.open(path),Path(path).name);n+=1
                    except Exception:pass
                if not n:self.say('Schowek nie zawiera obsługiwanego obrazu.')
            else:self.say('Brak obrazu w schowku. Użyj PrtSc lub Win+Shift+S.')
        except Exception as exc:messagebox.showerror('Schowek',str(exc))
    def add_images(self):
        paths=filedialog.askopenfilenames(filetypes=[('Obrazy','*.png *.jpg *.jpeg *.webp *.bmp')])
        for path in paths:
            try:self.add_image(Image.open(path),Path(path).name)
            except Exception as exc:self.say(f'Nie można otworzyć {path}: {exc}')
    def add_image(self,image,name):
        item={'image':image.convert('RGB').copy(),'name':name,'marks':[]}
        self.images.append(item);self.image_list.insert('end',f'{len(self.images)}. {name}')
        self.image_list.selection_clear(0,'end');self.image_list.selection_set('end');self.image_list.see('end');self.select_image()
        self.say('Dodano opcjonalny obraz: '+name)
    def current(self):
        selection=self.image_list.curselection()
        return self.images[selection[0]] if selection and selection[0]<len(self.images) else None
    def select_image(self,event=None):self.draw()
    def remove_image(self):
        selection=self.image_list.curselection()
        if not selection:return
        idx=selection[0];self.images.pop(idx);self.image_list.delete(idx)
        if self.images:self.image_list.selection_set(min(idx,len(self.images)-1))
        self.draw()
    def clear_annotations(self):
        item=self.current()
        if item:item['marks'].clear();self.draw()
    def transform(self,image):
        w,h=image.size;cw=max(self.canvas.winfo_width(),1);ch=max(self.canvas.winfo_height(),1)
        s=min(cw/w,ch/h);return s,(cw-w*s)/2,(ch-h*s)/2
    def draw(self):
        self.canvas.delete('all');item=self.current()
        if not item:
            self.canvas.create_text(20,25,anchor='nw',fill='#dddddd',text='Brak obrazu — możesz pracować wyłącznie tekstowo.')
            return
        image=item['image'];s,ox,oy=self.transform(image)
        self.preview=ImageTk.PhotoImage(image.resize((max(1,round(image.width*s)),max(1,round(image.height*s)))))
        self.canvas.create_image(ox,oy,anchor='nw',image=self.preview)
        for mode,a,b in item['marks']+([self.temp] if self.temp else []):
            x1,y1=ox+a[0]*s,oy+a[1]*s;x2,y2=ox+b[0]*s,oy+b[1]*s
            if mode=='arrow':self.canvas.create_line(x1,y1,x2,y2,fill='#ff3636',width=3,arrow='last')
            else:self.canvas.create_rectangle(x1,y1,x2,y2,outline='#ff3636',width=3)
    def pos(self,event):
        item=self.current();s,ox,oy=self.transform(item['image']);return ((event.x-ox)/s,(event.y-oy)/s)
    def start(self,event):
        if self.current():self.anchor=self.pos(event)
    def drag(self,event):
        if self.anchor is not None:self.temp=(self.mode.get(),self.anchor,self.pos(event));self.draw()
    def end(self,event):
        if self.anchor is not None:
            self.current()['marks'].append((self.mode.get(),self.anchor,self.pos(event)))
            self.anchor=None;self.temp=None;self.draw()
    def save_images(self):
        paths=[]
        for i,item in enumerate(self.images,1):
            im=item['image'].copy();draw=ImageDraw.Draw(im)
            for mode,a,b in item['marks']:
                a=tuple(map(round,a));b=tuple(map(round,b))
                if mode=='arrow':
                    import math
                    draw.line([a,b],fill='red',width=6)
                    angle=math.atan2(b[1]-a[1],b[0]-a[0]);length=19
                    p=[(b[0]-length*math.cos(angle+0.5),b[1]-length*math.sin(angle+0.5)),(b[0]-length*math.cos(angle-0.5),b[1]-length*math.sin(angle-0.5))]
                    draw.polygon([b,*p],fill='red')
                else:draw.rectangle([a,b],outline='red',width=5)
            path=HOME/f'attachment_{int(time.time()*1000)}_{i}.png';im.save(path);paths.append(path)
        return paths
    def make_prompt(self,paths):
        user=self.prompt.get('1.0','end-1c').strip()
        if not user:raise ValueError('Wpisz instrukcję tekstową.')
        prefix=(
            'Pracujesz na AKTUALNIE OTWARTYM modelu w ScanRuler (https://scanruler.com/) przez serwer MCP scanruler.\n'
            'NAJPIERW wywołaj rzeczywiste narzędzia scanruler.scanruler_status i scanruler.session_state. '
            'Pusta lista zasobów MCP nie oznacza braku narzędzi. '
            'Jeżeli brak dostępu do narzędzi, przerwij i zgłoś problem. '
            'Jeżeli kernel CAD jest idle, zainicjalizuj go odpowiednimi narzędziami przed operacjami CAD. '
            'Nie wymagaj obrazów; jeśli istnieje bryła CAD, kontynuuj jej poprawianie.\n'
            f'Obrazy opcjonalne: {len(paths)}. Czerwone adnotacje wskazują obszary uwagi. '
            'Wymiary ustalaj z STL i pomiarów, nie ze zdjęć.\n'
            f'Maksymalnie {self.iterations.get()} iteracji w tym zadaniu. Cel RMS {self.rms.get()} mm, jeśli można go zmierzyć. '
            'Zachowaj poprzedni najlepszy model. Eksportuj STEP i projekt po weryfikacji bryły. '
            'Podaj rzeczywiste pomiary oraz pełne ścieżki plików.\n\n'
            '=== POCZĄTEK INSTRUKCJI UŻYTKOWNIKA ===\n'
        )
        return prefix+user+'\n=== KONIEC INSTRUKCJI UŻYTKOWNIKA ===\n'
    def prepare(self):
        paths=self.save_images();prompt=self.make_prompt(paths)
        (HOME/'latest_prompt.txt').write_text(prompt,encoding='utf-8')
        self.save_settings()
        self.say(f'Zapisano instrukcję ({len(prompt)} znaków UTF-8), obrazy: {len(paths)}. Plik: {HOME / "latest_prompt.txt"}');return prompt,paths
    def prepare_only(self):
        try:self.prepare()
        except Exception as exc:messagebox.showerror('Instrukcja',str(exc))
    def run(self):
        if self.busy:self.say('Codex już pracuje.');return
        if self.runs>=self.budget.get():self.say('Wyczerpano limit uruchomień w tej sesji.');return
        exe=shutil.which('codex') or shutil.which('codex.cmd')
        if not exe:messagebox.showerror('Codex','Nie znaleziono codex w PATH. Zainstaluj CLI i uruchom ponownie program.');return
        try:prompt,paths=self.prepare()
        except Exception as exc:messagebox.showerror('Instrukcja',str(exc));return
        if not self.allow_unattended.get():
            self.say('Tryb standardowy: narzędzia MCP wymagające zgody mogą zostać odrzucone przez nieinteraktywny Codex exec. '
                     'Do zapisu użyj interaktywnego Codex lub świadomie włącz tryb automatyczny.')
        self.busy=True;self.runs+=1;self.say(f'Codex: uruchomienie {self.runs}/{self.budget.get()}.')
        self.say('Uwaga: limit dotyczy uruchomień Codex, nie liczby wywołań modelu.')
        def worker():
            try:
                # Images are passed as actual image inputs, not merely mentioned in prompt.
                cmd=self.codex_command(exe,paths)
                self.q.put(('log','Tryb uprawnień: '+('BEZ ZATWIERDZEŃ I SANDBOX (ryzykowny)' if self.allow_unattended.get() else 'standardowy')))
                flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
                self.proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=flags,cwd=str(HOME),env=self.codex_env())
                payload=prompt.encode('utf-8')
                self.proc.stdin.write(payload)
                self.proc.stdin.close()
                self.q.put(('log',f'Przekazano do Codex przez stdin: {len(payload)} bajtów UTF-8. Pełna instrukcja w latest_prompt.txt.'))
                for raw in self.proc.stdout:
                    self.consume_codex(raw)
                code=self.proc.wait();self.q.put(('log',f'Codex zakończył pracę (kod {code}).'))
            except Exception as exc:self.q.put(('log','Błąd uruchomienia: '+str(exc)))
            finally:self.q.put(('done',None))
        threading.Thread(target=worker,daemon=True).start()
    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                if os.name=='nt':subprocess.run(['taskkill','/PID',str(self.proc.pid),'/T','/F'],capture_output=True,timeout=8)
                else:self.proc.terminate()
                self.say('Zatrzymano proces Codex (operacje już wykonane w ScanRuler mogą pozostać).')
            except Exception as exc:self.say('Nie udało się zatrzymać: '+str(exc))
        else:self.say('Nie ma aktywnego procesu Codex.')
    def open_folder(self):
        if os.name=='nt':os.startfile(str(HOME))
        else:self.say(str(HOME))
    def poll(self):
        while True:
            try:kind,value=self.q.get_nowait()
            except queue.Empty:break
            if kind=='status':self.status.set(value)
            elif kind=='session':
                self.session_id=value
                self.save_settings()
            elif kind=='done':self.busy=False;self.proc=None
            else:self.say(value)
        self.root.after(120,self.poll)
    def close(self):
        if self.busy and not messagebox.askyesno('Codex pracuje','Codex nadal pracuje. Zamknąć okno i spróbować przerwać proces?'):return
        if self.busy:self.stop()
        try:self.save_settings()
        except Exception:pass
        self.root.destroy()

if __name__=='__main__':
    Studio(tk.Tk()).root.mainloop()
