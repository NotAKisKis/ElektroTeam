# ElektroManager — ElektroTeam

Projekt semestralny WSB Merito Warszawa, grupa 11, branża: sklep elektro.
System demonstracyjny internetowego sklepu z katalogiem, koszykiem, obsługą
zamówień i raportem sprzedaży. Bez płatności online.

**Status:** backend zrealizowany w zakresie MVP; integracja interfejsu
użytkownika i końcowy odbiór zespołowy wymagają osobnej weryfikacji.

## Technologie

Python 3.13, FastAPI, Flask, SQLite (dwie bazy), Pydantic, Argon2id,
RabbitMQ, Pika, Docker Compose, pytest, GitHub Actions.

## Architektura

```mermaid
flowchart TD
    F[Frontend Flask :5000] --> B[Backend FastAPI :8000]
    B --> D[(SQLite sklep)]
    D --> P[Publisher]
    P --> Q[RabbitMQ]
    Q --> W[Statistics Worker]
    W --> S[(SQLite statystyki)]
    S --> A[Statistics API :8001]
    B --> A
```

Backend jest modularnym monolitem: routes → services → repositories → SQLite.
Drugi komponent biznesowy, statystyki, posiada osobną bazę. Nie odczytuje
bezpośrednio danych sklepu. Wysyłka zdarzeń odbywa się poprzez outbox w bazie
sklepu, trwałą kolejkę i potwierdzenie publikacji. Konsument potwierdza
wiadomość po zatwierdzeniu zapisu, a unikalny identyfikator zamówienia
chroni raport przed podwójnym zliczeniem.

## Zakres backendu MVP

- Katalog, kategorie oraz operacje dodawania i edycji produktów.
- Ceny w groszach, rabaty procentowe i kwotowe, archiwizacja i przywracanie.
- Logowanie pracowników, hasze Argon2id, sesje, CSRF, kontrola uprawnień.
- Wycena koszyka po stronie serwera i zamówienie bez rejestracji.
- Transakcje, kontrola stanów magazynowych, identyfikator ponowienia żądania.
- Lista zamówień, szczegóły, statusy, anulowanie ze zwrotem stanu magazynowego.
- Raport liczby zakończonych zamówień i ich łącznej wartości.
- Asynchroniczna komunikacja RabbitMQ i uruchamianie w Docker Compose.

## Struktura

```text
app/                   API, schematy, logika i repozytoria
statistics_service/    niezależne API i konsument statystyk
frontend/catalog-frontend/  Flask, szablony i zasoby interfejsu
docs/                  kontrakty API, przekazanie i instrukcja odbioru
tests/                 testy automatyczne
scripts/               sprawdzenie integracji Docker
schema.sql             schemat bazy sklepu
event_contract.py      wspólny format zdarzenia i raportu
messaging.py           konfiguracja połączenia z RabbitMQ
Dockerfile             obraz aplikacji
compose.yaml           uruchamianie sześciu kontenerów
```

## Uruchomienie lokalne (Windows PowerShell)

Zainstaluj Git i Python 3.13.

```powershell
git clone https://github.com/NotAKisKis/ElektroTeam.git
cd ElektroTeam
# W trakcie integracji: git switch --track origin/feature/backend-foundation
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m app.create_user admin --staff
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

W drugim terminalu:

```powershell
.\.venv\Scripts\python.exe frontend/catalog-frontend/app.py
```

Hasło pracownika musi zawierać 12–256 znaków. Nie zapisuj go w repozytorium.
Polecenie create_user pomiń, jeśli konto już istnieje. Bez osobno uruchomionego
serwisu statystyk jego endpoint zwróci 503. Zwykłe zamówienia nadal działają.

## Uruchomienie pełne (Docker Compose)

Wymagany działający Docker Desktop (Linux containers) lub Docker Engine
z Compose. Ustaw lokalne hasło brokera w bieżącym terminalu:

```powershell
$env:RABBITMQ_PASSWORD = Read-Host "Local RabbitMQ password"
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose exec backend python -m app.seed
docker compose exec backend python -m app.create_user admin --staff
```

Dane Docker są przechowywane oddzielnie od lokalnej bazy. Konto RabbitMQ
domyślnie nazywa się elektro. Przy ponownym uruchomieniu istniejącego wolumenu
użyj tego samego hasła. Na komputerze deweloperskim porty udostępniono tylko
na localhost.

| Element | Adres |
|---|---|
| Frontend | http://127.0.0.1:5000 |
| Katalog | http://127.0.0.1:5000/shop |
| Panel administracyjny | http://127.0.0.1:5000/admin |
| Swagger | http://127.0.0.1:8000/docs |
| RabbitMQ Management | http://127.0.0.1:15672 |
| Statistics API | statistics-api:8001 (wewnętrzny) |

```powershell
docker compose logs --tail 50 backend publisher statistics-worker statistics-api rabbitmq
docker compose down
```

Polecenie down zachowuje wolumeny. Nie używaj down -v bez zamiaru usunięcia danych.

## Testy i demonstracja

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

Stan potwierdzony 24.12.2026 w środowisku Vitaliia: 114 testów przeszło.
Uruchomiono sześć kontenerów i wykonano rzeczywisty test RabbitMQ: po zatrzymaniu
konsumenta kolejka zawierała jedną wiadomość, a po jego starcie raport wzrósł
o jedną sprzedaż i 12 999 groszy.

Aby powtórzyć test w izolowanym środowisku demonstracyjnym, po uruchomieniu
Compose, zasianiu kategorii i utworzeniu konta pracownika:

```powershell
# Po przejrzeniu kodu zaufanego skryptu:
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
Unblock-File -LiteralPath .\scripts\check-compose.ps1
& .\scripts\check-compose.ps1
```

Skrypt tworzy fikcyjne dane, zatrzymuje konsumenta, finalizuje zamówienie,
sprawdza kolejkę, wznawia konsumenta i sprawdza aktualizację raportu.
Nie uruchamiać równolegle z innymi zakupami w tej samej bazie.

## Dokumentacja

- [Logowanie i archiwizacja](docs/auth-api.md)
- [Koszyk i zamówienia](docs/orders-api.md)
- [Obsługa zamówień przez pracownika](docs/admin-orders-api.md)
- [RabbitMQ, statystyki i Docker](docs/statistics-api.md)
- [Lista prac i kontrakt dla frontendu](docs/frontend-handoff.md)
- [Odbiór i przygotowanie wydania](docs/release-checklist.md)
- [Robocza karta oddania](docs/karta-oddania-draft.md)

## Autorzy i podział pracy

- Vitalii Sukovatyi (Vitalik2065) — backend, model danych, API, logika
  biznesowa, testy, RabbitMQ, Docker.
- Oleksii Dromashko (NotAKisKis) — frontend, interfejs, integracja API
  oraz wspólny odbiór.

Podział opisuje uzgodniony zakres odpowiedzialności. Faktycznie zrealizowany
wkład należy potwierdzić na podstawie historii commitów i PR przed oddaniem.
ChatGPT wykorzystano do planowania, generowania i refaktoryzacji części kodu,
testów oraz dokumentacji. Vitalii uruchamiał testy i weryfikował integrację
Docker/RabbitMQ lokalnie. Zakres użycia AI przez Oleksiia należy uzupełnić
w karcie oddania zgodnie z rzeczywistym wykorzystaniem.

## Ograniczenia

Lokalny prototyp dydaktyczny, nie produkt gotowy do wdrożenia publicznego.
Uprawnienia: flaga pracownika, nie pełne RBAC. Brak publicznej rejestracji,
serwerowego łączenia koszyków, płatności, wysyłek i rozliczeń. Statystyki mają
charakter asynchroniczny i obejmują tylko liczbę zakończonych zamówień
oraz ich wartość. Brak gwarancji wysokiej dostępności. Integracja rzeczywistego
frontendu z nowymi endpointami podlega końcowemu odbiorowi.
