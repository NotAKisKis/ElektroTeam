# Karta oddania — ElektroManager (wersja robocza)

**Zespół:** ElektroTeam — grupa 11, WSB Merito Warszawa
**Członkowie:** Vitalii Sukovatyi, Oleksii Dromashko
**Firma / branża:** Sklep Elektro (demonstracyjny sklep z elektroniką)
**Repozytorium:** https://github.com/NotAKisKis/ElektroTeam
**Wersja oddawana (tag/release i SHA):** [UZUPEŁNIĆ PO ODBIORZE]
**Etapy Z1–Z7:** [SPRAWDZIĆ Z KARTĄ PROJEKTU I MOODLE]

## Opis systemu

System demonstracyjny umożliwia zarządzanie katalogiem, rabatami i stanem
magazynowym, wycenę koszyka, tworzenie i obsługę zamówień oraz obliczanie
statystyk zakończonych sprzedaży. Główna część to modularny backend FastAPI
z SQLite; frontend wykorzystuje Flask. Zdarzenia zakończenia zamówienia
przekazywane są przez RabbitMQ do niezależnego serwisu statystyk.
Zakres interfejsu użytkownika: [POTWIERDZIĆ PO INTEGRACJI].

## Uruchomienie

Zgodnie z README w wersji oddawanej. Docker Desktop / Compose, ustawienie
lokalnego hasła RabbitMQ w zmiennej środowiskowej, docker compose up -d --build,
seed i utworzenie lokalnego konta pracownika. Frontend: 127.0.0.1:5000,
API: 127.0.0.1:8000/docs. Nie umieszczać haseł w PDF.

## Podział pracy

Vitalii: backend, SQLite, walidacja, logika katalogu i zamówień, testy,
Docker, RabbitMQ i statystyki. Oleksii: frontend i integracja API.
[UZUPEŁNIĆ LINKI PR, RZECZYWISTY WKŁAD I WSPÓLNY ODBIÓR].

## Wykorzystanie AI

ChatGPT wspierał projektowanie, generowanie części kodu, refaktoryzację,
testy i dokumentację. Vitalii przeprowadzał uruchomienia lokalne, testy,
sprawdzenie Docker/RabbitMQ i commity. [UZUPEŁNIĆ RZECZYWISTY ZAKRES
WYKORZYSTANIA AI PRZEZ OLEKSIIA I WERYFIKACJĘ KOŃCOWĄ].

## Weryfikacja

24.12.2026: u Vitaliia 114 testów przeszło; uruchomiono sześć kontenerów.
Smoke RabbitMQ: jedna wiadomość w kolejce podczas zatrzymania konsumenta,
po wznowieniu +1 sprzedaż i 12 999 groszy w raporcie.
[UZUPEŁNIĆ WYNIK CI, WSPÓLNY TEST FRONTENDU, SHA I DATĘ ODBIORU].

## Ograniczenia

Projekt dydaktyczny, bez płatności online, pełnego RBAC i publicznej
rejestracji. Statystyki asynchroniczne obejmują zakończone zamówienia i wycenę,
nie księgowość ani gwarancję wysokiej dostępności.

**Uwaga:** to roboczy wzór, nie finalna karta PDF do Moodle.
