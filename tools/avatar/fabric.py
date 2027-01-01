"""Makes the close-up surfaces of the Avatar's clothes and gear: the weave of a wetsuit, the ribs of a strap.

    blender -b --factory-startup -P tools/avatar/fabric.py -- <folder>

Every surface repeats without a seam. Wetsuit cloth and skin are made at 4096 pixels and the others at 2048. Each is
written as raw RGB: how far the surface leans to the side and upwards, and how high it is.
"""
import os, sys
import numpy as np

TAU = np.pi * 2
fr = lambda x: x - np.floor(x)
ridge = lambda x: np.sqrt(np.clip(1 - (2 * fr(x) - 1) ** 2, 0, 1))


def noise(n, size, seed, power=1.5):
    """Smooth noise that repeats, with lumps of about `size` of the picture."""
    k = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.rfftfreq(n)[None] ** 2
    f = np.fft.rfft2(np.random.default_rng(seed).standard_normal((n, n)).astype('f4'))
    out = np.fft.irfft2(f * np.exp(-k * (size * n) ** 2 * 2) / (k + (1 / n) ** 2) ** (power / 4), s=(n, n))
    return ((out - out.mean()) / out.std()).astype('f4')


def weave(u, v, n, over=1, step=1, of=2):
    """Threads that cross. A plain weave goes over 1 and under 1, and a twill over 2 and under 2."""
    i, j = np.floor(u * n), np.floor(v * n)
    up = ((i + j * step) % of < over).astype('f4')
    a, b = fr(u * n), fr(v * n)
    warp = ridge(u * n) * (.55 + .45 * np.sin(b * np.pi)); weft = ridge(v * n) * (.55 + .45 * np.sin(a * np.pi))
    return np.where(up > 0, np.maximum(warp, weft * .45), np.maximum(weft, warp * .45))


def stitches(u, v, n, m):
    """Knitted columns of V-shaped stitches."""
    a = np.abs(2 * fr(u * n) - 1); return ridge(a) * (.45 + .55 * ridge(v * m + a * .75))


def smooth(u, v, n): return .5 + .06 * noise(n, .012, 1) + .03 * noise(n, .002, 2)
def neoprene(u, v, n): return stitches(u, v, 72, 88) * .8 + .05 * noise(n, .02, 3)
def cloth(u, v, n): return weave(u, v, 64) * .8 + .07 * noise(n, .006, 4)
def webbing(u, v, n): return weave(u, v, 24, 2, 1, 4) * .6 + .35 * ridge(u * 12) + .04 * noise(n, .004, 5)
def knit(u, v, n): return stitches(u, v, 16, 20) + .06 * noise(n, .003, 6)
def fleece(u, v, n): return .5 + .16 * noise(n, .010, 7) + .10 * noise(n, .0025, 8)
def wool(u, v, n): return stitches(u + .002 * noise(n, .02, 9), v, 28, 34) * .8 + .12 * noise(n, .0025, 10)
def denim(u, v, n): return weave(u, v, 60, 3, 1, 4) * .8 + .08 * noise(n, .004, 11)
def straw(u, v, n): return weave(u, v, 16, 1, 1, 2) * (.8 + .2 * ridge(u * 96) * ridge(v * 96)) + .04 * noise(n, .004, 12)
def carbon(u, v, n): return weave(u, v, 20, 2, 1, 4) * .5 + .1 * ridge(u * 160) + .1 * ridge(v * 160)
def shell(u, v, n): return weave(u, v, 128) * .4 + .5 * np.maximum(ridge(u * 8) > .985, 0) * 1. + .5 * (ridge(v * 8) > .985) + .05 * noise(n, .02, 13)
def skin(u, v, n):
    pores = noise(n, .0035, 14); return .5 - .16 * np.clip(pores - .9, 0, 2) + .06 * noise(n, .0022, 15) + .05 * noise(n, .009, 16)


# In the order the game expects: how strongly each one leans, its size when made, and the maker.
SURFACES = [('smooth', .25, 2048, smooth), ('neoprene', .5, 4096, neoprene), ('cloth', .6, 2048, cloth), ('webbing', .8, 2048, webbing), ('knit', .9, 2048, knit), ('fleece', .8, 2048, fleece), ('wool', .8, 2048, wool), ('denim', .7, 2048, denim), ('straw', .9, 2048, straw), ('carbon', .35, 2048, carbon), ('shell', .35, 2048, shell), ('skin', .35, 4096, skin)]

if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1]; os.makedirs(out, exist_ok=True)
    for name, lean, n, make in SURFACES:
        t = (np.arange(n, dtype='f4') + .5) / n; v, u = np.meshgrid(t, t, indexing='ij'); h = make(u, v, n).astype('f4')
        dx = np.roll(h, -1, 1) - np.roll(h, 1, 1); dy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
        s = lean / (np.sqrt((dx ** 2 + dy ** 2).mean()) * 1.6)  # Every surface leans by its own amount, however fine it is.
        k = 1 / np.sqrt(1 + (dx * s) ** 2 + (dy * s) ** 2); tone = np.clip(.5 + (h - h.mean()) / h.std() * .16, 0, 1)
        np.round(np.stack([.5 - dx * s * k / 2, .5 - dy * s * k / 2, tone], -1) * 255).astype('u1').tofile(os.path.join(out, f'{name}-{n}.rgb')); print('surface', name, n, flush=True)
