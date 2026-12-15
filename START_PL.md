# Recall — projekt 13

## Windows

1. Rozpakuj całe archiwum do krótkiej ścieżki, np. C:\Projekty\Recall.
2. Otwórz folder, w którym leży start_windows.bat. Uruchom ten plik dwuklikiem. Potrzebujesz Pythona 3.12–3.14 z poleceniem py. Pierwsza instalacja wymaga internetu.
3. Zostaw okno terminala otwarte. Jeśli przeglądarka nie otworzy się automatycznie, skopiuj adres po „Recall running at”. Port jest wybierany automatycznie.
4. Zatrzymasz program skrótem Ctrl+C w terminalu. Ponowne uruchomienie w tym samym folderze zachowa zatwierdzone wpisy w recall.db.

W VS Code otwórz folder projektu i w terminalu PowerShell wpisz:

```powershell
.\start_windows.bat
```

W razie problemów sprawdź wersję przez `py -V`. Jeśli masz kilka wersji, możesz przed pierwszym startem utworzyć środowisko przez `py -3.14 -m venv .venv`. Nie musisz aktywować środowiska. Testy po instalacji uruchomisz przez `.\.venv\Scripts\python.exe -m unittest -v`.

## Wypróbuj pamięć

Wybierz Northstar Capital. Wpisz „Co zrobić, jeśli brakuje instrukcji rozliczeniowych?” i kliknij Find guidance. Zobaczysz cytat OPS-142 po angielsku. Zmień klienta na Cedar Partners i kliknij Missing SSI. Zobaczysz CED-015.

Wróć do Northstar i kliknij + Add note. Wybierz Missing SSI. Jako treść wpisz „Otwórz zgłoszenie dla zespołu Demo Review i zapisz numer sprawy”. W Source reference wpisz OPS-204. Zatwierdź przez Submit for review. Kliknij Missing SSI. Wciąż obowiązuje OPS-142.

Kliknij Approve i potwierdź zmianę. Zamknij program, uruchom ponownie i kliknij Missing SSI. Powinien pojawić się OPS-204. Activity pokazuje historię. Forget usuwa treść i oznaczenie źródła. Poprzedni wpis nie wraca automatycznie.

Pozostałe przykłady to „różnica salda”, „nierozliczona transakcja” i „przekazanie zmiany”. Ostatni przykład ma źródło u Orion Asset Management.

## Dodatkowe funkcje

Domyślnie działa lokalny klasyfikator i wyszukiwanie cytatów. Jeśli masz uruchomioną Ollamę z lokalnym modelem, ustaw w PowerShell `$env:RECALL_MODEL="nazwa-z-ollama-list"` i uruchom skrypt w tym samym terminalu. Streszczenia wymagają sprawdzenia. Aby wrócić do samych cytatów, zamknij terminal i uruchom skrypt dwuklikiem.

Korzystaj wyłącznie z fikcyjnych danych. To demonstracja jednoosobowa. Ta sama osoba może dodać i zatwierdzić wpis.

## Ćwiczenie z Pythona

W recall/agent.py znajdź EXAMPLES i dodaj „rozbieżność salda” do grupy Cash break. Uruchom ponownie program. Sprawdź, czy fraza zwraca REC-031 u Northstar i brak źródła u Cedar. Następnie dopisz przykład do test_router w tests/test_recall.py.
