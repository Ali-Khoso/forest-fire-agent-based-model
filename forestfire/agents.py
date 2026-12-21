"""Agents of the forest fire model: trees and firefighters."""
from mesa import Agent
from mesa.discrete_space import FixedAgent

HEALTHY, BURNING, BURNT, SAVED = "healthy", "burning", "burnt", "saved"
# species name -> how easily it catches fire
SPECIES = {"standard": 1.0, "pine": 1.25, "oak": 0.7}
STATE_CODE = {None: 0, HEALTHY: 1, BURNING: 2, BURNT: 3, SAVED: 4, "firebreak": 5}


class Tree(FixedAgent):
    """A tree fixed to one grid cell. It can catch fire and burns for one step."""

    def __init__(self, model, cell, species="standard"):
        super().__init__(model)
        self.species = species
        self.ignited_at = None
        self.cell = cell
        self.pos = cell.coordinate
        self.state = HEALTHY
        model.state_grid[self.pos] = STATE_CODE[HEALTHY]

    def set_state(self, state):
        self.state = state
        self.model.state_grid[self.pos] = STATE_CODE[state]

    def spread(self):
        """Try to ignite each healthy neighbour. Return the trees that caught fire."""
        ignited = []
        x, y = self.pos
        for neighbour in self.cell.neighborhood:  # the 8 surrounding cells
            for other in neighbour.agents:
                if isinstance(other, Tree) and other.state == HEALTHY:
                    dx = other.pos[0] - x
                    dy = other.pos[1] - y
                    chance = min(1.0, self.model.spread_probability(dx, dy) * SPECIES[other.species])
                    if self.random.random() < chance:
                        ignited.append(other)
        return ignited


class Firefighter(Agent):
    """A mobile agent that walks to a fire and puts out burning trees.

    strategy "nearest": go to the closest burning tree.
    strategy "head": prefer burning trees on the downwind side (the head of the fire).
    """

    def __init__(self, model, pos, speed=2, success=0.9, strategy="nearest"):
        super().__init__(model)
        self.pos = pos
        self.speed = speed
        self.success = success
        self.strategy = strategy
        self.status = "waiting"
        self.extinguished = 0
        self.distance_moved = 0

    def choose_target(self, burning):
        x, y = self.pos
        wx, wy = self.model.wind

        def cost(tree):
            distance = max(abs(tree.pos[0] - x), abs(tree.pos[1] - y))
            if self.strategy == "head" and self.model.wind_speed > 0:
                distance -= 0.6 * ((tree.pos[0] - x) * wx + (tree.pos[1] - y) * wy)
            return distance

        return min(burning, key=cost)

    def step(self, burning):
        if not burning:
            self.status = "idle"
            return
        x, y = self.pos
        target = self.choose_target(burning)
        tx, ty = target.pos
        x += max(-self.speed, min(self.speed, tx - x))
        y += max(-self.speed, min(self.speed, ty - y))
        self.distance_moved += max(abs(x - self.pos[0]), abs(y - self.pos[1]))
        self.pos = (x, y)
        self.status = "moving"
        for tree in list(burning):
            if max(abs(tree.pos[0] - x), abs(tree.pos[1] - y)) <= 1:
                self.status = "fighting"
                if self.random.random() < self.success:
                    tree.set_state(SAVED)
                    burning.remove(tree)
                    self.extinguished += 1
