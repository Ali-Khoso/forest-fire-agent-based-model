# Viva preparation

**Why is this agent-based?** Each tree and firefighter has its own state and local rule. Large patterns are not programmed; they emerge.

**Which are the agents?** Trees (fixed) and firefighters (mobile). Wind and humidity belong to the environment.

**Isn't this just a cellular automaton?** The tree part behaves like a probabilistic cellular automaton. The mobile firefighters with their own goals go beyond that.

**What happens in one step?** Firefighters act (after the delay), burning trees try to ignite neighbours at the same time, then they become burnt. See `step()` in forestfire/model.py.

**What is the tipping point?** Between density 0.55 and 0.70 the mean burnt share jumps from 7.9% to 88.9%. Above this, burnable paths connect across the forest (percolation).

**Why does more wind burn less area here?** The formula raises the downwind chance a little and lowers the crosswind and upwind chances a lot, so the fire becomes narrow and often dies sooner. Real wind also throws embers ahead. We added a simple optional ember rule, but it changed the mean burnt share by less than 3 points. This is a limitation, not a real-world finding.

**Why 30 runs?** The model is random; one run can mislead. We report mean and standard deviation.

**What did you assume?** The humidity factor (1 - 0.7H), firefighter speed 2 and success 0.9, and that firefighters always know the nearest fire.

**What can you change while it runs?** Ignite a tree, draw a firebreak or add a firefighter. Inspect agent shows one agent's attributes.

**Did the head-attack strategy help?** No. At wind 2 it burnt 32.1% against 20.9% for nearest fire with 5 firefighters.

**Is it validated?** No. It is a teaching model. The tests check that the rules work as written, not that they match real fires.

**Try before the viva:** change density to 0.5 and 0.8 in FireLab; set 10 firefighters with delay 5, then 25; change the humidity factor in model.py and rerun.

**How does the interface work?** webui/server.py holds one Mesa model. The page asks it for the next step and draws the returned grid. All rules stay in Python.
