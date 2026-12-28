"""Name plates: the tops of the old kana reach into the glow under the small English title (rows 17-20)."""
import numpy as np
from PIL import Image

MIRROR = 28  # the title's letters sit on rows 11-17, so row y of its glow mirrors row 28-y


def draw(key, im, orig):
    a = np.array(im)
    src = np.asarray(orig)
    white = (src[..., 3] > 200) & (src[..., :3].min(-1) > 200)
    edge = int(np.nonzero(white[8:19].any(0))[0].max())  # the title's last letter column
    # under the letters only rows 18-20 are glow; right of the last letter row 17 is too
    for y, left in ((17, edge + 1), (18, 0), (19, 0), (20, 0)):
        a[y, left:, 3] = np.minimum(a[y, left:, 3], a[MIRROR - y, left:, 3])
    return Image.fromarray(a, "RGBA")
