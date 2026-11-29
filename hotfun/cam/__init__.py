"""Tryb kamery: nagranie automatu telefonem (perspektywa, ruch ręki, odblaski).

Przepływ: klatka -> dopasowanie do klatki wzorcowej (SIFT + RANSAC) -> widok "z przodu"
(płótno kanoniczne) -> wykrywanie stron historii -> uśrednianie klatek strony ->
rozpoznanie 135 figur i 9 numerów gier.
"""
