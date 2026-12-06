"""Mała sieć neuronowa (numpy) do rozpoznawania figur — bez dodatkowych bibliotek."""
import numpy as np
class MLP:
    """Mała sieć: wejście -> 192 (ReLU) -> klasy (softmax). Uczenie Adam, mini-paczki, bez dodatkowych bibliotek."""
    def __init__(self, n_in, n_out, hidden=192, seed=0):
        r = np.random.default_rng(seed)
        self.W1 = (r.standard_normal((n_in, hidden)) * np.sqrt(2 / n_in)).astype(np.float32); self.b1 = np.zeros(hidden, np.float32)
        self.W2 = (r.standard_normal((hidden, n_out)) * np.sqrt(1 / hidden)).astype(np.float32); self.b2 = np.zeros(n_out, np.float32)
    def forward(self, X):
        h = np.maximum(X @ self.W1 + self.b1, 0); z = h @ self.W2 + self.b2
        z -= z.max(1, keepdims=True); e = np.exp(z); return h, e / e.sum(1, keepdims=True)
    def proba(self, X):
        return self.forward(X)[1]
    def fit(self, X, y, epochs=12, lr=2e-3, bs=256, wd=1e-4, seed=0, drop=0.1):
        r = np.random.default_rng(seed); n = len(X)
        P = [self.W1, self.b1, self.W2, self.b2]; m = [np.zeros_like(p) for p in P]; v = [np.zeros_like(p) for p in P]; t = 0
        for ep in range(epochs):
            idx = r.permutation(n); a = lr * (0.5 * (1 + np.cos(np.pi * ep / epochs)))
            for s in range(0, n, bs):
                b = idx[s:s + bs]; xb, yb = X[b], y[b]
                h = np.maximum(xb @ self.W1 + self.b1, 0)
                mask = (r.random(h.shape) > drop).astype(np.float32) / (1 - drop); h = h * mask
                z = h @ self.W2 + self.b2; z -= z.max(1, keepdims=True); pz = np.exp(z); pz /= pz.sum(1, keepdims=True)
                g = pz; g[np.arange(len(b)), yb] -= 1; g /= len(b)
                gW2 = h.T @ g + wd * self.W2; gb2 = g.sum(0)
                gh = (g @ self.W2.T) * mask * (h > 0)
                gW1 = xb.T @ gh + wd * self.W1; gb1 = gh.sum(0)
                t += 1
                for i, gr in enumerate((gW1, gb1, gW2, gb2)):
                    m[i] = 0.9 * m[i] + 0.1 * gr; v[i] = 0.999 * v[i] + 0.001 * gr * gr
                    P[i] -= a * (m[i] / (1 - 0.9 ** t)) / (np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
        return self
