"""Save an animation of one fire with 8 firefighters to figures/demo.gif."""
import numpy as np
from PIL import Image, ImageColor

from experiments import COLORS
from forestfire.model import ForestFireModel

PALETTE = np.array([ImageColor.getrgb(c) for c in COLORS + ["#e00000"]], dtype=np.uint8)


def frame(model):
    codes = model.state_grid.T[::-1].copy()
    for ff in model.firefighters:
        x, y = ff.pos
        row = model.height - 1 - y
        codes[max(0, row - 1):row + 1, max(0, x - 1):x + 1] = 5
    return Image.fromarray(PALETTE[codes]).resize((400, 400), Image.NEAREST)


if __name__ == "__main__":
    m = ForestFireModel(density=0.75, firefighters=8, delay=10, seed=11)
    frames = [frame(m)]
    while m.running:
        m.step()
        frames.append(frame(m))
    frames[0].save("figures/demo.gif", save_all=True, append_images=frames[1:] + [frames[-1]] * 15,
                   duration=120, loop=0)
    print(len(frames), m.summary())
