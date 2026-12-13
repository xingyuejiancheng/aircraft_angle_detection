from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from vision import THRESHOLD, score

weights = np.array(
    json.loads(Path(__file__).with_name("wheel.json").read_text())["weights"]
)
box = (0, 0, 48, 72)
for level in (0, 10, 128, 240, 255):
    image = Image.new("L", (48, 72), level)
    assert score(image, box, weights) == 0
    ImageDraw.Draw(image).rectangle((8, 0, 39, 71), fill=15)
    assert score(image, box, weights) == 0
assert score(image, (-1, 0, 48, 72), weights) == 0
assert score(image, (2, 2, 4, 6), weights) == 0
print("12 degenerate camera patches rejected")
image = Image.new("L", (48, 72), 150)
ImageDraw.Draw(image).rectangle((5, 5, 42, 66), fill=15)
print("rectangle", score(image, box, weights))
assert score(image, box, weights) < THRESHOLD
