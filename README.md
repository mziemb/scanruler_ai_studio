# ScanRuler AI Studio v0.6.1

**Polski** · [English](README.en.md)

[![Postaw mi kawę](assets/buycoffee.svg)](https://buycoffee.to/mziemb)

## Start
Uruchom `start_windows.bat`. ScanRuler otwórz na https://scanruler.com/ w przeglądarce, wczytaj STL lub projekt. Codex CLI musi być zalogowany do ChatGPT Plus, a `scanruler` MCP skonfigurowany.

## Język aplikacji

Przy pierwszym uruchomieniu aplikacja domyślnie używa języka angielskiego. Aby włączyć polski, wybierz **Language → Polski** w prawym górnym rogu. Aby wrócić do angielskiego, wybierz **Język → English**. Zmiana działa od razu i obejmuje także kolejne instrukcje dla Codexa. Program zapamiętuje wybór. Własny tekst, obrazy, oznaczenia i sesja pozostają bez zmian. Wcześniejsze wpisy dziennika, komunikaty zewnętrznych narzędzi i okna systemowe mogą zachować pierwotny język.

## Nowości
- **Tryb standardowy** (domyślny): zachowuje sandbox Codex; nieinteraktywny `codex exec` może automatycznie odrzucić narzędzia MCP wymagające zgody.
- **Otwórz interaktywny Codex (ręczne zgody)**: osobny terminal Codex, w którym można zatwierdzać operacje zapisu/eksportu. To niezależna sesja od tej w AI Studio.
- **Zezwól na automatyczne zapisy MCP**: wymaga świadomego potwierdzenia i uruchamia `codex exec --dangerously-bypass-approvals-and-sandbox`. Wyłącza nie tylko pytania o zapis, lecz również izolację Codex. Stosuj tylko w zaufanym środowisku. Zgoda nie jest zapisywana na przyszłość.
- Kontynuacja sesji Codex, dziennik JSON, UTF-8, opcjonalne obrazy z PrtSc/Win+Shift+S i Ctrl+V, adnotacje oraz czyszczenie promptu.
- Polecenie dla agenta nadal wymaga realnych narzędzi ScanRuler MCP i zachowania najlepszego modelu.

## Ważne ograniczenia
- Nie ma w Codex exec gwarantowanego, selektywnego dialogu zgody na zapisy MCP. W v0.6 wybór to interaktywna sesja terminalowa lub tryb bez zatwierdzeń (ryzykowny).
- Nie testowano na Twoim Windows. Wsparcie flag w Codex 0.166.0, szczególnie przy `exec resume`, wymaga sprawdzenia. Jeśli wystąpi błąd argumentów, kliknij **Nowa sesja Codex**.
- Tryb automatyczny nie gwarantuje sukcesu operacji ScanRuler; narzędzie MCP może mieć własne ograniczenia.
- Kontynuacja sesji i limit uruchomień nie gwarantują twardego limitu wywołań GPT.
- STOP nie cofa zmian już zapisanych przez MCP.
- AI Studio nie uruchamia lokalnej kopii ScanRuler; łączy się z ScanRuler w przeglądarce przez lokalny serwer MCP.

