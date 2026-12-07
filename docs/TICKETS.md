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
- [x] **T10 Analiza prawdziwego nagrania**: telefon zamiast nagrania ekranu, a numery gier na ekranie
  dały drugą rundę wywiadu i tryb kamery.

## Tryb kamery (nagranie telefonem)
- [x] **K1 Profil automatu**: klatka wzorcowa, homografia, środki 135 komórek i 9 numerów (z uśrednienia klatek).
- [x] **K2 Dopasowanie klatek** (SIFT + RANSAC) z okresowym odświeżaniem.
- [x] **K3 Wykrywanie stron** i uśrednianie klatek strony.
- [x] **K4 Model figur**: grupowanie, ręczne nazwanie grup, klasyfikator; legenda kodów.
- [x] **K5 Odczyt numerów**: prostowanie kursywy, wzorce cyfr, samouczenie z ciągłości.
- [x] **K6 Dekodowanie sekwencji** (Viterbi) z naprawą źle odczytanych bloków.
- [x] **K7 Indeks gier + wyszukiwanie rankingowe**, CLI `cam-index`, `cam-search`, `cam-game`, `legend`.
- [x] **K8 Testy**: jednostkowe + regresja na 3 prawdziwych stronach (`tests/data/hotfun`).
- [x] **K12 Wiele plików w jednej bazie** (cały zbiór ~500 tys. gier w osobnych filmach), scalanie wspólnych gier.
- [x] **K13 Numery 5- i 6-cyfrowe** (kara za "tusz" poza oknem tekstu przeciw zgubieniu cyfry).
- [x] **K14 Robak**: symbol `R` (wcześniej roboczo `7`).
- [x] **K15 Dwie maszyny** (zielona, czerwona): osobne profile i bazy, wybór na starcie / z nazwy pliku.
- [x] **K16 Profil czerwonej maszyny**: wzorzec, geometria z uśrednienia, model figur (prześwietlenia), model cyfr 1–6 cyfr.
- [x] **K17 Odporność**: obrót z metadanych telefonu, awaryjne dopasowanie stron, odrzucanie wysp i zbyt małego ekranu.
- [x] **K18 Blazing Hot**: profil HD, własne figury, skalowane śledzenie z wyrównaniem jasności,
  model figur zależny od rzędu (prześwietlenie), kontrola wzrokowa na niewidzianych stronach.
- [x] **K19 Czerwona 250–500 tys.**: drugie ujęcie (dodatkowy wzorzec), nowa sieć figur (MLP w numpy)
  na ręcznie oczyszczonych etykietach, strażnik listka (cytryna vs pomarańcza), dekodowanie niezależne od
  kierunku, zakres z nazwy pliku, wspólna pula procesów dla wielu plików, test spójności obserwacji.
- [x] **K20 Weryfikacja ekranu i luki**: ocena treści dopasowania (zły wzorzec ujęcia), wybór wzorca wg liczby punktów,
  `cam-luki` (każda klatka w lukach), naprawa bloków z pomyloną cyfrą między sąsiadami, `cam-ciag` (ciąg układów).
- [x] **K21 Budowa bębnów**: taśmy bębnów z danych, poprawianie/uzupełnianie figur, odrzucanie złych stron, `cam-popraw`.
- [ ] **K9 Pozostałe filmy**: przesłanie i indeks. Sprawdzić, czy profil pasuje (kadr/rozdzielczość).
- [ ] **K10 Komórki pod strzałkami `<` `>`**: osobny model dla 2 stale zasłoniętych pozycji.
- [ ] **K11 Narzędzie do nauki nowego profilu** (inny automat lub kadr) jako polecenie CLI.
