"""Dopasowanie klatki z telefonu do klatki wzorcowej (SIFT + RANSAC)."""
from __future__ import annotations

import cv2
import numpy as np

from .profile import Profile


class Aligner:
    def __init__(self, prof: Profile, n_features: int = 3000):
        self.prof = prof
        self.sift = cv2.SIFT_create(nfeatures=n_features)
        g = cv2.cvtColor(prof.reference, cv2.COLOR_BGR2GRAY)
        cw, ch = prof.canvas
        poly = np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]]).reshape(-1, 1, 2)
        poly = cv2.perspectiveTransform(poly, np.linalg.inv(prof.H_ref)).astype(np.int32)
        mask = np.zeros(g.shape, np.uint8)
        cv2.fillPoly(mask, [poly], 255)   # tylko płaszczyzna ekranu gry
        self.kr, self.dr = self.sift.detectAndCompute(g, mask)
        self.matcher = cv2.BFMatcher(cv2.NORM_L2)

    def align(self, frame: np.ndarray) -> tuple[np.ndarray | None, int]:
        """Homografia klatka -> płótno kanoniczne i liczba zgodnych punktów (inliers)."""
        k, d = self.sift.detectAndCompute(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), None)
        if d is None or len(k) < 20:
            return None, 0
        good = [p[0] for p in self.matcher.knnMatch(d, self.dr, k=2)
                if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]
        if len(good) < 12:
            return None, 0
        src = np.float32([k[m.queryIdx].pt for m in good])
        dst = np.float32([self.kr[m.trainIdx].pt for m in good])
        H, inl = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
        if H is None:
            return None, 0
        return self.prof.H_ref @ H, int(inl.sum())

    def warp(self, frame: np.ndarray, H: np.ndarray) -> np.ndarray:
        return cv2.warpPerspective(frame, H, self.prof.canvas, flags=cv2.INTER_LINEAR)

    def valid_mask(self, frame_shape, H: np.ndarray) -> np.ndarray:
        ones = np.full(frame_shape[:2], 255, np.uint8)
        return cv2.warpPerspective(ones, H, self.prof.canvas, flags=cv2.INTER_NEAREST)
