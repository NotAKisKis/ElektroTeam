# T14–T15: wspólny odbiór i wydanie

Status 24.12.2026: 114/114 pytest na komputerze Vitaliia,
Docker Compose (sześć kontenerów) i realny smoke RabbitMQ PASS.
Pozostałe kroki nie są jeszcze potwierdzone.

## 1. Backend (Vitalii)

- [x] Testy katalogu, rabatów, uprawnień, archiwum, zamówień i statystyk.
- [x] Docker Compose: kontenery uruchomione.
- [x] Rzeczywista kolejka: zatrzymany consumer, 1 wiadomość gotowa,
  po starcie +1 sprzedaż oraz +12999 groszy.
- [ ] Commit i push ostatniego pakietu.
- [ ] Sprawdzenie GitHub Actions na aktualnym SHA.
- [ ] Pull request do main, przegląd i uzgodnienie z Oleksiim.
- [ ] Uruchomienie z czystej kopii zgodnie z README.
- [ ] Sprawdzenie zachowania danych po docker compose down i ponownym up
  (bez -v).
- [ ] Powtórzenie scenariusza anulowania i zwrotu stanu.

## 2. Interfejs (Oleksii)

Wykonać zadania w docs/frontend-handoff.md z kontraktami API.
Weryfikacja wspólna:
- [ ] Katalog i ceny, rabat, brak stanu, archiwum/przywrócenie.
- [ ] Logowanie, odświeżenie sesji, wylogowanie i błędy 401/403.
- [ ] Koszyk, zakup gościa, zmiana cen/stanu, powtórzenie po błędzie sieci.
- [ ] Lista i szczegóły zamówień, dozwolone przejścia, anulowanie.
- [ ] Statystyki 200/zero, 503 i odświeżenie po zdarzeniu.
- [ ] PR Oleksiia i lista naprawionych błędów.

## 3. Zaliczenie Mykoły (80 pkt)

| Kryterium | Pkt | Dowód do sprawdzenia |
|---|---:|---|
| Zakres i analiza | 10 | Karta projektu Z1 i zgodność zakresu Z1–Z7 |
| Funkcjonalność | 24 | Działający scenariusz katalog → koszyk → zamówienie → admin |
| Jakość kodu | 16 | Moduły, przegląd PEP 8, brak zbędnych duplikatów |
| Testy | 10 | pytest i zielony CI |
| Współpraca | 8 | Commity oraz PR obu osób |
| Dokumentacja | 6 | README, instrukcja, autorzy |
| Prezentacja i demo | 6 | Wspólny pokaz działającego wydania |

Nie szacujemy oceny bez sprawdzenia wszystkich kryteriów i etapów Z1–Z7.

## 4. Zaliczenie Arkadiusza

Scenariusz: pokaż architekturę, bazę sklepu i niezależną bazę statystyk,
API i interfejs EventPublisher (Protocol), zatrzymaj consumer,
zakończ zamówienie, pokaż kolejkę, uruchom consumer, pokaż wzrost raportu.
Wyjaśnij różnicę między potwierdzeniem publikacji i ACK konsumenta,
outbox i idempotencję. Nie przedstawiaj rozwiązania jako gwarancji exactly-once.

## 5. Wydanie (dopiero po wspólnym odbiorze)

- [ ] Uzgodnić ostateczny zakres, sprawdzić Z1–Z7.
- [ ] Zmergować zaakceptowane PR do main.
- [ ] Potwierdzić zielony CI i uruchomienie z konkretnego SHA.
- [ ] Wypełnić kartę oddania rzeczywistym wkładem, linkiem i informacją o AI.
- [ ] Utworzyć tag/release po akceptacji zespołu (np. v1.0.0).
- [ ] Wygenerować finalny PDF Karta oddania i sprawdzić linki.
- [ ] Złożyć jedno zgłoszenie zespołu w Moodle najpóźniej dzień przed spotkaniem 8.

Przykładowe polecenia po odbiorze, nie teraz:
```powershell
git switch main
git pull --ff-only
git status --short --branch
git log -1 --oneline
git tag -a v1.0.0 -m "University project release"
git push origin v1.0.0
```
