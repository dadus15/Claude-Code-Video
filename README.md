# Hot Fun Finder

Program w Pythonie, który przegląda nagranie automatu **Hot Fun** i znajduje, **w której grze**
(numer pod układem, np. `155426`) oraz **w którym miejscu wideo** wystąpił wskazany układ 5×3.

- Nagranie: **film telefonem** z przewijania historii gier. Na każdej stronie jest 9 układów
  (3×3), a pod każdym widać numer gry. Kolejne strony mają numery większe o 9.
- Zapytanie: **15 kodów figur** (3 wiersze po 5), np. `S2PZZ 2PR13 A3WPP`.
- Wynik: **ranking** gier, od identycznych (15/15) do różniących się 1–3 figurami, z numerem gry,
  czasem w wideo i numerem klatki.

Specyfikacja: [docs/SPEC.md](docs/SPEC.md), plan prac: [docs/TICKETS.md](docs/TICKETS.md).

## Szybki start (nagranie telefonem)
Program obsługuje **trzy maszyny**:
- `zielona`: Hot Fun, napis „Play to Win”,
- `czerwona`: Hot Fun, panel „FINDER”,
- `blazing`: gra **Blazing Hot**, obudowa „ENERGY”, **inne figury** (patrz niżej).

**Każda maszyna ma własną numerację gier**, więc ma też **własną bazę**: `gry_zielona.db`, `gry_czerwona.db`
i `gry_blazing.db`.

Maszynę program rozpoznaje z nazwy pliku (np. `200-300 zielona.mp4`). Można ją też podać opcją
`--maszyna`, a gdy się nie da, program **zapyta o nią na starcie**.
```
py -m pip install -r requirements.txt
py -m hotfun cam-index "150-200 zielona.mp4" "200-300 zielona.mp4"
py -m hotfun cam-index "1-125000 czerwona.mp4"
py -m hotfun cam-pliki --maszyna zielona
py -m hotfun cam-search --maszyna czerwona --uklad "S2PZZ 2PR13 A3WPP"
```
- Kolejny film dopisujesz tym samym poleceniem: trafi do bazy swojej maszyny.
- Ponowne zindeksowanie tego samego pliku zastępuje jego dane. `--nowa` zaczyna bazę od zera.
- Baza pamięta swoją maszynę: filmu z maszyny czerwonej nie da się przez pomyłkę dopisać do bazy zielonej.
- Ta sama gra widziana w kilku plikach tej samej maszyny jest scalana, czyli figury łączone głosowaniem.
- Numery gier mogą mieć od 1 do 6 cyfr.
- **Robak tylko na 3. bębnie** (maszyna czerwona, weryfikacja ręczna: na 50 159 robaków w bazie 63 poza 3. kolumną,
  wszystkie błędne): poza 3. kolumną program nie może rozpoznać robaka (`symbol_columns` w profilu).
- **Kilka plików naraz = jedna wspólna pula procesów.** `cam-index a.mp4 b.mp4 c.mp4` dzieli wszystkie
  pliki na odcinki liczone razem, więc procesor jest w pełni zajęty także na granicach plików.
  Gotowy plik jest od razu zapisywany do bazy, a pula liczy dalej.
- **Zakres numerów z nazwy pliku** (`--zakres auto`, domyślnie): `400-250 czerwona.mp4` oznacza gry
  250000–400000, a `1-125000 czerwona.mp4` gry 1–125000 (z zapasem 2%). Numer spoza zakresu jest odrzucany jako
  błąd odczytu. Własny zakres: `--zakres 250000-400000`, wyłączenie: `--zakres brak`.
- **Naprawa numeracji na podstawie figur:** blok stron z błędnie odczytaną cyfrą (np. 2→3) „nakłada się”
  na prawdziwe gry z innego miejsca nagrania, ale jego figury im przeczą. Program to wykrywa, przesuwa blok tak,
  żeby zgadzał się z sąsiednimi stronami i treścią, a gdy to niemożliwe, odrzuca blok. Zmiany wypisuje w trakcie.
- **Nagrania od tyłu, cofanie i przewijanie w przód** są obsługiwane: kierunek numeracji nie ma znaczenia,
  a gra widziana kilka razy jest scalana głosowaniem.
- **Masz już bazę `gry.db` z zielonej maszyny?** Zmień jej nazwę na `gry_zielona.db`.

### Bazy na kilku komputerach
- **Przeniesienie:** skopiuj pliki `gry_zielona.db` i `gry_czerwona.db` do folderu programu na drugim
  komputerze. Wyszukiwanie działa od razu.
- **Dalsza analiza na drugim komputerze:** `cam-index "125000-250000 czerwona.mp4"` dopisuje nowy zakres
  do skopiowanej bazy, a dotychczasowe gry zostają.
- **Analiza na dwóch komputerach naraz:** każdy komputer indeksuje swoje filmy. Potem jedną bazę dołączasz do drugiej:
  ```
  py -m hotfun cam-polacz gry_czerwona_z_pc2.db --maszyna czerwona
  ```
  Gry widziane na obu komputerach są scalane. Baz różnych maszyn nie da się połączyć.
- Podgląd gry (`cam-game`) z bazy z innego komputera wymaga wskazania filmu: `--video "plik.mp4"`.
- W trakcie indeksowania widać **bieżący status**: linię odświeżaną co pół sekundy oraz trwały wpis co 10%:
  ```
    Start: 16 odcinków na 4 procesach (pierwszy wynik pojawi się po kilku sekundach).
     10%  po 1:02: przeanalizowano 3:12 nagrania, stron 571, numery gier 149392–154507
     20%  po 2:01: przeanalizowano 6:23 nagrania, stron 1140, numery gier 149392–159650
    6:51/31:54 [####----------------]  21.5% | stron 1219 | gier ~10971 | nr 149392–160400 | tempo 3.2x | zostało ~7:50
  ```
  Tempo 3.2x oznacza, że program analizuje nagranie 3,2 raza szybciej, niż trwa jego odtwarzanie.
- Podgląd znalezionej gry zapisuje `cam-game` (patrz niżej).
- Ponowne zindeksowanie tego samego pliku zastępuje jego dane. `--nowa` zaczyna bazę od zera.
- Ta sama gra widziana w kilku plikach jest scalana, czyli figury z obu obserwacji są łączone głosowaniem.
- Obsługiwane są numery 5- i 6-cyfrowe, także przejście 99999 → 100000 na jednej stronie.
Przykładowy wynik:
```
Szukany układ:
      S 2 P Z Z
      2 P R 1 3
      A 3 W P P

Identycznych (0 niezgodnych figur): 1.  Wyników w rankingu: 1 (do 3 niezgodnych).
  nr gry zgodne niezgodne nieczyt.  czas w wideo   klatka  układ (rozpoznany)  plik
  155426   15/15         0        0  00:05:01.867    18094  S2PZZ 2PR13 A3WPP  150-200 zielona.mp4
```
**Ocena trafień.** Przy każdym wyniku program podaje, czym jest różnica:
- `[identyczny]`: wszystkie 15 figur się zgadza;
- `[INNA GRA: inna pozycja bębna 4]`: różnica obejmuje całą kolumnę, a odczytana kolumna jest poprawną pozycją taśmy
  bębna. To inna gra, nie błąd odczytu (błąd odczytu dałby kolumnę niemożliwą na bębnie);
- `[możliwy błąd odczytu (bęben 3)]`: odczytana kolumna nie może wystąpić na bębnie, więc warto obejrzać grę (`cam-game`).
Gdy kolumna WPISANEGO układu jest niemożliwa na bębnie, program ostrzega, że to pomyłka przy przepisywaniu.

**Wyszukiwanie ciągu kolejnych układów** (`cam-ciag`) jest najpewniejsze przy słabych kadrach: nawet gdy jeden układ
jest nieczytelny, ciąg 2–6 kolejnych układów jest jednoznaczny. Układy podajesz w kolejności, a każdy następny ma
numer o 1 wyższy:
```
py -m hotfun cam-ciag --maszyna czerwona --uklad "2WWW3 A1CZP ZC3JC" --uklad "3CCZS C2ZJC ASWWJ" --uklad "2SADZ AACAP ZZSWW"
```
Można też podać plik tekstowy z jednym układem w linii (`--plik ciag.txt`), a numery malejące wybrać opcją
`--kierunek malejaco` lub `oba`. Wyszukiwanie pojedynczego układu (`cam-search`) i ciągu pokazuje **wszystkie**
pasujące wyniki (opcja `--limit N` je ogranicza).

Podgląd znalezionej gry, czyli zapis klatki z zaznaczonym układem i rozpoznanymi kodami:
```
py -m hotfun cam-game --maszyna zielona --game 155426 --out gra.png
```

### Gotowa baza maszyny czerwonej
[bazy/gry_czerwona.zip](bazy/gry_czerwona.zip): **498 342 gry** ze wszystkich 6 filmów (1-125000, 125-250, 400-250,
460-400, 465-460, 500-465), czyli **99,67%** numerów 1–500 000 (brakuje 1 658 gier w 182 małych lukach po 9–18 gier).
Rozpakuj `gry_czerwona.db` do folderu programu. Wyszukiwanie działa od razu, bez indeksowania. Gdy filmy leżą w folderze
programu, `cam-game` sam zapisze podgląd gry.

Jakość:
- **budowa bębnów**: każdy bęben ma stałą taśmę ok. 30 figur, więc w kolumnie układu (góra–środek–dół) może wystąpić
  tylko ok. 30 trójek. Taśmy wyznaczone z danych są identyczne dla maszyny czerwonej i zielonej (zamknięte cykle).
  Kolumna niezgodna z bębnem jest poprawiana (jedna zmiana najmniej pewnego pola) albo oznaczana `?`; pola `?` są
  uzupełniane, gdy pasuje tylko jedna trójka; strony z >= 30% złych kolumn są pomijane. Gier z kolumną niemożliwą:
  przed 20%, po 2%. Gier bez żadnego `?`: 81,6% (wcześniej 56,5%), średnio 0,36 `?` na grę;
- rozbieżność figur między dwiema obserwacjami tej samej gry: 1,0% komórek (głównie cytryna/pomarańcza),
- test na ślepo na 25 trudnych układach 250–500 tys.: właściwa gra na 1. miejscu 25/25,
- naprawa numeracji przesuwa bloki stron z pomyloną cyfrą (np. 268400→258400, 296924→256924), gdy mieszczą się
  dokładnie między sąsiednimi blokami.

Polecenia jakości (dla własnych baz):
```
py -m hotfun cam-luki "400-250 czerwona.mp4" --maszyna czerwona     # luki w numeracji: analiza KAŻDEJ klatki fragmentu
py -m hotfun cam-popraw --maszyna czerwona                          # poprawa figur według budowy bębnów
```
`cam-luki` przyjmuje stronę tylko wtedy, gdy jej własne numery pasują do luki, a gry wspólne z bazą mają zgodne figury.

### Kody figur — Blazing Hot (`--maszyna blazing`)
| Kod | Figura | Kod | Figura |
|---|---|---|---|
| `W` | wiśnie | `A` | arbuz (przekrój: czerwony środek, skórka) |
| `C` | cytryna (owalna, bez listka) | `K` | winogrona (kiść) |
| `P` | pomarańcza (okrągła, z listkiem) | `G` | gwiazda |
| `S` | śliwka (gładki niebieski owal) | `7` | siódemka |

Obrazki: [profiles/blazing/legenda.png](profiles/blazing/legenda.png), z przykładami z górnego, środkowego i dolnego rzędu.
**Uwaga:** w dolnym rzędzie ekran jest prześwietlony. Pomarańcza wygląda tam na **żółtą**, ale ma zielony listek,
a cytryna jest prawie **biała**. Program rozróżnia je po kształcie i listku, a nie po samym kolorze.

### Kody figur — Hot Fun (zielona, czerwona)
| Kod | Figura | Kod | Figura |
|---|---|---|---|
| `W` | wiśnie | `D` | dzwonek |
| `C` | cytryna | `1` | BAR (niebieski) |
| `P` | pomarańcza | `2` | BAR BAR (czerwony) |
| `S` | śliwka | `3` | BAR BAR BAR (zielony) |
| `A` | arbuz | `J` | joker (kolorowy) |
| `Z` | zielony owoc | `R` | robak (czerwony w złotej obwódce) |

Obrazki figur: [profiles/zielona/legenda.png](profiles/zielona/legenda.png). `?` w zapytaniu oznacza dowolną figurę.
Odstępy, `/` i wielkość liter w zapytaniu nie mają znaczenia.

### Jak działa tryb kamery
1. **Prostowanie obrazu:** ruch kamery jest śledzony w każdej klatce (optical flow na stałych
   elementach ekranu: ramki, strzałki, napisy). Każda strona dostaje pełne, precyzyjne dopasowanie
   SIFT + MAGSAC do klatki wzorcowej z profilu (`profiles/zielona`). Śledzenie dostarcza punkt startowy:
   SIFT liczy tylko obszar ekranu i odrzuca pary niezgodne z przewidywaniem. Wynik to widok ekranu
   „z przodu”, niezależny od ruchu ręki i przybliżenia.
2. **Strony:** program analizuje 15 klatek/s, wykrywa przełączenie strony historii i uśrednia
   klatki każdej strony, co zmniejsza szum i rozmycie.
3. **Figury:** 135 komórek jest rozpoznawanych modelem nauczonym na tym nagraniu. Komórki
   pod odblaskiem lampy lub strzałkami `<` `>` dostają `?`, czyli „nieczytelne”.
4. **Numery gier:** 9 numerów na stronie to N…N+8, a kolejna strona to zwykle N+9. Numery całego
   nagrania są dekodowane naraz (algorytm Viterbiego), więc pojedyncza źle odczytana cyfra nie
   psuje wyniku.
5. **Indeks** (SQLite) przechowuje każdą grę: numer, 15 figur, czas i klatkę. Gry widziane
   kilka razy są scalane głosowaniem. Wyszukiwanie trwa poniżej sekundy.

### Jakość i wydajność na nagraniu „150-200 zielona” (32 min, 540×960)
- Zindeksowano **50 697 gier** (numery 149392–200088, **pokrycie 100%** zakresu).
- Numery gier: między kolejnymi stronami występują wyłącznie kroki +9 (następna strona), 0, −9, +18 i +27,
  bez błędnych skoków. Wszystkie ręcznie sprawdzone strony są poprawne.
- Figury: sprawdzone wzrokowo układy zgadzają się 15/15. Nieczytelne są głównie komórki
  pod odblaskiem i strzałkami (`?` nie liczy się jako niezgodność).
- 73% gier nie ma żadnej nieczytelnej figury, a 86% ma co najwyżej jedną.
- Czas: **ok. 6 min na 4 rdzeniach** dla 32 min nagrania (pierwsza wersja: 11 min).
- Program wykorzystuje cały procesor (zmierzone 91–96% zajętości). Uruchamia 1,5 procesu na każdy
  wątek CPU, w granicach wolnej pamięci RAM (~250 MB na proces), i nadaje im w Windows priorytet
  „powyżej normalnego”. Klatki są dekodowane z wyprzedzeniem, równolegle do obliczeń.
  Liczbę procesów można ustawić ręcznie opcją `--workers N`.
  Filmy w wyższej rozdzielczości są automatycznie skalowane do rozdzielczości profilu.

---

# Tryb nagrania ekranu (screen capture)
Starszy tryb, dla nagrań przechwyconych bezpośrednio z ekranu (bez telefonu), z zapytaniem
w formie zrzutu układu.

## Jak to działa (w skrócie)
1. **Kalibracja** (raz): wskazujesz, gdzie na ekranie leży siatka 9 układów.
2. **Indeksowanie** (raz na plik): ffmpeg strumieniowo dekoduje wideo (pamięć stała), 5×/s
   sprawdza, czy bębny stoją, i dla każdej zatrzymanej sceny rozpoznaje 135 figur. Figury są
   grupowane automatycznie, bez ręcznego etykietowania. Wynik trafia do małego pliku `.db` (SQLite).
3. **Wyszukiwanie** (dowolnie wiele razy, < 1 s): zrzut układu zamienia się na 15 ID figur,
   które są szukane w indeksie.

Numeracja układów na scenie:
```
1 2 3
4 5 6
7 8 9
```

## Instalacja (Windows)
1. Zainstaluj Pythona 3.10+ z python.org (zaznacz „Add python.exe to PATH”).
2. W folderze projektu:
   ```
   py -m pip install -r requirements.txt
   ```
   Pakiet `imageio-ffmpeg` dostarcza ffmpeg, więc osobna instalacja nie jest potrzebna.
   Jeśli ffmpeg jest w PATH, zostanie użyty ten systemowy.

## Użycie

### 1. Kalibracja siatki
Pobierz klatkę z wideo w chwili, gdy bębny stoją, i zaznacz myszą dwa prostokąty:
**całą siatkę 9 układów**, a potem **sam układ nr 1** (lewy górny).
```
py -m hotfun calibrate --video D:\nagrania\hotfun.mp4 --at 00:10:00 --save-frame klatka.png --out config.json
```
Albo bez myszy, podając piksele (siatka x,y,szer,wys i rozmiar jednego układu):
```
py -m hotfun calibrate --image klatka.png --grid 140,60,1640,960 --layout-size 520,300 --out config.json
```
Otwórz `config.preview.png` i sprawdź dwie rzeczy: **zielone ramki** mają leżeć dokładnie na
9 układach, a **czerwone ramki** mają obejmować środek każdej figury.

### 2. Indeksowanie wideo (raz)
```
py -m hotfun index D:\nagrania\hotfun.mp4 --config config.json --db hotfun.db
```
Program pokazuje postęp i szacowany czas do końca. Domyślnie używa (liczba rdzeni − 1) procesów,
co można zmienić opcją `--workers 8`.

Kontrola jakości, czyli obrazki wszystkich rozpoznanych figur (każda figura gry powinna wystąpić raz):
```
py -m hotfun symbols --db hotfun.db --out figury
```

### 3. Wyszukiwanie układu
Ze zrzutu jednego układu (wycinek ekranu, np. z Narzędzia Wycinanie, Win+Shift+S):
```
py -m hotfun search --db hotfun.db --query moj_uklad.png
```
Przykładowy wynik:
```
Rozpoznany układ (ID figur, zobacz: python -m hotfun symbols):
     3   3   3   0   1
     7   2   2   4   5
     6   6   0   1   3

Trafień 15/15: 2
  scena układ     od (czas)     do (czas)  klatka od  klatka do zgodne
   1532     5  02:13:45.200  02:13:47.000     481512     481620   15/15
   4410     9  05:01:12.400  05:01:14.200    1084344    1084452   15/15
```
Inne warianty:
```
py -m hotfun search --db hotfun.db --query moj_uklad.png --near 14 --csv wyniki.csv
py -m hotfun search --db hotfun.db --frame pelny_zrzut.png --layout 5
py -m hotfun frame D:\nagrania\hotfun.mp4 --at 02:13:45.2 --out trafienie.png --config config.json
```
- `--near 14` pokazuje też układy różniące się jedną figurą.
- `--csv` zapisuje wyniki do pliku, który otwiera Excel (separator `;`).
- `--debug dbg.png` zapisuje obraz z zaznaczonymi komórkami zrzutu (przydatne, gdy rozpoznanie jest niepewne).
- `frame` zapisuje klatkę z danego czasu, żeby można było naocznie sprawdzić trafienie.

## Przygotowanie próbki do strojenia
Całego pliku nie trzeba nikomu wysyłać. Do strojenia wystarczy krótki fragment i kilka klatek:
```
py -m hotfun sample D:\nagrania\hotfun.mp4 --at 00:10:00 --duration 60 --out probka
```
Fragment jest kopiowany bez ponownego kodowania (trwa sekundy). W folderze `probka` powstaną
`probka.mp4` i `klatka_1..3.png`.

## Przesyłanie dużego pliku / zmniejszanie
Do analizy nie trzeba niczego kompresować: program czyta duże pliki bezpośrednio. Zmniejszenie
przydaje się tylko do przesłania lub przechowania pliku. Program i tak analizuje obraz
w rozdzielczości 540×960, więc zmniejszenie do niej niczego nie pogarsza:
```
py -m hotfun shrink "D:\nagrania\hotfun.mp4"
```
Domyślnie: krótszy bok 540 px (1080×1920 → 540×960), ta sama liczba klatek/s, bez dźwięku, H.264 CRF 22.
**Nie zmniejszaj liczby klatek poniżej 25/s:** strony historii bywają widoczne tylko ~0,2 s.

Ustawienia HandBrake dające ten sam efekt: Dimensions 540×960 (Anamorphic: None, Cropping: None),
Filters wyłączone, Video: H.264 (x264), Framerate „Same as source” + Constant Framerate,
Constant Quality RF 22, Audio: brak ścieżek.

Podział bez utraty jakości na części ~7 GB:
```
py -m hotfun split "D:\nagrania\hotfun.mp4" --size-gb 7 --out czesci
```

## Wydajność (zmierzona)
- Nagranie 1080p, 60 kl/s, 8 Mb/s, 4 rdzenie CPU: **~10× szybciej niż czas rzeczywisty**.
  20 GB przy 8 Mb/s to ~5,5 h wideo, czyli **ok. 30 min** na 4 rdzeniach; na 8–16 rdzeniach proporcjonalnie krócej.
- Ograniczeniem jest samo dekodowanie wideo (ffmpeg); logika w Pythonie to niewielka część czasu.
- Indeks kilku godzin nagrania zajmuje pojedyncze MB, a wyszukiwanie trwa poniżej sekundy.

## Strojenie (`config.json`)
| Parametr | Domyślnie | Kiedy zmieniać |
|---|---|---|
| `sample_fps` | 5 | bębny stoją krócej niż ~0,5 s (tryb turbo), wtedy 10 |
| `min_stable` | 2 | ile kolejnych nieruchomych próbek tworzy scenę |
| `stable_threshold` | 0.03 | sceny „gubią się”, wtedy podnieś; sceny w trakcie kręcenia, wtedy obniż |
| `symbol_threshold` | 0.08 | `symbols` pokazuje duplikaty tej samej figury, wtedy podnieś; dwie różne figury złączone w jedną, wtedy obniż |
| `cell_margin` | 0.12 | jaką część brzegu komórki pominąć |

Po zmianie progów trzeba ponownie uruchomić `index`.

## Testy
```
py -m pip install -r requirements-dev.txt
py -m pytest
```
Testy generują syntetyczne nagranie (9 układów 3×3, spiny i stopy, kompresja H.264) z
zaplanowanymi układami i sprawdzają cały przepływ: kalibrację, indeks, zapytanie zrzutem
(także źle przyciętym i przeskalowanym), CSV oraz ścieżki z polskimi znakami.
