"""ScanRuler AI Studio: optional images, text-first Codex CLI frontend."""
import json, os, queue, shutil, subprocess, threading, time, webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageGrab, ImageDraw

HOME = Path.home() / 'Documents' / 'ScanRuler_AI_Studio'
HOME.mkdir(parents=True, exist_ok=True)
SETTINGS = HOME / 'settings.json'

LANGUAGES = {'pl': 'Polski', 'en': 'English'}
MESSAGES = {
    'idle': {
        'pl': 'Codex: nie sprawdzono | MCP: nie sprawdzono',
        'en': 'Codex: not checked | MCP: not checked',
    },
    'open': {
        'pl': 'Otwórz ScanRuler',
        'en': 'Open ScanRuler',
    },
    'import_help': {
        'pl': 'Otwórz STL / projekt w ScanRuler',
        'en': 'How to open an STL or project',
    },
    'check': {
        'pl': 'Sprawdź konfigurację',
        'en': 'Check setup',
    },
    'live': {
        'pl': 'Test MCP na żywo (Codex)',
        'en': 'Run live MCP test (Codex)',
    },
    'instructions': {
        'pl': '3. Instrukcja tekstowa (obraz nie jest wymagany)',
        'en': '3. Instructions (no image required)',
    },
    'example': {
        'pl': 'Przeanalizuj aktualnie otwarty model w ScanRuler przez MCP. Zrekonstruuj lub popraw bryłę CAD zgodnie z geometrią STL. Zachowaj poprzedni najlepszy model, sprawdzaj poprawność SOLID i raportuj rzeczywiste wyniki pomiarów.',
        'en': 'Use MCP to inspect the model currently open in ScanRuler. Reconstruct or refine the CAD solid to match the STL geometry. Keep the best previous model, validate the solid and report actual measurements.',
    },
    'clear': {
        'pl': 'Wyczyść prompt',
        'en': 'Clear instructions',
    },
    'restore': {
        'pl': 'Wstaw przykładową instrukcję',
        'en': 'Insert example',
    },
    'images': {
        'pl': '4. Opcjonalne obrazy: Ctrl+V, PrtSc → Ctrl+V, Win+Shift+S → Ctrl+V',
        'en': '4. Optional images: Ctrl+V, PrtSc → Ctrl+V, Win+Shift+S → Ctrl+V',
    },
    'rectangle': {
        'pl': 'Prostokąt',
        'en': 'Rectangle',
    },
    'arrow': {
        'pl': 'Strzałka',
        'en': 'Arrow',
    },
    'controls': {
        'pl': '5. Uruchomienie i kontrola',
        'en': '5. Run settings',
    },
    'rms': {
        'pl': 'Docelowy RMS [mm]',
        'en': 'Target RMS [mm]',
    },
    'resume': {
        'pl': 'Kontynuuj poprzednią sesję Codex (resume)',
        'en': 'Resume the previous Codex session',
    },
    'sandbox': {
        'pl': 'Tryb sandbox Codex',
        'en': 'Codex sandbox',
    },
    'automatic': {
        'pl': 'Zezwól na automatyczne zapisy MCP (tryb bez zatwierdzeń)',
        'en': 'Allow automatic MCP writes (no approvals or sandbox)',
    },
    'interactive': {
        'pl': 'Otwórz interaktywny Codex (ręczne zgody)',
        'en': 'Open interactive Codex (manual approvals)',
    },
    'new': {
        'pl': 'Nowa sesja Codex (bez usuwania projektu)',
        'en': 'New Codex session (keep the project)',
    },
    'run': {
        'pl': 'Uruchom Codex z aktualną instrukcją',
        'en': 'Run Codex with current instructions',
    },
    'stop': {
        'pl': 'STOP — przerwij proces Codex',
        'en': 'STOP — end the Codex process',
    },
    'save': {
        'pl': 'Zapisz instrukcję i obrazy (bez uruchamiania)',
        'en': 'Save instructions and images without running',
    },
    'folder': {
        'pl': 'Otwórz folder wyników',
        'en': 'Open output folder',
    },
    'log': {
        'pl': 'Dziennik działania',
        'en': 'Activity log',
    },
    'ready': {
        'pl': 'Gotowe. ScanRuler działa w przeglądarce: https://scanruler.com/. Otwórz tam STL lub projekt. Obrazy są opcjonalne.',
        'en': 'Ready. Open an STL file or project in ScanRuler at https://scanruler.com/. Images are optional.',
    },
    'warning': {
        'pl': 'Uprawnienia Codex — ostrzeżenie',
        'en': 'Codex permissions — warning',
    },
    'confirm': {
        'pl': 'Tryb automatyczny wyłącza mechanizmy zatwierdzania i izolacji Codex. Agent może uruchamiać polecenia i modyfikować pliki na Twoim komputerze bez kolejnych pytań. Korzystaj wyłącznie z zaufanego modelu i instrukcji.\n\nCzy świadomie zezwalasz na takie działanie dla tej sesji?',
        'en': 'Automatic mode disables Codex approvals and sandboxing. The agent can run commands and modify files on your computer without asking again. Only use this with a trusted model and instructions.\n\nAllow this for this session?',
    },
    'enabled': {
        'pl': 'UWAGA: aktywowano tryb bez zatwierdzeń i sandbox. Włączony tylko do zamknięcia aplikacji.',
        'en': 'WARNING: Approvals and sandboxing are disabled until you turn this mode off or close the app.',
    },
    'disabled': {
        'pl': 'Przywrócono tryb z ograniczeniami Codex.',
        'en': 'Codex restrictions restored.',
    },
    'terminal': {
        'pl': 'Otwórz ręcznie terminal i wpisz: codex',
        'en': 'Open a terminal and enter: codex',
    },
    'opened': {
        'pl': 'Uruchomiono interaktywny Codex w nowym oknie. Zatwierdzaj wymagane operacje w terminalu.',
        'en': 'Interactive Codex opened in a new window. Approve operations in the terminal when prompted.',
    },
    'terminal_error': {
        'pl': 'Nie udało się otworzyć terminala: ',
        'en': 'Could not open the terminal: ',
    },
    'running': {
        'pl': 'Nie można zmienić sesji w trakcie pracy Codex.',
        'en': 'Cannot change sessions while Codex is running.',
    },
    'started': {
        'pl': 'Rozpoczęto nowy wątek Codex. Model ScanRuler pozostaje bez zmian.',
        'en': 'Started a new Codex thread. The ScanRuler model is unchanged.',
    },
    'denied': {
        'pl': 'Brak potwierdzenia uprawnień do trybu automatycznego.',
        'en': 'Automatic mode requires explicit confirmation.',
    },
    'session': {
        'pl': 'Sesja Codex: ',
        'en': 'Codex session: ',
    },
    'codex_error': {
        'pl': 'BŁĄD CODEX: ',
        'en': 'CODEX ERROR: ',
    },
    'error': {
        'pl': 'BŁĄD: ',
        'en': 'ERROR: ',
    },
    'completed': {
        'pl': 'Zakończono turę Codex. ',
        'en': 'Codex turn complete. ',
    },
    'cleared': {
        'pl': 'Wyczyszczono pole instrukcji. Obrazy i aktualny projekt pozostają bez zmian.',
        'en': 'Instructions cleared. Images and the current project are unchanged.',
    },
    'url_opened': {
        'pl': 'Otwarto adres ScanRuler: ',
        'en': 'Opened ScanRuler URL: ',
    },
    'mcp_list': {
        'pl': 'Lista MCP:\n',
        'en': 'MCP list:\n',
    },
    'check_error': {
        'pl': 'Błąd sprawdzania: ',
        'en': 'Setup check failed: ',
    },
    'finish': {
        'pl': 'Najpierw zakończ bieżące zadanie.',
        'en': 'Finish the current task first.',
    },
    'testing': {
        'pl': 'Test na żywo: uruchamiam Codex. Test może zużyć część limitu ChatGPT Plus.',
        'en': 'Starting a live Codex test. This may count toward your ChatGPT Plus usage limit.',
    },
    'test_prompt': {
        'pl': 'Sprawdź połączenie z ScanRuler otwartym w przeglądarce na https://scanruler.com/. WYWOŁAJ narzędzia MCP scanruler.scanruler_status i scanruler.session_state. Nie używaj list_mcp_resources do ustalenia, czy istnieją narzędzia. Podaj stan połączenia, nazwę otwartego modelu i kernel.status/ready. Nie zmieniaj niczego i nie inicjalizuj kernela. Jeżeli narzędzia są niedostępne, zgłoś to wprost.',
        'en': 'Check the connection to ScanRuler open at https://scanruler.com/ in the browser. CALL the MCP tools scanruler.scanruler_status and scanruler.session_state. Do not use list_mcp_resources to check whether tools exist. Report the connection status, open model name and kernel.status/ready. Do not make changes or initialize the kernel. If tools are unavailable, say so explicitly. Respond in English.',
    },
    'test_error': {
        'pl': 'Błąd testu MCP: ',
        'en': 'MCP test error: ',
    },
    'test_failed': {
        'pl': 'Test MCP nieudany: ',
        'en': 'MCP test failed: ',
    },
    'clipboard': {
        'pl': 'Schowek',
        'en': 'Clipboard',
    },
    'unsupported': {
        'pl': 'Schowek nie zawiera obsługiwanego obrazu.',
        'en': 'No supported image on the clipboard.',
    },
    'no_clipboard': {
        'pl': 'Brak obrazu w schowku. Użyj PrtSc lub Win+Shift+S.',
        'en': 'No image on the clipboard. Use PrtSc or Win+Shift+S.',
    },
    'filetype': {
        'pl': 'Obrazy',
        'en': 'Images',
    },
    'added': {
        'pl': 'Dodano opcjonalny obraz: ',
        'en': 'Added optional image: ',
    },
    'empty': {
        'pl': 'Brak obrazu — możesz pracować wyłącznie tekstowo.',
        'en': 'No image selected. You can work with text alone.',
    },
    'required': {
        'pl': 'Wpisz instrukcję tekstową.',
        'en': 'Enter instructions before continuing.',
    },
    'prompt': {
        'pl': 'Instrukcja',
        'en': 'Instructions',
    },
    'busy': {
        'pl': 'Codex już pracuje.',
        'en': 'Codex is already running.',
    },
    'limit': {
        'pl': 'Wyczerpano limit uruchomień w tej sesji.',
        'en': 'You have reached the Codex run limit for this session.',
    },
    'standard_info': {
        'pl': 'Tryb standardowy: narzędzia MCP wymagające zgody mogą zostać odrzucone przez nieinteraktywny Codex exec. Do zapisu użyj interaktywnego Codex lub świadomie włącz tryb automatyczny.',
        'en': 'Standard mode: non-interactive Codex exec may reject MCP tools that require approval. For write operations, use interactive Codex or explicitly enable automatic mode.',
    },
    'note': {
        'pl': 'Uwaga: limit dotyczy uruchomień Codex, nie liczby wywołań modelu.',
        'en': 'The limit counts Codex runs, not individual model calls.',
    },
    'launch_error': {
        'pl': 'Błąd uruchomienia: ',
        'en': 'Could not start Codex: ',
    },
    'stopped': {
        'pl': 'Zatrzymano proces Codex (operacje już wykonane w ScanRuler mogą pozostać).',
        'en': 'Codex stopped. Changes already made in ScanRuler may remain.',
    },
    'stop_error': {
        'pl': 'Nie udało się zatrzymać: ',
        'en': 'Could not stop Codex: ',
    },
    'inactive': {
        'pl': 'Nie ma aktywnego procesu Codex.',
        'en': 'No active Codex process.',
    },
    'paste': {
        'pl': 'Wklej schowek',
        'en': 'Paste image',
    },
    'add': {
        'pl': 'Dodaj zdjęcia',
        'en': 'Add images',
    },
    'remove': {
        'pl': 'Usuń obraz',
        'en': 'Remove image',
    },
    'unmark': {
        'pl': 'Wyczyść oznaczenia',
        'en': 'Clear annotations',
    },
    'iterations': {
        'pl': 'Maks. iteracji w instrukcji',
        'en': 'Max. iterations in prompt',
    },
    'budget': {
        'pl': 'Budżet uruchomień Codex',
        'en': 'Codex run limit',
    },
    'address': {
        'pl': 'Adres',
        'en': 'URL',
    },
    'invalid': {
        'pl': 'Podaj adres http:// lub https://',
        'en': 'Enter an http:// or https:// URL.',
    },
    'import_title': {
        'pl': 'Import modelu',
        'en': 'Import model',
    },
    'how': {
        'pl': 'W oknie ScanRuler użyj jego funkcji otwierania/importu, aby wczytać STL/OBJ lub wcześniejszy projekt.\n\nAI Studio nie importuje pliku do ScanRuler bezpośrednio: korzysta z aktualnie otwartego modelu przez MCP.',
        'en': 'Use Open or Import in ScanRuler to load an STL, OBJ or saved project.\n\nAI Studio works with the model currently open in ScanRuler through MCP. It does not import files directly.',
    },
    'missing': {
        'pl': 'Nie znaleziono Codex CLI.',
        'en': 'Codex CLI not found.',
    },
    'path': {
        'pl': 'Nie znaleziono codex w PATH. Zainstaluj CLI i uruchom ponownie program.',
        'en': 'Codex is missing from PATH. Install the CLI and restart this app.',
    },
    'permissions': {
        'pl': 'Tryb uprawnień: ',
        'en': 'Permissions: ',
    },
    'unsafe': {
        'pl': 'BEZ ZATWIERDZEŃ I SANDBOX (ryzykowny)',
        'en': 'NO APPROVALS OR SANDBOX (high risk)',
    },
    'standard': {
        'pl': 'standardowy',
        'en': 'standard',
    },
    'closing': {
        'pl': 'Codex pracuje',
        'en': 'Codex is running',
    },
    'close_question': {
        'pl': 'Codex nadal pracuje. Zamknąć okno i spróbować przerwać proces?',
        'en': 'Codex is still running. Close the window and try to stop the process?',
    },
    'url_hint': {
        'pl': ' (jeśli nie działa, wpisz właściwy adres).',
        'en': ' (if it does not open, check the URL).',
    },
    'test_exit': {
        'pl': 'Test zakończony: kod {}. Zweryfikuj wynik narzędzi MCP powyżej.',
        'en': 'Test finished with exit code {}. Check the MCP results above.',
    },
    'image_error': {
        'pl': 'Nie można otworzyć {}: {}',
        'en': 'Could not open {}: {}',
    },
    'saved': {
        'pl': 'Zapisano instrukcję ({} znaków UTF-8), obrazy: {}. Plik: {}',
        'en': 'Saved instructions ({} characters, UTF-8) and {} image(s). File: {}',
    },
    'run_count': {
        'pl': 'Codex: uruchomienie {}/{}.',
        'en': 'Codex run {}/{}.',
    },
    'sent': {
        'pl': 'Przekazano do Codex przez stdin: {} bajtów UTF-8. Pełna instrukcja w latest_prompt.txt.',
        'en': 'Sent {} UTF-8 bytes to Codex via stdin. See latest_prompt.txt for the full instructions.',
    },
    'exit': {
        'pl': 'Codex zakończył pracę (kod {}).',
        'en': 'Codex exited with code {}.',
    },
    'language': {
        'pl': 'Język',
        'en': 'Language',
    },
    'changed': {
        'pl': 'Zmieniono język na polski.',
        'en': 'Switched to English.',
    },
    'not_found': {
        'pl': 'NIE ZNALEZIONO',
        'en': 'NOT FOUND',
    },
    'configured': {
        'pl': 'zapisany w konfiguracji (niezweryfikowany)',
        'en': 'configured (not verified)',
    },
    'available': {
        'pl': 'dostępny',
        'en': 'available',
    },
    'missing_status': {
        'pl': 'Codex: NIE ZNALEZIONO | MCP: nie sprawdzono',
        'en': 'Codex: NOT FOUND | MCP: not checked',
    },
    'settings_error': {
        'pl': 'Nie udało się zapisać ustawienia języka.',
        'en': 'Could not save your language preference.',
    },
    'task': {
        'pl': 'Pracujesz na AKTUALNIE OTWARTYM modelu w ScanRuler (https://scanruler.com/) przez serwer MCP scanruler.\nNAJPIERW wywołaj rzeczywiste narzędzia scanruler.scanruler_status i scanruler.session_state. Pusta lista zasobów MCP nie oznacza braku narzędzi. Jeżeli brak dostępu do narzędzi, przerwij i zgłoś problem. Jeżeli kernel CAD jest idle, zainicjalizuj go odpowiednimi narzędziami przed operacjami CAD. Nie wymagaj obrazów; jeśli istnieje bryła CAD, kontynuuj jej poprawianie.\nObrazy opcjonalne: {images}. Czerwone adnotacje wskazują obszary uwagi. Wymiary ustalaj z STL i pomiarów, nie ze zdjęć.\nMaksymalnie {iterations} iteracji w tym zadaniu. Cel RMS {rms} mm, jeśli można go zmierzyć. Zachowaj poprzedni najlepszy model. Eksportuj STEP i projekt po weryfikacji bryły. Podaj rzeczywiste pomiary oraz pełne ścieżki plików. Odpowiedz po polsku.\n\n=== POCZĄTEK INSTRUKCJI UŻYTKOWNIKA ===\n{user}\n=== KONIEC INSTRUKCJI UŻYTKOWNIKA ===\n',
        'en': 'Work on the model CURRENTLY OPEN in ScanRuler (https://scanruler.com/) through the scanruler MCP server.\nFIRST call the actual tools scanruler.scanruler_status and scanruler.session_state. An empty MCP resource list does not mean tools are unavailable. If you cannot access the tools, stop and report the problem. If the CAD kernel is idle, initialize it with the appropriate tools before performing CAD operations. Images are optional. If a CAD solid already exists, continue refining it.\nOptional images: {images}. Red annotations highlight areas of interest. Derive dimensions from the STL and measurements, not from photos.\nRun at most {iterations} iterations for this task. Target RMS: {rms} mm if measurable. Keep the best previous model. Export the STEP file and project after validating the solid. Report actual measurements and full file paths. Respond in English.\n\n=== BEGIN USER INSTRUCTIONS ===\n{user}\n=== END USER INSTRUCTIONS ===\n',
    },
}


def load_settings():
    try: return json.loads(SETTINGS.read_text(encoding='utf-8'))
    except (OSError, ValueError): return {}

class Studio:
    def __init__(self, root):
        self.root=root; root.title('ScanRuler AI Studio — Codex + MCP'); root.geometry('1160x820')
        self.q=queue.Queue(); self.proc=None; self.busy=False; self.image=None; self.preview=None
        self.annotations=[]; self.anchor=None; self.temp=None; self.image_path=None
        self.images=[]; self.runs=0; self.settings=load_settings()
        self.lang = 'en' if self.settings.get('language') == 'en' else 'pl'
        self.labels = {}
        self.check_result = ()
        self.language = tk.StringVar(value=LANGUAGES[self.lang])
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
        self.status=tk.StringVar(value=self.tr('idle'))
        self.build_ui()
        root.bind('<Control-v>', self.paste_event)
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(120,self.poll)

    def tr(self, key):
        return MESSAGES[key][self.lang]

    def label(self, key):
        if key not in self.labels:
            self.labels[key] = tk.StringVar(value=self.tr(key))
        return self.labels[key]

    def update_status(self):
        if not self.check_result:
            text = self.tr('idle')
        elif self.check_result[0] == 'missing':
            text = self.tr('missing_status')
        elif self.check_result[0] == 'error':
            text = self.tr('check_error') + self.check_result[1]
        else:
            _, version, found = self.check_result
            version = version or self.tr('available')
            mcp = self.tr('configured' if found else 'not_found')
            text = f'Codex: {version} | MCP: {mcp}'
        self.status.set(text)

    def switch_language(self, event=None):
        target = 'en' if self.language.get() == 'English' else 'pl'
        if target == self.lang:
            return
        example = self.prompt.get('1.0', 'end-1c') == self.tr('example')
        previous_clipboard = self.tr('clipboard')
        self.lang = target
        for key, var in self.labels.items():
            var.set(self.tr(key))
        if example:
            self.restore_prompt()
        selected = self.image_list.curselection()
        for i, item in enumerate(self.images):
            if item['name'] == previous_clipboard:
                item['name'] = self.tr('clipboard')
                self.image_list.delete(i)
                self.image_list.insert(i, f"{i+1}. {item['name']}")
        if selected:
            self.image_list.selection_clear(0, 'end')
            self.image_list.selection_set(selected[0])
        self.update_status()
        self.draw()
        self.say(self.tr('changed'))
        try:
            self.settings['language'] = target
            SETTINGS.write_text(json.dumps(self.settings, indent=2, ensure_ascii=False), encoding='utf-8')
        except OSError as exc:
            self.say(f"{self.tr('settings_error')} {exc}")

    def build_ui(self):
        head=ttk.Frame(self.root,padding=9); head.pack(fill='x')
        selector = ttk.Combobox(head, textvariable=self.language, values=tuple(LANGUAGES.values()),
                                state='readonly', width=9)
        selector.pack(side='right')
        selector.bind('<<ComboboxSelected>>', self.switch_language)
        ttk.Label(head, textvariable=self.label('language')).pack(side='right', padx=6)
        ttk.Label(head,text='1. ScanRuler',font=('Segoe UI',11,'bold')).pack(side='left')
        ttk.Entry(head,textvariable=self.url,width=30).pack(side='left',padx=7)
        ttk.Button(head,textvariable=self.label('open'),command=self.open_scanruler).pack(side='left',padx=3)
        ttk.Button(head,textvariable=self.label('import_help'),command=self.open_model_help).pack(side='left',padx=3)
        row=ttk.Frame(self.root,padding=(9,0,9,8));row.pack(fill='x')
        ttk.Label(row,text='2. Codex + MCP',font=('Segoe UI',11,'bold')).pack(side='left')
        ttk.Button(row,textvariable=self.label('check'),command=self.check).pack(side='left',padx=8)
        ttk.Button(row,textvariable=self.label('live'),command=self.live_check).pack(side='left',padx=5)
        ttk.Label(row,textvariable=self.status).pack(side='left')
        pan=ttk.Panedwindow(self.root,orient='horizontal');pan.pack(fill='both',expand=True,padx=9,pady=4)
        left=ttk.Frame(pan,padding=5); right=ttk.Frame(pan,padding=5)
        pan.add(left,weight=3);pan.add(right,weight=2)
        ttk.Label(left,textvariable=self.label('instructions'),font=('Segoe UI',11,'bold')).pack(anchor='w')
        self.prompt=tk.Text(left,height=9,wrap='word',undo=True,font=('Segoe UI',10));self.prompt.pack(fill='x',pady=(7,4))
        self.prompt.insert('1.0',self.tr('example'))
        prompt_actions=ttk.Frame(left);prompt_actions.pack(fill='x',pady=(0,7))
        ttk.Button(prompt_actions,textvariable=self.label('clear'),command=self.clear_prompt).pack(side='left')
        ttk.Button(prompt_actions,textvariable=self.label('restore'),command=self.restore_prompt).pack(side='left',padx=6)
        ttk.Label(left,textvariable=self.label('images'),font=('Segoe UI',10,'bold')).pack(anchor='w',pady=(6,4))
        tools=ttk.Frame(left);tools.pack(fill='x')
        for label,cmd in [(self.label('paste'),self.paste),(self.label('add'),self.add_images),(self.label('remove'),self.remove_image),(self.label('unmark'),self.clear_annotations)]:
            ttk.Button(tools,textvariable=label,command=cmd).pack(side='left',padx=(0,5))
        self.image_list=tk.Listbox(left,height=3,exportselection=False);self.image_list.pack(fill='x',pady=5)
        self.image_list.bind('<<ListboxSelect>>',self.select_image)
        mark=ttk.Frame(left);mark.pack(fill='x')
        ttk.Radiobutton(mark,textvariable=self.label('rectangle'),variable=self.mode,value='rectangle').pack(side='left')
        ttk.Radiobutton(mark,textvariable=self.label('arrow'),variable=self.mode,value='arrow').pack(side='left',padx=8)
        self.canvas=tk.Canvas(left,bg='#25292f',height=290,highlightthickness=0);self.canvas.pack(fill='both',expand=True,pady=5)
        self.canvas.bind('<ButtonPress-1>',self.start);self.canvas.bind('<B1-Motion>',self.drag);self.canvas.bind('<ButtonRelease-1>',self.end)
        self.canvas.bind('<Configure>',lambda _:self.draw())
        ttk.Label(right,textvariable=self.label('controls'),font=('Segoe UI',11,'bold')).pack(anchor='w')
        for label,var in [(self.label('iterations'),self.iterations),(self.label('budget'),self.budget)]:
            r=ttk.Frame(right);r.pack(fill='x',pady=5);ttk.Label(r,textvariable=label).pack(side='left');ttk.Spinbox(r,from_=1,to=100,textvariable=var,width=7).pack(side='right')
        r=ttk.Frame(right);r.pack(fill='x',pady=5);ttk.Label(r,textvariable=self.label('rms')).pack(side='left');ttk.Entry(r,textvariable=self.rms,width=9).pack(side='right')
        ttk.Checkbutton(right,textvariable=self.label('resume'),variable=self.use_resume).pack(anchor='w',pady=(9,2))
        r=ttk.Frame(right);r.pack(fill='x',pady=3)
        ttk.Label(r,textvariable=self.label('sandbox')).pack(side='left')
        ttk.Combobox(r,textvariable=self.sandbox,values=('workspace-write','read-only'),state='readonly',width=18).pack(side='right')
        ttk.Checkbutton(right,textvariable=self.label('automatic'),variable=self.allow_unattended,command=self.permission_toggle).pack(anchor='w',pady=(7,2))
        ttk.Button(right,textvariable=self.label('interactive'),command=self.open_interactive_codex).pack(fill='x',pady=3)
        ttk.Button(right,textvariable=self.label('new'),command=self.new_session).pack(fill='x',pady=3)
        ttk.Button(right,textvariable=self.label('run'),command=self.run).pack(fill='x',pady=(13,4))
        ttk.Button(right,textvariable=self.label('stop'),command=self.stop).pack(fill='x',pady=4)
        ttk.Button(right,textvariable=self.label('save'),command=self.prepare_only).pack(fill='x',pady=4)
        ttk.Button(right,textvariable=self.label('folder'),command=self.open_folder).pack(fill='x',pady=4)
        ttk.Label(right,textvariable=self.label('log'),font=('Segoe UI',10,'bold')).pack(anchor='w',pady=(15,5))
        self.log=tk.Text(right,height=19,wrap='word',state='disabled',font=('Consolas',10));self.log.pack(fill='both',expand=True)
        self.say(self.tr('ready'))

    def permission_toggle(self):
        if self.allow_unattended.get():
            approved=messagebox.askyesno(
                self.tr('warning'),
                self.tr('confirm'))
            if not approved:
                self.allow_unattended.set(False)
                self.confirmed_unattended=False
                return
            self.confirmed_unattended=True
            self.say(self.tr('enabled'))
        else:
            self.confirmed_unattended=False
            self.say(self.tr('disabled'))

    def open_interactive_codex(self):
        if os.name!='nt':
            self.say(self.tr('terminal'))
            return
        try:
            # Launch an interactive session in a separate Windows console,
            # where Codex can request approvals from the user.
            subprocess.Popen(['cmd.exe','/c','start','"Codex — ScanRuler"','cmd.exe','/k','codex'],
                             cwd=str(HOME),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.say(self.tr('opened'))
        except Exception as exc:
            self.say(self.tr('terminal_error')+str(exc))

    def new_session(self):
        if self.busy:
            self.say(self.tr('running'))
            return
        self.session_id=None
        self.save_settings()
        self.say(self.tr('started'))

    def save_settings(self):
        self.settings.update({
            'language': self.lang,
            'scanruler_url':self.url.get(),'iterations':self.iterations.get(),
            'budget':self.budget.get(),'rms':self.rms.get(),
            'session_id':self.session_id,'sandbox':self.sandbox.get()
        })
        SETTINGS.write_text(json.dumps(self.settings, indent=2, ensure_ascii=False), encoding='utf-8')

    def codex_command(self,exe,images=None):
        if self.allow_unattended.get() and not self.confirmed_unattended:
            raise RuntimeError(self.tr('denied'))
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
                self.q.put(('log',self.tr('session')+sid))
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
            self.q.put(('log',self.tr('codex_error')+json.dumps(obj,ensure_ascii=False)))
        elif obj.get('type')=='error':
            self.q.put(('log',self.tr('error')+str(obj.get('message',obj))))
        elif obj.get('type')=='turn.completed':
            usage=obj.get('usage') or {}
            self.q.put(('log',self.tr('completed')+str(usage)))

    def clear_prompt(self):
        self.prompt.delete('1.0','end')
        self.prompt.focus_set()
        self.say(self.tr('cleared'))

    def restore_prompt(self):
        self.prompt.delete('1.0','end')
        self.prompt.insert('1.0',self.tr('example'))
        self.prompt.focus_set()

    def say(self,text):
        self.log.configure(state='normal');self.log.insert('end',str(text)+'\n');self.log.see('end');self.log.configure(state='disabled')
    def open_scanruler(self):
        url=self.url.get().strip()
        if not url.startswith(('http://','https://')):messagebox.showerror(self.tr('address'),self.tr('invalid'));return
        webbrowser.open(url);self.say(self.tr('url_opened')+url+self.tr('url_hint'))
    def open_model_help(self):
        self.open_scanruler()
        messagebox.showinfo(self.tr('import_title'),self.tr('how'))
    def check(self):
        def worker():
            exe=shutil.which('codex') or shutil.which('codex.cmd')
            if not exe:self.q.put(('status', ('missing',)));return
            try:
                kwargs={'capture_output':True,'text':True,'timeout':25,'errors':'replace'}
                version=subprocess.run([exe,'--version'],**kwargs)
                result=subprocess.run([exe,'mcp','list'],**kwargs)
                found='scanruler' in (result.stdout+' '+result.stderr).lower()
                self.q.put(('status', ('ok', version.stdout.strip(), found)))
                self.q.put(('log',self.tr('mcp_list')+(result.stdout or result.stderr).strip()))
            except Exception as exc:self.q.put(('status', ('error', str(exc))))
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
            self.say(self.tr('finish'))
            return
        exe=shutil.which('codex') or shutil.which('codex.cmd')
        if not exe:
            messagebox.showerror('Codex',self.tr('missing'))
            return
        self.busy=True
        self.say(self.tr('testing'))
        prompt=(self.tr('test_prompt'))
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
                self.q.put(('log',self.tr('test_exit').format(self.proc.wait())))
            except Exception as exc:
                self.q.put(('log',self.tr('test_error')+str(exc)))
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
            self.q.put(('log',self.tr('test_failed')+str(obj)))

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
            if isinstance(obj,Image.Image):self.add_image(obj,self.tr('clipboard'))
            elif isinstance(obj,list):
                n=0
                for path in obj:
                    try:self.add_image(Image.open(path),Path(path).name);n+=1
                    except Exception:pass
                if not n:self.say(self.tr('unsupported'))
            else:self.say(self.tr('no_clipboard'))
        except Exception as exc:messagebox.showerror(self.tr('clipboard'),str(exc))
    def add_images(self):
        paths=filedialog.askopenfilenames(filetypes=[(self.tr('filetype'),'*.png *.jpg *.jpeg *.webp *.bmp')])
        for path in paths:
            try:self.add_image(Image.open(path),Path(path).name)
            except Exception as exc:self.say(self.tr('image_error').format(path, exc))
    def add_image(self,image,name):
        item={'image':image.convert('RGB').copy(),'name':name,'marks':[]}
        self.images.append(item);self.image_list.insert('end',f'{len(self.images)}. {name}')
        self.image_list.selection_clear(0,'end');self.image_list.selection_set('end');self.image_list.see('end');self.select_image()
        self.say(self.tr('added')+name)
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
            self.canvas.create_text(20,25,anchor='nw',fill='#dddddd',text=self.tr('empty'))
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
        if not user:raise ValueError(self.tr('required'))
        return self.tr('task').format(images=len(paths), iterations=self.iterations.get(),
                                      rms=self.rms.get(), user=user)
    def prepare(self):
        paths=self.save_images();prompt=self.make_prompt(paths)
        (HOME/'latest_prompt.txt').write_text(prompt,encoding='utf-8')
        self.save_settings()
        self.say(self.tr('saved').format(len(prompt), len(paths), HOME / 'latest_prompt.txt'));return prompt,paths
    def prepare_only(self):
        try:self.prepare()
        except Exception as exc:messagebox.showerror(self.tr('prompt'),str(exc))
    def run(self):
        if self.busy:self.say(self.tr('busy'));return
        if self.runs>=self.budget.get():self.say(self.tr('limit'));return
        exe=shutil.which('codex') or shutil.which('codex.cmd')
        if not exe:messagebox.showerror('Codex',self.tr('path'));return
        try:prompt,paths=self.prepare()
        except Exception as exc:messagebox.showerror(self.tr('prompt'),str(exc));return
        if not self.allow_unattended.get():
            self.say(self.tr('standard_info'))
        self.busy=True;self.runs+=1;self.say(self.tr('run_count').format(self.runs, self.budget.get()))
        self.say(self.tr('note'))
        def worker():
            try:
                # Images are passed as actual image inputs, not merely mentioned in prompt.
                cmd=self.codex_command(exe,paths)
                self.q.put(('log',self.tr('permissions')+(self.tr('unsafe') if self.allow_unattended.get() else self.tr('standard'))))
                flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
                self.proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=flags,cwd=str(HOME),env=self.codex_env())
                payload=prompt.encode('utf-8')
                self.proc.stdin.write(payload)
                self.proc.stdin.close()
                self.q.put(('log',self.tr('sent').format(len(payload))))
                for raw in self.proc.stdout:
                    self.consume_codex(raw)
                code=self.proc.wait();self.q.put(('log',self.tr('exit').format(code)))
            except Exception as exc:self.q.put(('log',self.tr('launch_error')+str(exc)))
            finally:self.q.put(('done',None))
        threading.Thread(target=worker,daemon=True).start()
    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                if os.name=='nt':subprocess.run(['taskkill','/PID',str(self.proc.pid),'/T','/F'],capture_output=True,timeout=8)
                else:self.proc.terminate()
                self.say(self.tr('stopped'))
            except Exception as exc:self.say(self.tr('stop_error')+str(exc))
        else:self.say(self.tr('inactive'))
    def open_folder(self):
        if os.name=='nt':os.startfile(str(HOME))
        else:self.say(str(HOME))
    def poll(self):
        while True:
            try:kind,value=self.q.get_nowait()
            except queue.Empty:break
            if kind=='status':
                self.check_result=value
                self.update_status()
            elif kind=='session':
                self.session_id=value
                self.save_settings()
            elif kind=='done':self.busy=False;self.proc=None
            else:self.say(value)
        self.root.after(120,self.poll)
    def close(self):
        if self.busy and not messagebox.askyesno(self.tr('closing'),self.tr('close_question')):return
        if self.busy:self.stop()
        try:self.save_settings()
        except Exception:pass
        self.root.destroy()

if __name__=='__main__':
    Studio(tk.Tk()).root.mainloop()
