# SPEC — Hot Fun Finder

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
