"""Dopasowanie klatki z telefonu do klatki wzorcowej (SIFT + RANSAC)."""
from __future__ import annotations

import cv2
import numpy as np

from .profile import Profile


def static_mask(prof: Profile) -> np.ndarray:
    """Maska płótna: ekran bez komórek z figurami i bez numerów (te zmieniają się co stronę)."""
    cw, ch = prof.canvas
    m = np.full((ch, cw), 255, np.uint8)
    s = int(prof.cell_size * 0.75)
    for x, y in prof.cells.reshape(-1, 2):
        cv2.rectangle(m, (int(x - s), int(y - s)), (int(x + s), int(y + s)), 0, -1)
    nw, nh = prof.number_size
    for x, y in prof.numbers:
        cv2.rectangle(m, (int(x - nw * 0.6), int(y - nh * 0.7)), (int(x + nw * 0.6), int(y + nh * 0.7)), 0, -1)
    return m


def plausible(H: np.ndarray | None, prof: Profile, frame_shape) -> bool:
    """Czy homografia klatka -> płótno ma sens (ekran to wypukły czworokąt rozsądnej wielkości)."""
    if H is None or not np.all(np.isfinite(H)) or abs(np.linalg.det(H)) < 1e-12:
        return False
    try:
        Hinv = np.linalg.inv(H)
    except np.linalg.LinAlgError:
        return False
    cw, ch = prof.canvas
    q = cv2.perspectiveTransform(np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]]).reshape(-1, 1, 2), Hinv)
    q = q.reshape(-1, 2)
    if not np.all(np.isfinite(q)) or not cv2.isContourConvex(q.astype(np.float32)):
        return False
    area = cv2.contourArea(q.astype(np.float32))
    fa = frame_shape[0] * frame_shape[1]
    return 0.03 * fa < area < 4.0 * fa


def screen_scale(prof: Profile, H: np.ndarray) -> float:
    """Wielkość ekranu automatu w klatce względem klatki wzorcowej (1.0 = tak samo, 0.5 = o połowę mniejszy)."""
    cw, ch = prof.canvas
    poly = np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]]).reshape(-1, 1, 2)
    a = cv2.contourArea(cv2.perspectiveTransform(poly, np.linalg.inv(H)))
    a0 = cv2.contourArea(cv2.perspectiveTransform(poly, np.linalg.inv(prof.H_ref)))
    return float(np.sqrt(max(a, 0.0) / a0)) if a0 > 0 else 0.0


class Aligner:
    """Dopasowanie klatki do wzorca. Profil może mieć kilka wzorców (różne ujęcia tej samej maszyny):
    najpierw próbowany jest wzorzec, który zadziałał ostatnio, potem pozostałe."""

    def __init__(self, prof: Profile, n_features: int = 3000, static_only: bool = False):
        self.prof = prof
        self.sift = cv2.SIFT_create(nfeatures=n_features)
        self.s = float(prof.raw.get("align_scale", 1.0))
        self.matcher = cv2.BFMatcher(cv2.NORM_L2)
        self.refs = []          # [(punkty kluczowe w pełnej skali (N,2), deskryptory, H_ref)]
        cw, ch = prof.canvas
        for img, H_ref in prof.references:
            g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            poly = np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]]).reshape(-1, 1, 2)
            poly = cv2.perspectiveTransform(poly, np.linalg.inv(H_ref)).astype(np.int32)
            mask = np.zeros(g.shape, np.uint8)
            cv2.fillPoly(mask, [poly], 255)   # tylko płaszczyzna ekranu gry
            if static_only:
                sm = cv2.warpPerspective(static_mask(prof), np.linalg.inv(H_ref), (g.shape[1], g.shape[0]),
                                         flags=cv2.INTER_NEAREST)
                mask = cv2.bitwise_and(mask, sm)
            if self.s < 1.0:
                g = cv2.resize(g, None, fx=self.s, fy=self.s, interpolation=cv2.INTER_AREA)
                mask = cv2.resize(mask, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_NEAREST)
            kr, dr = self.sift.detectAndCompute(g, mask)
            self.refs.append((np.float32([k.pt for k in kr]).reshape(-1, 2) / self.s, dr, H_ref))
        self.kr, self.dr = self.refs[0][0], self.refs[0][1]   # zgodność wstecz (główny wzorzec)
        self.cur = 0            # wzorzec, który zadziałał ostatnio
        # weryfikacja treści: uśredniony obraz ekranu historii (ramki układów, pola numerów)
        self.vs = 0.5
        self.min_score = float(prof.raw.get("min_screen_score", 0.0))
        self.tmpl = None
        tp = prof.model_path("canvas_template.png")
        if self.min_score > 0 and tp.exists():
            t = cv2.cvtColor(cv2.imread(str(tp)), cv2.COLOR_BGR2GRAY).astype(np.float32)
            t = cv2.resize(t, None, fx=self.vs, fy=self.vs, interpolation=cv2.INTER_AREA)
            self.tmpl = self._edges(t)
            self.tmask = cv2.resize(static_mask(prof), (t.shape[1], t.shape[0]), interpolation=cv2.INTER_NEAREST) > 0

    @staticmethod
    def _edges(g: np.ndarray) -> np.ndarray:
        g = cv2.GaussianBlur(g, (0, 0), 1.0)
        return np.dstack([cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)])

    def screen_score(self, gray: np.ndarray, H: np.ndarray) -> float:
        """Zgodność krawędzi (ramki, pola numerów) dopasowanego obrazu ze wzorcem ekranu: ~0,5-0,8 dla
        poprawnego dopasowania, blisko 0 dla błędnego. 1.0, gdy weryfikacja wyłączona."""
        if self.tmpl is None:
            return 1.0
        S = np.diag([self.vs, self.vs, 1.0])
        h, w = self.tmpl.shape[:2]
        g = cv2.warpPerspective(gray, S @ H, (w, h), flags=cv2.INTER_LINEAR).astype(np.float32)
        v = cv2.warpPerspective(np.full(gray.shape, 255, np.uint8), S @ H, (w, h), flags=cv2.INTER_NEAREST) > 0
        m = self.tmask & v
        if m.sum() < 0.3 * self.tmask.sum():
            return 0.0
        a = self._edges(g)[m].ravel(); b = self.tmpl[m].ravel()
        a = a - a.mean(); b = b - b.mean()
        return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9))

    def align(self, frame: np.ndarray, guess: np.ndarray | None = None,
              gray: np.ndarray | None = None) -> tuple[np.ndarray | None, int]:
        """Homografia klatka -> płótno i liczba zgodnych punktów. Próbuje wzorców od ostatnio udanego."""
        if gray is None:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        order = [self.cur] + [i for i in range(len(self.refs)) if i != self.cur]
        best = (None, 0, -1.0, None)
        for i in order:
            H, inl = self._align_one(gray, guess, i)
            if H is None:
                continue
            sc = self.screen_score(gray, H)
            if sc < self.min_score:          # dopasowanie nie pokazuje ekranu historii: odrzuć
                continue
            # ocena ekranu tylko odsiewa błędne dopasowania; spośród poprawnych wygrywa to
            # z największą liczbą zgodnych punktów (najdokładniejsze)
            if best[3] is None or inl > best[1]:
                best = (H, inl, sc, i)
                if inl >= 2 * self.prof.min_inliers:     # pewne dopasowanie: nie trzeba szukać dalej
                    break
        if best[3] is not None:
            self.cur = best[3]
        return best[0], best[1]

    def _align_one(self, gray: np.ndarray, guess: np.ndarray | None, ref_i: int) -> tuple[np.ndarray | None, int]:
        """Dopasowanie do jednego wzorca. `guess` (przybliżona homografia, np. ze śledzenia):
        SIFT liczony tylko w obszarze ekranu, pary niezgodne z przewidywaniem odrzucane."""
        kr_pts, dr, H_ref = self.refs[ref_i]
        if dr is None or len(kr_pts) < 12:
            return None, 0
        ox = oy = 0
        roi = gray
        if guess is not None and not plausible(guess, self.prof, gray.shape):
            guess = None
        if guess is not None:
            cw, ch = self.prof.canvas
            poly = np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]]).reshape(-1, 1, 2)
            q = cv2.perspectiveTransform(poly, np.linalg.inv(guess)).reshape(-1, 2)
            m = 30
            x0, y0 = np.floor(q.min(0)).astype(int) - m
            x1, y1 = np.ceil(q.max(0)).astype(int) + m
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(gray.shape[1], x1), min(gray.shape[0], y1)
            if x1 - x0 > 50 and y1 - y0 > 50:
                roi, ox, oy = gray[y0:y1, x0:x1], x0, y0
        if self.s < 1.0:
            roi = cv2.resize(roi, None, fx=self.s, fy=self.s, interpolation=cv2.INTER_AREA)
        k, d = self.sift.detectAndCompute(roi, None)
        if d is None or len(k) < 20:
            return None, 0
        good = [p[0] for p in self.matcher.knnMatch(d, dr, k=2)
                if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]
        if len(good) < 12:
            return None, 0
        src = np.float32([k[m.queryIdx].pt for m in good]) / self.s + np.float32([ox, oy])
        dst = kr_pts[[m.trainIdx for m in good]]
        if guess is not None:   # odrzuć pary sprzeczne z przewidywaniem (na płótnie > 25 px)
            a = cv2.perspectiveTransform(src.reshape(-1, 1, 2), guess).reshape(-1, 2)
            b = cv2.perspectiveTransform(dst.reshape(-1, 1, 2), H_ref).reshape(-1, 2)
            ok = np.linalg.norm(a - b, axis=1) < 25
            if ok.sum() >= 12:
                src, dst = src[ok], dst[ok]
        if len(src) < 12:
            return None, 0
        H, inl = cv2.findHomography(src, dst, cv2.USAC_MAGSAC, 3.0 / self.s, maxIters=5000, confidence=0.9999)
        if H is None:
            return None, 0
        Hc = H_ref @ H
        if not plausible(Hc, self.prof, gray.shape):
            return None, 0
        return Hc, int(inl.sum())

    def small(self, gray: np.ndarray) -> np.ndarray:
        """Szara klatka w skali dopasowania."""
        if self.s >= 1.0:
            return gray
        return cv2.resize(gray, None, fx=self.s, fy=self.s, interpolation=cv2.INTER_AREA)

    @staticmethod
    def normalize(gray: np.ndarray) -> np.ndarray:
        """Wyrównanie jasności i kontrastu klatki (odporność śledzenia na migotanie ekranu)."""
        m, sd = cv2.meanStdDev(gray)
        g = (gray.astype(np.float32) - float(m[0, 0])) * (48.0 / max(float(sd[0, 0]), 1.0)) + 128.0
        return np.clip(g, 0, 255).astype(np.uint8)

    def warp(self, frame: np.ndarray, H: np.ndarray) -> np.ndarray:
        return cv2.warpPerspective(frame, H, self.prof.canvas, flags=cv2.INTER_LINEAR)

    def valid_mask(self, frame_shape, H: np.ndarray) -> np.ndarray:
        ones = np.full(frame_shape[:2], 255, np.uint8)
        return cv2.warpPerspective(ones, H, self.prof.canvas, flags=cv2.INTER_NEAREST)


class Tracker:
    """Tanie śledzenie ruchu kamery między klatkami (optical flow) na STAŁYCH elementach ekranu
    (ramki układów, strzałki, przycisk, napisy). Precyzję daje kotwica: dopasowanie SIFT
    (liczone raz na stronę), od której śledzenie liczy tylko względny ruch.
    """

    LK = dict(winSize=(15, 15), maxLevel=2, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.03))

    def __init__(self, al: Aligner, reanchor_every: int = 90, min_points: int = 20, target_points: int = 120):
        self.al = al
        self.reanchor_every = reanchor_every   # w próbkach (zabezpieczenie, gdy brak stron)
        self.min_points = min_points
        self.target_points = target_points
        self.H: np.ndarray | None = None
        self.H_a: np.ndarray | None = None
        self.pts: np.ndarray | None = None      # punkty w bieżącej klatce
        self.pts_a: np.ndarray | None = None    # te same punkty w klatce kotwicy
        self.prev: np.ndarray | None = None
        self.inliers = 0
        self.since_anchor = 0
        self.n_anchor = 0
        self.retry_after_fail = 4     # po nieudanym szukaniu ekranu kolejna próba dopiero za tyle klatek
        self._cooldown = 0
        self._static = self._static_mask()

    def _static_mask(self) -> np.ndarray:
        return static_mask(self.al.prof)

    # --- skala: tracker liczy w zmniejszonej klatce, H na zewnątrz zawsze dla pełnej klatki ---
    @property
    def _D(self) -> np.ndarray:
        return np.diag([self.al.s, self.al.s, 1.0])

    def _to_small(self, H: np.ndarray) -> np.ndarray:      # pełna klatka->płótno  =>  mała klatka->płótno
        return H @ np.linalg.inv(self._D)

    def _to_full(self, Hs: np.ndarray) -> np.ndarray:
        return Hs @ self._D

    # --- kotwice ---
    def anchor(self, frame: np.ndarray, gray: np.ndarray) -> bool:
        """Pełne dopasowanie SIFT bieżącej klatki (z przewidywaniem, jeśli jest)."""
        H, inl = self.al.align(frame, self.H, gray)
        if H is None and self.H is not None:     # przewidywanie mogło być złe: pełna klatka
            H, inl = self.al.align(frame, None, gray)
        self.n_anchor += 1
        return self.set_anchor(H, inl, gray)

    def set_anchor(self, H: np.ndarray | None, inl: int, gray: np.ndarray) -> bool:
        """Nowa baza z precyzyjnej homografii (pełna klatka). Śledzone punkty zostają (zmienia się
        tylko baza); nowe punkty są wyszukiwane tylko, gdy jest ich mało."""
        self.since_anchor = 0
        if H is None or inl < self.al.prof.min_inliers:
            self.H = None
            return False
        g = self.al.normalize(self.al.small(gray))
        self.H_a, self.H, self.inliers, self.prev = self._to_small(H), H, inl, g
        if self.pts is not None and len(self.pts) >= self.min_points:
            self.pts_a = self.pts.copy()
        else:
            self.pts = np.zeros((0, 2), np.float32)
            self.pts_a = self.pts.copy()
        if len(self.pts) < self.target_points // 2:
            self._replenish(g, np.eye(3))
        if len(self.pts) < self.min_points:
            self.pts = self.pts_a = None
        return True

    # --- śledzenie ---
    def update(self, frame: np.ndarray, gray: np.ndarray) -> np.ndarray | None:
        """Homografia (pełna) klatka -> płótno dla kolejnej klatki (albo None, gdy ekranu nie ma)."""
        self.since_anchor += 1
        if self.H is None and self._cooldown > 0:      # ekranu nie było przed chwilą: nie licz SIFT w każdej klatce
            self._cooldown -= 1
            return None
        if self.H is None or self.pts is None or self.since_anchor >= self.reanchor_every:
            if self.anchor(frame, gray):
                return self.H
            self._cooldown = self.retry_after_fail
            return None
        g = self.al.normalize(self.al.small(gray))
        p1, st, _ = cv2.calcOpticalFlowPyrLK(self.prev, g, self.pts.reshape(-1, 1, 2), None, **self.LK)
        p0r, st2, _ = cv2.calcOpticalFlowPyrLK(g, self.prev, p1, None, **self.LK)
        fb = np.linalg.norm(self.pts - p0r.reshape(-1, 2), axis=1)
        good = (st.ravel() == 1) & (st2.ravel() == 1) & (fb < 1.0)
        if good.sum() < self.min_points:
            return self.H if self.anchor(frame, gray) else None
        a, b = self.pts_a[good], p1.reshape(-1, 2)[good]
        M, inl = cv2.findHomography(a, b, cv2.RANSAC, 2.0)
        if M is None or int(inl.sum()) < self.min_points:
            return self.H if self.anchor(frame, gray) else None
        Hn = self._to_full(self.H_a @ np.linalg.inv(M)) if abs(np.linalg.det(M)) > 1e-9 else None
        if not plausible(Hn, self.al.prof, gray.shape):
            return self.H if self.anchor(frame, gray) else None
        self._checks = getattr(self, "_checks", 0) + 1
        if self.al.min_score > 0 and self._checks % 8 == 0 and self.al.screen_score(gray, Hn) < self.al.min_score:
            return self.H if self.anchor(frame, gray) else None      # śledzenie zjechało z ekranu historii
        keep = inl.ravel().astype(bool)
        self.pts_a, self.pts = a[keep], b[keep]
        self.H = Hn
        self.inliers = int(keep.sum())
        self.prev = g
        if len(self.pts) < self.target_points // 2:
            self._replenish(g, M)
        return self.H

    def _replenish(self, gray: np.ndarray, M: np.ndarray) -> None:
        """Nowe punkty na stałych elementach ekranu (w małej klatce `gray`), tylko w obszarze ekranu.
        Ich położenie w klatce kotwicy daje odwrotna homografia M (kotwica -> bieżąca klatka)."""
        Hinv = np.linalg.inv(self._to_small(self.H))
        cw, ch = self.al.prof.canvas
        q = cv2.perspectiveTransform(np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]]).reshape(-1, 1, 2), Hinv)
        q = q.reshape(-1, 2)
        x0, y0 = np.maximum(np.floor(q.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int), [gray.shape[1], gray.shape[0]])
        if x1 - x0 < 20 or y1 - y0 < 20:
            return
        T = np.array([[1, 0, x0], [0, 1, y0], [0, 0, 1]], np.float64)     # ROI -> klatka
        mask = cv2.warpPerspective(self._static, np.linalg.inv(T) @ Hinv, (int(x1 - x0), int(y1 - y0)),
                                   flags=cv2.INTER_NEAREST)
        for x, y in self.pts.astype(int):      # nie dubluj istniejących punktów
            cv2.circle(mask, (int(x - x0), int(y - y0)), 5, 0, -1)
        new = cv2.goodFeaturesToTrack(gray[y0:y1, x0:x1], maxCorners=max(10, self.target_points - len(self.pts)),
                                      qualityLevel=0.005, minDistance=5, mask=mask)
        if new is None:
            return
        new = new.reshape(-1, 2).astype(np.float32) + np.float32([x0, y0])
        back = cv2.perspectiveTransform(new.reshape(-1, 1, 2), np.linalg.inv(M)).reshape(-1, 2)
        self.pts = np.vstack([self.pts, new]).astype(np.float32)
        self.pts_a = np.vstack([self.pts_a, back]).astype(np.float32)
