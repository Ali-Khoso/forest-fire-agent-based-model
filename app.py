"""Interactive simulation window.  Usage: python app.py"""
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.widgets import Button, Slider

from experiments import COLORS
from forestfire.model import ForestFireModel


class App:
    def __init__(self):
        self.fig = plt.figure(figsize=(11, 6.5))
        self.ax_grid = self.fig.add_axes([0.02, 0.05, 0.5, 0.86])
        self.ax_plot = self.fig.add_axes([0.62, 0.62, 0.35, 0.30])
        specs = [("density", "Density", 0.3, 0.9, 0.75, 0.05),
                 ("wind_speed", "Wind (m/s)", 0, 10, 0, 1),
                 ("wind_dir", "Wind to (deg)", 0, 315, 0, 45),
                 ("humidity", "Humidity", 0, 0.7, 0.2, 0.05),
                 ("firefighters", "Firefighters", 0, 40, 0, 1),
                 ("delay", "Delay (steps)", 0, 30, 5, 1)]
        self.sliders = {}
        for i, (key, label, lo, hi, init, step) in enumerate(specs):
            ax = self.fig.add_axes([0.66, 0.47 - 0.055 * i, 0.27, 0.03])
            self.sliders[key] = Slider(ax, label, lo, hi, valinit=init, valstep=step)
        self.btn_start = Button(self.fig.add_axes([0.66, 0.07, 0.12, 0.06]), "Start / Pause")
        self.btn_reset = Button(self.fig.add_axes([0.81, 0.07, 0.12, 0.06]), "New forest")
        self.btn_start.on_clicked(self.toggle)
        self.btn_reset.on_clicked(self.reset)
        self.timer = self.fig.canvas.new_timer(interval=80)
        self.timer.add_callback(self.tick)
        self.playing = False
        self.reset()

    def reset(self, _event=None):
        params = {k: s.val for k, s in self.sliders.items()}
        for k in ("firefighters", "delay"):
            params[k] = int(params[k])
        self.model = ForestFireModel(**params)
        self.playing = False
        self.timer.stop()
        self.redraw()

    def toggle(self, _event=None):
        self.playing = not self.playing
        self.timer.start() if self.playing else self.timer.stop()

    def tick(self):
        if self.playing and self.model.running:
            self.model.step()
            self.redraw()

    def redraw(self):
        m = self.model
        self.ax_grid.clear()
        self.ax_grid.imshow(m.state_grid.T, origin="lower", cmap=ListedColormap(COLORS),
                            vmin=0, vmax=4, interpolation="nearest")
        for ff in m.firefighters:
            self.ax_grid.plot(*ff.pos, "o", color="red", mec="white")
        self.ax_grid.set_title(f"Step {m.steps}   burnt: {m.summary()['burnt_pct']:.1f}% of trees")
        self.ax_grid.set_xticks([]); self.ax_grid.set_yticks([])
        self.ax_plot.clear()
        for col, color in (("healthy", COLORS[1]), ("burning", COLORS[2]), ("burnt", COLORS[3])):
            self.ax_plot.plot([h[col] for h in m.history], color=color, label=col)
        self.ax_plot.legend(fontsize=8); self.ax_plot.set_xlabel("step")
        self.fig.canvas.draw_idle()


if __name__ == "__main__":
    app = App()
    plt.show()
