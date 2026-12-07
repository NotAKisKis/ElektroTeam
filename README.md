
# ElektroManager — ElektroTeam

Projekt semestralny realizowany na WSB Merito Warszawa.

ElektroManager to aplikacja internetowa sklepu elektronicznego, umożliwiająca przeglądanie katalogu oraz zarządzanie produktami.

## Technologie

- Python
- FastAPI — backend REST API
- Flask — frontend
- SQLite — baza danych
- HTML, CSS, JavaScript
- Pytest — testy automatyczne

## Aktualny zakres MVP

- Przeglądanie katalogu produktów.
- Wyszukiwanie produktów.
- Filtrowanie według kategorii.
- Wyświetlanie szczegółów produktu.
- Dodawanie, edycja i usuwanie produktów.
- Zapisywanie danych w bazie SQLite.
- Walidacja danych.

## Struktura projektu

```text
ElektroTeam/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── schemas.py
│   └── seed.py
├── frontend/
│   └── catalog-frontend/
│       ├── app.py
│       ├── templates/
│       └── static/
├── tests/
├── schema.sql
├── requirements.txt
├── start_frontend.ps1
└── README.md
```

## Wymagania

- Python 3.11 lub nowszy
- SQLite 3.37 lub nowszy
- Git

## Instalacja i uruchomienie

Instrukcja dla Windows PowerShell.

### 1. Klonowanie repozytorium

```powershell
git clone https://github.com/NotAKisKis/ElektroTeam.git
cd ElektroTeam
```

### 2. Przygotowanie środowiska

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Inicjalizacja bazy danych i kategorii

```powershell
.\.venv\Scripts\python.exe -m app.seed
```

### 4. Uruchomienie backendu

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

### 5. Uruchomienie frontendu

W drugim terminalu, w katalogu głównym projektu:

```powershell
.\.venv\Scripts\python.exe frontend/catalog-frontend/app.py
```

## Adresy aplikacji

| Element | Adres |
|---|---|
| Strona główna | http://127.0.0.1:5000 |
| Katalog produktów | http://127.0.0.1:5000/shop |
| Panel administracyjny | http://127.0.0.1:5000/admin |
| Dokumentacja API | http://127.0.0.1:8000/docs |

## Ścieżka użytkownika — MVP

1. Użytkownik otwiera panel administracyjny.
2. Wybiera opcję „Add product”.
3. Wprowadza nazwę, kategorię, cenę, opis i liczbę dostępnych sztuk.
4. Zapisuje produkt w bazie danych.
5. Przechodzi do katalogu produktów (Shop).
6. Wyszukuje dodany produkt.
7. Otwiera stronę produktu i sprawdza jego szczegóły.

Po odświeżeniu strony produkt nadal jest dostępny, ponieważ dane są przechowywane w bazie SQLite.

## Testy automatyczne

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Testy obejmują operacje CRUD, walidację danych, obsługę kategorii oraz zapisywanie danych w bazie.

## Podział pracy

- **Vitalik2065** — backend, baza danych, REST API, walidacja i testy.
- **NotAKisKis** — frontend, interfejs użytkownika i integracja z API.

Historia pracy jest dostępna w commitach, Issues oraz Pull Requests w repozytorium GitHub.

## Ograniczenia aktualnej wersji

Projekt znajduje się na etapie MVP. Logowanie, autoryzacja, koszyk i składanie zamówień nie są jeszcze zaimplementowane. Panel konta prezentuje dane demonstracyjne.

Aplikacja jest przeznaczona do uruchamiania lokalnego, nie do wdrożenia produkcyjnego.
