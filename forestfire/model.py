"""Forest fire spread model built with Mesa 3."""
import math

import numpy as np
from mesa import Model
from mesa.discrete_space import OrthogonalMooreGrid

from .agents import BURNING, BURNT, HEALTHY, SAVED, STATE_CODE, Firefighter, Tree

# Wind constants reported for the cellular automaton of Alexandridis et al. (2008)
C1, C2 = 0.045, 0.131


class ForestFireModel(Model):
    """
    Grid forest. Each cell holds at most one Tree agent.

    Parameters
    density      : probability that a cell contains a tree (0-1)
    p0           : base chance that fire jumps to a neighbouring tree
    wind_speed   : metres per second
    wind_dir     : direction the wind blows TOWARDS, degrees (0 = east, 90 = north)
    humidity     : 0 (very dry) to 1 (very humid)
    firefighters : number of firefighter agents
    delay        : steps before firefighters start working
    ignition     : "center", "left" (whole left edge) or "random"
    embers       : chance per burning tree per step of throwing an ember downwind (needs wind)
    mixed_species: if True, trees are pine, oak or standard
    strategy     : firefighter strategy, "nearest" or "head"
    """

    def __init__(self, width=80, height=80, density=0.7, p0=0.58, wind_speed=0.0,
                 wind_dir=0.0, humidity=0.2, firefighters=0, delay=5,
                 ignition="center", seed=None, embers=0.0, mixed_species=False,
                 strategy="nearest"):
        super().__init__(rng=seed)
        if not 0 <= density <= 1 or not 0 <= humidity <= 1:
            raise ValueError("density and humidity must be between 0 and 1")
        self.width, self.height = width, height
        self.p0, self.wind_speed, self.humidity, self.delay = p0, wind_speed, humidity, delay
        angle = math.radians(wind_dir)
        self.wind = (math.cos(angle), math.sin(angle))
        self.grid = OrthogonalMooreGrid((width, height), torus=False, random=self.random)
        self.state_grid = np.zeros((width, height), dtype=np.int8)
        self.embers, self.strategy = embers, strategy
        self.ember_fires = 0
        self.events = []
        self.trees = []
        for cell in self.grid.all_cells:
            if self.random.random() < density:
                species = self.random.choice(("pine", "oak", "standard")) if mixed_species else "standard"
                self.trees.append(Tree(self, cell, species))
        self.tree_at = {t.pos: t for t in self.trees}
        self._spread_cache = {}

        self.burning = self._ignite(ignition)
        self.ever_burnt = len(self.burning)
        self.peak_burning = len(self.burning)
        self.firefighters = [
            Firefighter(self, (self.random.randrange(width), self.random.randrange(height)),
                        strategy=strategy)
            for _ in range(firefighters)
        ]
        self.history = []
        self.running = bool(self.burning)
        self._record()

    def _ignite(self, where):
        if not self.trees:
            return []
        if where == "left":
            start = [t for t in self.trees if t.pos[0] == 0]
        elif where == "random":
            start = [self.random.choice(self.trees)]
        elif where == "center":
            cx, cy = self.width // 2, self.height // 2
            # the 3x3 block of trees nearest the middle, so the fire does not die by chance
            start = sorted(self.trees, key=lambda t: (t.pos[0] - cx) ** 2 + (t.pos[1] - cy) ** 2)[:9]
        else:
            raise ValueError(f"unknown ignition: {where}")
        for tree in start:
            tree.set_state(BURNING)
            tree.ignited_at = 0
        return list(start)

    def ignite(self, x, y):
        """Set the healthy tree at (x, y) on fire. Returns True if a tree caught fire."""
        tree = self.tree_at.get((x, y))
        if tree is None or tree.state != HEALTHY:
            return False
        tree.set_state(BURNING)
        tree.ignited_at = self.steps
        self.burning.append(tree)
        self.ever_burnt += 1
        self.running = True
        return True

    def add_firebreak(self, x, y):
        """Cut the healthy tree at (x, y) so fire cannot use that cell."""
        tree = self.tree_at.get((x, y))
        if tree is None or tree.state != HEALTHY:
            return False
        del self.tree_at[(x, y)]
        self.trees.remove(tree)
        tree.remove()
        self.state_grid[(x, y)] = STATE_CODE["firebreak"]
        return True

    def add_firefighter(self, x, y):
        self.firefighters.append(Firefighter(self, (x, y), strategy=self.strategy))

    def throw_embers(self):
        """Burning trees may light a tree 3 to 7 cells downwind."""
        lit = []
        for tree in self.burning:
            if self.random.random() >= self.embers:
                continue
            distance = self.random.randint(3, 7)
            x = tree.pos[0] + round(distance * self.wind[0]) + self.random.randint(-1, 1)
            y = tree.pos[1] + round(distance * self.wind[1]) + self.random.randint(-1, 1)
            target = self.tree_at.get((x, y))
            if target is not None and target.state == HEALTHY:
                target.set_state(BURNING)
                lit.append(target)
        self.ember_fires += len(lit)
        return lit

    def spread_probability(self, dx, dy):
        """Chance that fire jumps one cell in direction (dx, dy)."""
        if (dx, dy) not in self._spread_cache:
            cos_theta = (dx * self.wind[0] + dy * self.wind[1]) / math.hypot(dx, dy)
            wind = math.exp(self.wind_speed * (C1 + C2 * (cos_theta - 1)))
            moisture = 1 - 0.7 * self.humidity  # simplifying assumption
            self._spread_cache[(dx, dy)] = min(1.0, self.p0 * wind * moisture)
        return self._spread_cache[(dx, dy)]

    def step(self):
        if self.steps > self.delay:  # Mesa increments self.steps before this runs
            for firefighter in self.random.sample(self.firefighters, len(self.firefighters)):
                firefighter.step(self.burning)

        # Synchronous update: all burning trees act on the same snapshot
        ignited = []
        for tree in self.burning:
            for other in tree.spread():
                if other.state == HEALTHY:
                    other.set_state(BURNING)
                    ignited.append(other)
        if self.embers and self.wind_speed > 0:
            jumped = self.throw_embers()
            if jumped:
                self.events.append((self.steps, f"Embers started {len(jumped)} spot fire(s)"))
            ignited += jumped
        for tree in ignited:
            tree.ignited_at = self.steps
        for tree in self.burning:
            tree.set_state(BURNT)
        self.burning = ignited
        self.ever_burnt += len(ignited)
        self.peak_burning = max(self.peak_burning, len(ignited))
        self.running = bool(ignited)
        self._record()

    def _record(self):
        self.history.append({
            "step": len(self.history),
            "healthy": self.count(HEALTHY),
            "burning": len(self.burning),
            "burnt": self.count(BURNT),
            "saved": self.count(SAVED),
        })

    def count(self, state):
        return int((self.state_grid == STATE_CODE[state]).sum())

    def run(self, max_steps=2000):
        while self.running and self.steps < max_steps:
            self.step()
        return self.summary()

    def summary(self):
        n = max(1, len(self.trees))
        return {
            "trees": len(self.trees),
            "burnt_pct": 100 * self.count(BURNT) / n,
            "duration": len(self.history) - 1,
            "peak_burning": self.peak_burning,
        }
