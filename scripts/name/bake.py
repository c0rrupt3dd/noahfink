"""Bake the name into distance fields: python scripts/name/bake.py path/to/Manrope-Medium.ttf

Needs pillow, numpy and scipy. Writes gzip: width and height as uint16, then the
distance to the letter edge in 1/20000 units as int16, row by row from the bottom,
stored as differences. Units: one cap height is 1, the baseline is y = 0.
"""
import gzip
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter

OUTPUT = Path(__file__).resolve().parents[2] / 'public/name'
SCALE = 128
OVERSAMPLE = 8
STEPS = 20000
MARGIN = .6
LINE = 1.42


def bake(name, lines):
    font = ImageFont.truetype(sys.argv[1], 1000)
    cap = -font.getbbox('N', anchor='ls')[1]
    unit = SCALE * OVERSAMPLE
    font = ImageFont.truetype(sys.argv[1], round(1000 * unit / cap))
    boxes = [font.getbbox(line, anchor='ls') for line in lines]
    width = max(b[2] - b[0] for b in boxes) / unit + MARGIN * 2
    height = 1 + LINE * (len(lines) - 1) + MARGIN * 2
    size = [round(v * SCALE / 4) * 4 for v in (width, height)]
    image = Image.new('L', [v * OVERSAMPLE for v in size])
    draw = ImageDraw.Draw(image)
    for i, (line, box) in enumerate(zip(lines, boxes)):
        x = (image.width - (box[2] - box[0])) / 2 - box[0]
        y = image.height - unit * (MARGIN + LINE * (len(lines) - 1 - i))
        draw.text((x, y), line, fill=255, font=font, anchor='ls')
    inside = np.asarray(image) > 127
    distance = (distance_transform_edt(inside) - distance_transform_edt(~inside)) / unit
    small = distance.reshape(size[1], OVERSAMPLE, size[0], OVERSAMPLE).mean((1, 3))
    small = gaussian_filter(small, .7, mode="nearest")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    values = np.int16(np.round(small[::-1] * STEPS))
    steps = np.diff(values, axis=1, prepend=np.int16(0)).astype('<i2')
    data = struct.pack('<HH', *size) + steps.tobytes()
    (OUTPUT / f'{name}.bin').write_bytes(gzip.compress(data, 9, mtime=0))
    w, h = size[0] / SCALE, size[1] / SCALE
    ys, xs = np.mgrid[0:size[1], 0:size[0]]
    reach = small - .05 * np.hypot((xs / SCALE - w / 2), (ys / SCALE - h / 2))
    j, i = np.unravel_index(reach.argmax(), reach.shape)
    print(name, {'width': w, 'height': h, 'margin': MARGIN, 'gate': [round(i / SCALE - w / 2, 3), round(h - j / SCALE - MARGIN, 3)], 'depth': round(float(small[j, i]), 3)})


bake('wide', ['Noah Fink'])
bake('tall', ['Noah', 'Fink'])
