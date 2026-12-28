"""The texture encoder: same sizes, untouched pixels keep their bytes, redrawn pixels come back close."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gfx
import tm2


def picture(kind, n, w=32, h=16):
    rng = np.random.default_rng(1)
    pal = rng.integers(0, 256, (n, 4), dtype=np.uint8)
    pal[:, 3] = 255
    pal[0] = 0
    idx = np.zeros((h, w), np.uint8)
    idx[2:6, 2:20] = rng.integers(1, n // 2, (4, 18))
    flat = idx.reshape(-1)
    pix = flat.tobytes() if kind == 5 else (flat[0::2] | flat[1::2] << 4).tobytes()
    head = dict(w=w, h=h, imgtype=kind, cluttype=3, colors=n)
    return head, pix, pal.tobytes()


def test_encode_keeps_untouched_pixels():
    for kind, n in ((5, 256), (4, 16)):
        head, pix, pal = picture(kind, n)
        orig = tm2.decode(head, pix, pal)
        assert gfx.encode(head, pix, pal, orig, orig) == (pix, pal)
        new = orig.copy()
        new.paste((250, 10, 20, 255), (4, 8, 20, 12))
        new.paste((10, 200, 20, 120), (4, 12, 20, 14))
        out = gfx.encode(head, pix, pal, orig, new)
        assert (len(out[0]), len(out[1])) == (len(pix), len(pal))
        back = np.asarray(tm2.decode(head, *out)).astype(int)
        want = np.asarray(new).astype(int)
        assert np.abs(back - want).max() <= 2
        assert (back[:8] == np.asarray(orig)[:8]).all()


def test_a_shared_palette_stays():
    head, pix, pal = picture(5, 256)
    orig = tm2.decode(head, pix, pal)
    new = orig.copy()
    new.paste((250, 10, 20, 255), (4, 8, 20, 12))
    out = gfx.encode(head, pix, pal, orig, new, fixed_palette=True)
    assert out[1] == pal and out[0] != pix


def test_text_too_long_is_an_error():
    style = {"font": "Nunito-wght.ttf@800", "size": 14, "min": 12, "xmin": 0.7}
    im = Image.new("RGBA", (60, 20))
    gfx.draw_text(im, (0, 0, 60, 20), "Short", style, "cm")
    try:
        gfx.draw_text(im, (0, 0, 60, 20), "Far too long for this box", style, "cm")
    except ValueError:
        return
    raise AssertionError("overflow was drawn")
