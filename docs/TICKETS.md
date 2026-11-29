# Tickety (pionowe plasterki, w kolejności)

Każdy ticket ma najpierw test (TDD: red, green, refactor). Testy działają na
**syntetycznym wideo** generowanym w `tests/synth.py` (9 układów 3×3, spiny, stopy).

- [x] **T1 Geometria siatki**: z `config.json` (9 prostokątów lub siatka + odstępy)
  wylicz 135 prostokątów komórek. *Akceptacja:* dla siatki 3×3 bez odstępów
  komórki pokrywają obszar bez nakładania.
- [x] **T2 Cechy komórki**: wycięcie środka komórki → wektor 16×16×3 float32.
  *Akceptacja:* ta sama figura po kompresji JPEG ma odległość < próg, a różne figury > próg.
- [x] **T3 Codebook online + scalanie**: przypisywanie ID, tworzenie nowych figur,
  scalanie słowników z kilku procesów z mapowaniem ID.
- [x] **T4 Detektor stabilności**: strumień próbek → zdarzenia „scena stoi od t1 do t2”.
  *Akceptacja:* syntetyczny strumień z 3 stopami daje dokładnie 3 sceny z poprawnymi czasami.
- [x] **T5 Czytnik wideo (ffmpeg)**: strumieniowanie wycinka siatki z próbkowaniem i
  odcinkami `-ss/-t`; czasy próbek.
- [x] **T6 Magazyn SQLite**: zapis scen i układów, wyszukiwanie dokładne i przybliżone.
- [x] **T7 Indekser równoległy**: odcinki → procesy → scalanie słowników i scen.
  *Akceptacja (E2E):* syntetyczne wideo z zaplanowanym układem zwraca poprawny czas i nr układu.
- [x] **T8 Zapytanie ze zrzutu**: auto-dopasowanie przycięcia, 15 ID, wynik.
  *Akceptacja:* zrzut z marginesem lub obcięciem kilku pikseli nadal trafia.
- [x] **T9 CLI + kalibracja**: `calibrate`, `index`, `symbols`, `search`, podgląd siatki.
- [ ] **T10 Strojenie na prawdziwym nagraniu**: potrzebne zrzuty i 1–2 min klipu od użytkownika.
