# SPEC — Hot Fun Finder

> **Aktualizacja po obejrzeniu nagrania „150-200 zielona.mp4”.** Prawdziwy materiał to **film
> telefonem** (540×960, 59,94 kl/s, z ręki) z **przewijania historii gier**. Na każdej stronie
> jest 9 układów i **numer gry pod każdym układem** (N…N+8), a strony zmieniają się co ~0,3 s.
> Trzy założenia z pierwszego wywiadu okazały się nieaktualne. Nowe decyzje (druga runda):
>
> | Temat | Decyzja |
> |---|---|
> | Lokalizacja | **numer gry spod układu** + czas w wideo (+ numer klatki) |
> | Zapytanie | **15 kodów figur wpisanych tekstem** (np. `S2PZZ 2PR13 A3WPP`) |
> | Wyniki | **ranking podobieństwa**: 15/15, potem 1, 2, 3 niezgodne figury |
> | Materiał 20 GB | jeden długi film, nagrany tak samo |
>
> Architektura trybu kamery (`hotfun/cam`):
> 1. **Profil automatu** (`profiles/zielona`): klatka wzorcowa, 4 narożniki siatki, a stąd
>    homografia do płótna kanonicznego 1020×728. Na płótnie są wyznaczone środki 135 komórek
>    i 9 numerów (z uśrednienia ~370 klatek), a do tego modele figur i cyfr.
> 2. **Dopasowanie** każdej klatki do wzorca: SIFT + RANSAC, maska płaszczyzny ekranu.
> 3. **Strony:** próbkowanie 15 kl/s i tani podpis 135 komórek. Zmiana strony to mediana różnicy
>    > 0,05 (w obrębie strony ~0,01, przy zmianie 0,1–0,27). Dopasowanie jest odświeżane co ~0,6 s,
>    a klatki strony są uśredniane w jednym dopasowaniu.
> 4. **Figury:** cechy (Lab 10×10 + histogram odcieni + jasności) i wiele centroidów na klasę
>    (12 klas + śmieci: odblask/strzałka). Model powstał z 48 grup k-średnich nazwanych ręcznie.
> 5. **Cyfry:** białość znormalizowana do tła, prostowanie kursywy (0,22), stała szerokość tekstu
>    89 px, 6 pól z przesunięciem ±1 px i wzorce k-średnich na cyfrę. Model uczony samodzielnie:
>    na start 8 ręcznie odczytanych stron, potem etykiety z dekodowania z wymuszoną ciągłością.
> 6. **Numery stron:** Viterbi po całej sekwencji. Przejścia: +9 = 0, 0 = 1, {18, 27, −9} = 2,5,
>    inny skok = 30. Kandydaci: odczyt + kontynuacja hipotez poprzedniej strony.
> 7. **Gry:** numer = N + pozycja. Powtórzone obserwacje są scalane głosowaniem ważonym pewnością.
>    SQLite: `pages`, `games(game, codes, conf, t_start, frame, ...)`.
> 8. **Wyszukiwanie:** wektorowe porównanie z wszystkimi grami. Sortowanie: najpierw najmniej
>    niezgodnych, potem najwięcej zgodnych; `?` nie liczy się jako niezgodność.
>
> **Dwie maszyny (30.11):** `zielona` i `czerwona` mają te same figury, ale osobną numerację gier,
> więc mają osobne profile (`profiles/<maszyna>`: wzorzec, geometria, modele figur i cyfr) oraz osobne bazy
> (`gry_<maszyna>.db`, z zapisaną maszyną). Maszyna pochodzi z `--maszyna`, z nazwy pliku albo z pytania na starcie.
> Zabezpieczenia jakości: obrót z metadanych telefonu; dla rozmytej klatki SIFT próbuje innych klatek strony,
> a ostatecznie (tylko do 1 s po pewnym SIFT i przy stałej skali) bierze dopasowanie ze śledzenia; strony
> z ekranem < 55% wielkości wzorca są pomijane; krótkie "wyspy" (1–2 strony) z numerem odbiegającym o > 100
> od obu sąsiednich ciągów są odrzucane.
>
> **Blazing Hot (1.12):** trzecia maszyna z innym zestawem figur (W C P S A K G 7). Profil może
> zdefiniować własne figury (`symbols` w profile.json). Model figur i baza zapisują swoje kody.
> Nagranie HD (1080×1920, 27 Mb/s): dopasowanie i śledzenie liczone w skali 0,5 (`align_scale`),
> a figury wycinane z pełnej rozdzielczości. Śledzenie używa klatek o wyrównanej jasności (ekran
> migocze ok. 20% między klatkami). Analizowana jest każda klatka (30/s), bo przy szybkim przewijaniu
> strona trwa ~4 klatki. Kluczowa trudność: dolny rząd ekranu jest prześwietlony, przez co pomarańcza
> wygląda na żółtą, a cytryna na białą. Kolor zależy od rzędu, więc model figur dostaje informację
> o rzędzie układów (`row_weight`), a rozróżnienie opiera się na kształcie (cytryna owalna, pomarańcza
> okrągła z listkiem). Niepewne komórki (pewność < 0,15, `min_symbol_conf`) są oznaczane `?`.
>
> **Czerwona 250–500 tys. (6.12):** filmy od tyłu, z cofaniem i przewijaniem, ujęcie z dołu i słabsza jakość.
> Zmiany:
> - profil ma kilka wzorców ujęcia;
> - model figur czerwonej maszyny to sieć (wejście: kolor 10×10 Lab, histogramy odcieni i jasności,
>   mapa zieleni 8×8, histogram gradientów 4×4×9 -> 192 ReLU -> softmax);
> - etykiety są oczyszczone na drobnych podgrupach, a pewność to prawdopodobieństwo (próg 0,9);
> - cytryna z zielenią (listek = pomarańcza) -> `?`;
> - przejścia Viterbiego liczą |Δ| (−9 i +9 są równie naturalne);
> - kandydaci ograniczeni zakresem z nazwy pliku;
> - jakość mierzy test spójności: ta sama gra obserwowana na różnych stronach i w różnych filmach.
>
> Artykuł o równaniach sztywnych (stiff ODE, solve_ivp: RK45/BDF/Radau, rtol/atol) dotyczy całkowania
> równań różniczkowych. W tym programie nie ma równania różniczkowego do całkowania, więc żaden parametr
> z artykułu nie ma tu odpowiednika. Precyzję zapewniają: sieć figur, próg pewności, głosowanie obserwacji,
> dekodowanie sekwencji i zakres z nazwy pliku.
>
> Poniżej: pierwotna specyfikacja trybu nagrania ekranu (nadal dostępny w programie).

## Problem
Mamy nagranie ekranu gry **Hot Fun** (plik wideo > 20 GB). Na każdej scenie widać
**9 układów** ułożonych w siatkę **3×3**. Każdy układ to bęben **5 kolumn × 3 wiersze**
= 15 figur. Użytkownik chce wkleić **zrzut jednego układu** i dostać listę miejsc w
wideo, gdzie pojawił się **identyczny** układ (15/15 figur).

## Decyzje (z wywiadu „grill-me”)
| Temat | Decyzja |
|---|---|
| Pozycja wyniku | czas `HH:MM:SS.mmm` + numer klatki + numer sceny + numer układu (1–9) |
| Zapytanie | wklejony zrzut układu 5×3 (wycinek z tej samej gry) |
| Trafienie | dokładnie 15/15 w jednym z 9 układów; opcjonalnie „prawie trafienia” (np. 14/15) |
| Źródło | nagranie ekranu: siatka zawsze w tym samym miejscu |
| Animacje | brak: po zatrzymaniu bębnów obraz stoi |
| Sprzęt | Windows, CPU wielordzeniowy, bez GPU |

## Architektura: „zindeksuj raz, szukaj w milisekundach”
Skan 20 GB trwa długo (dekodowanie), więc dzielimy pracę na dwie fazy:

1. **`calibrate`**: na zrzucie pełnej klatki użytkownik wskazuje 9 prostokątów układów
   (albo podaje prostokąt całej siatki i odstępy). Wynik: `config.json` i podgląd z
   naniesioną siatką.
2. **`index`** (raz na wideo):
   - `ffmpeg` dekoduje wideo, próbkuje N klatek/s (domyślnie 5), wycina tylko obszar siatki
     i przesyła surowe klatki do Pythona. Wideo jest dzielone na odcinki czasowe
     przetwarzane równolegle (osobny proces i `ffmpeg` na rdzeń).
   - **Detektor stabilności**: scena jest „zatrzymana”, gdy wszystkie 9 układów prawie
     się nie zmienia przez ≥ `min_stable` kolejnych próbek. Jeden okres stabilności
     daje jeden rekord sceny (początek i koniec).
   - **Rozpoznawanie figur bez etykiet**: każda komórka 5×3 trafia do małego wektora
     cech (16×16 BGR, środek komórki). Słownik figur (*codebook*) buduje się online:
     najbliższy prototyp poniżej progu daje istniejące ID, a w przeciwnym razie powstaje
     nowa figura. Użytkownik nie musi niczego etykietować; obrazki prototypów można
     wyeksportować do podglądu.
   - Słowniki z równoległych procesów są scalane do jednego globalnego, a ID mapowane.
   - Kolejne sceny o identycznych 135 figurach są scalane (kursor, odcinki na granicy).
   - Wynik trafia do SQLite: `scenes`, `layouts(code)` z indeksem na `code` oraz `symbols`.
3. **`search`**: zrzut układu → automatyczne dopasowanie przycięcia (tolerancja
   na niedokładne wycięcie) → 15 ID figur → zapytanie `WHERE code = ?`. Prawie trafienia
   liczy wektorowo numpy.

## Interfejs CLI
```
python -m hotfun calibrate --image klatka.png --out config.json
python -m hotfun calibrate --video gra.mp4 --at 00:12:30 --out config.json
python -m hotfun index gra.mp4 --config config.json --db gra.db --workers 8
python -m hotfun symbols --db gra.db --out symbole/
python -m hotfun search --db gra.db --query uklad.png [--near 14] [--csv wyniki.csv]
python -m hotfun search --db gra.db --frame klatka.png --layout 5
```

## Wymagania niefunkcjonalne
- Python ≥ 3.10, `numpy`, `opencv-python`, `ffmpeg` (z PATH albo z pakietu `imageio-ffmpeg`).
- Pamięć stała niezależnie od rozmiaru pliku (strumieniowanie, bez wczytywania całości).
- Indeks dla ~6 h wideo zajmuje pojedyncze MB; wyszukiwanie trwa < 1 s.
- Indeksowanie można powtórzyć dla innych progów bez zmiany kodu (wszystko w `config.json`).

## Poza zakresem (na razie)
- OCR numeru rundy z ekranu.
- Zdjęcia ekranu telefonem (perspektywa).
- Nazywanie figur (opcjonalne etykiety można dodać później).

## Ryzyka i ich obsługa
| Ryzyko | Obsługa |
|---|---|
| Kompresja wideo zmienia piksele | próg odległości w codebooku i uśrednianie 16×16 |
| Bęben „prawie” stoi przy hamowaniu | `min_stable` próbek i próg zmian |
| Zrzut zapytania przycięty niedokładnie | przeszukiwanie marginesów przycięcia z minimalizacją odległości |
| Dwie różne figury bardzo podobne | `symbols` eksportuje prototypy do kontroli, próg w configu |
