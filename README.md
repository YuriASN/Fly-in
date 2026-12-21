*This project has been created as part of the 42 curriculum by ysantos-*

# Fly-In

## Description

Fly-In is a drone routing simulator. A map describes a network of zones (hubs)
joined by bidirectional connections. Every drone starts in the `start_hub`. The
goal is to deliver all of them to the `end_hub` in the **fewest possible
simulation turns** while respecting every constraint:

- **Zone capacity** (`max_drones`): how many drones a hub can hold at once.
- **Connection capacity** (`max_link_capacity`): how many drones can cross a
  link in the same turn.
- **Zone types**:
  - `normal`: entering costs 1 turn.
  - `priority`: entering costs 1 turn, and the zone is preferred.
  - `restricted`: entering costs 2 turns, and the drone waits on the connection
    for one turn.
  - `blocked`: drones can never enter.

The project has four parts:

- A **parser** that validates map files.
- A **pathfinder** that finds and ranks every usable route.
- A **simulation engine** that moves the drones turn by turn.
- A **graphical interface** (Tkinter), plus colored terminal output in the
  format the subject requires.

The project is written in Python 3.10. It is object-oriented, fully typed
(Pydantic models, mypy) and follows flake8. It uses no graph library.

### Project structure

```
.
├── main.py                  # Entry point: launches the GUI
├── bench.py                 # Runs every map headless and prints the turn count
├── Makefile
├── maps/                    # Map files, one sub-folder per level
│   ├── easy/ medium/ hard/ challenger/
│   └── invalid/             # Maps that must fail (parsing or no path)
└── src/
    ├── map_parser/
    │   ├── get_maps.py      # Scans the maps folder and builds the Level list
    │   ├── map_checker.py   # Pydantic models (Hub, Connection, Drone, Map) and map_creator
    │   └── movement.py      # step_forward: computes one simulation turn
    ├── pathfinder/
    │   ├── path_finder.py   # Path model and the recursive path search
    │   └── path_organizer.py# Path ranking, selection and de-duplication
    └── graphical_output/
        ├── window.py        # Tkinter Application (home screen, map canvas, controls)
        ├── popup.py         # Error popup
        └── tooltip.py       # Hover tooltips on hubs and connections
```

## Instructions

### Requirements

- Python **3.10** or later
- [uv](https://docs.astral.sh/uv/)
- Tk for Python (on Debian/Ubuntu: `sudo apt install python3-tk`), and a
  graphical display, for the GUI

`make install` uses the Python installed on the system, so tkinter renders
with the system's Tk and anti-aliased fonts. If a virtual environment is
already active in your shell, deactivate it first, or uv will install into it
instead.

### Makefile rules

| Command            | Description                                                         |
|--------------------|---------------------------------------------------------------------|
| `make install`     | Creates the virtual environment and installs dependencies (`uv sync`) |
| `make run`         | Launches the graphical application (`main.py`)                      |
| `make benchmark`   | Runs every map without the GUI and prints the number of turns      |
| `make lint`        | Runs `flake8` and `mypy` with the flags the subject requires        |
| `make lint-strict` | Runs `flake8` and `mypy --strict`                                   |
| `make clean`       | Removes `__pycache__` and `.mypy_cache` folders                     |

### Running

```bash
make install
make run
```

The home screen shows one frame per level, one button per map. Each level is a
sub-folder of `maps/`. Click a map to load it, then use **Prev.**, **Play/Pause**
and **Next** to step through the simulation. The moves for each turn are printed
to the terminal at the same time.

To add a map, drop a `.txt` file into any sub-folder of `maps/`. The sub-folder
name becomes the level name, and the file name becomes the button label.

### Map file format

```
# Comments start with '#'
nb_drones: <positive integer>                 # must be the first key
start_hub: <name> <x> <y> [metadata]
end_hub:   <name> <x> <y> [metadata]
hub:       <name> <x> <y> [zone=<type> color=<color> max_drones=<n>]
connection: <hub1>-<hub2> [max_link_capacity=<n>]
```

The parser raises a clear error for any of these:

- `nb_drones` missing, not first, duplicated or below 1.
- An unknown key or unknown metadata.
- A metadata key repeated on the same hub.
- An invalid zone type.
- Dashes or spaces in hub names.
- Duplicated hub names.
- A connection to an undefined hub, or from a hub to itself.
- A duplicated connection (`a-b` and `b-a` count as the same).

`max_drones` on `start_hub` and `end_hub` is ignored: both always hold every
drone. Negative coordinates are allowed. The map is shifted so the grid starts
at `(0, 0)`.

A map that parses but has no route from start to end is reported in an error
popup. The program does not crash or loop.

## Example

Input (`maps/easy/02_simple_fork.txt`):

```
nb_drones: 4

start_hub: start 0 0 [color=green]
hub: junction 1 0 [color=yellow max_drones=2]
hub: path_a 2 1 [color=blue]
hub: path_b 2 -1 [color=blue]
end_hub: goal 3 0 [color=red max_drones=3]

connection: start-junction [max_link_capacity=2]
connection: junction-path_a
connection: junction-path_b
connection: path_a-goal
connection: path_b-goal
```

Output (one line per turn, colored by the color of the destination hub):

```
D1-junction D2-junction
D1-path_a D2-path_b D3-junction D4-junction
D1-goal D2-goal D3-path_a D4-path_b
D3-goal D4-goal
```

All 4 drones arrive in **4 turns**, the optimum. Each move uses the format
`D<id>-<zone>`. A drone heading into a restricted zone first prints as
`D<id>-<hub1>-<hub2>`, the connection it is crossing.

### Benchmarks (`make benchmark`)

| Map                    | Drones | Turns | Optimum |
|------------------------|:------:|:-----:|:-------:|
| Easy 01 Linear Path    | 2      | 4     | 4       |
| Easy 02 Simple Fork    | 4      | 4     | 4       |
| Easy 03 Basic Capacity | 4      | 4     | 4       |
| Medium 01 Dead End Trap| 5      | 8     | 8       |
| Medium 02 Circular Loop| 6      | 10    | 10      |
| Medium 03 Priority Puzzle | 5   | 6     | 6       |
| Hard 01 Maze Nightmare | 8      | 13    | 13      |
| Hard 02 Capacity Hell  | 12     | 16    | 16      |
| Hard 03 Ultimate Challenge | 15 | 26    | 26      |
| Challenger 01 The Impossible Dream | 25 | 43 | 43 |

Every map that ships with the subject reaches its optimum, including the bonus
challenger map.

## Algorithm and Implementation

The program works in three stages. The first two run once, when a map is
loaded. The third runs every turn.

### 1. Parsing and validation (`map_parser/map_checker.py`)

`map_creator` reads the file line by line inside a context manager. Each entity
is a **Pydantic model** (`Hub`, `Connection`, `Drone`, `Map`), so types, ranges
and custom rules are checked when the object is built. The `@model_validator`
methods check hub names, colors, zones, duplicated connections and duplicated
hubs. Every connection is added to the `links` list of both of its hubs, which
builds the adjacency list the pathfinder uses.

### 2. Path search and selection (`pathfinder/`)

**Enumeration.** `get_path_recursive` runs a depth-first search from
`start_hub` and records every *simple* path (no hub visited twice) that reaches
`end_hub`. Blocked hubs, already-visited hubs and hops with zero capacity are
pruned. Each path accumulates three values:

- `turns`: 1 per hop, 2 when the hop enters a `restricted` hub.
- `priority`: the number of `priority` hubs on the path.
- `moving`: the bottleneck, the smallest `max_link_capacity` or `max_drones`
  along the path. It is the number of drones the path can carry at once.

Connections are bidirectional, but they are stored as declared. Each `Path`
therefore keeps a `swap` flag per link that records whether the drones cross it
in reverse.

**Ranking** (`path_organizer.order_paths`). Paths are sorted by the throughput
ratio `moving / turns` (descending), then by `priority` (descending). A short,
wide path comes first, and priority zones break ties.

**Selection.** Only the first `max_paths` paths are kept:

```
max_paths = 1 + Σ min(link capacity, neighbour max_drones)   for each link leaving start_hub
```

The start hub can never send out more drones per turn than that, so extra paths
would only add overhead.

**De-duplication** (`_remove_double`). Connections that already belong to the
main (best) path are removed from every secondary path. A secondary path is then
only the *branch* where it leaves the main path. The simulation never processes
the same connection twice in one turn.

### 3. Turn simulation (`map_parser/movement.py`)

`step_forward` computes one turn:

1. The links of the main path are processed **from the end hub back to the
   start**. Drones near the goal move first and free their space within the
   same turn, so a single-file column advances one step per turn, as the
   subject requires.
2. For each link, `_conn_changes` moves every drone it can:
   - **Normal or priority destination.** A drone moves from the previous hub to
     the next hub if the next hub has room and the link has not reached its
     `max_link_capacity` for this turn. `drones_passed[turn]` counts the
     crossings.
   - **Restricted destination.** This happens in two phases. Drones already on
     the connection arrive at the hub, which frees the connection. Then new
     drones enter the connection, but only if the connection has room and
     enough capacity is reserved in the hub for the next turn. `Hub.incoming`
     tracks those reservations, so a drone in transit can never get stuck.
3. When a main-path link touches a hub that a secondary path also uses, the
   links of that secondary branch are processed as well. They run from the
   point where the branch rejoins the main path back to the point where it
   splits off. This is how drones spread over several paths in parallel.
4. Each drone stores `move_turn = turn + 1` when it moves, so no drone moves
   twice in one turn.
5. If no drone moved, a `MovementError` is raised. This catches deadlocks and
   prevents infinite loops.

### Caching and history

`Map.move(turn)` keeps a deep-copied **snapshot** of the map for every turn it
computes. Going back (**Prev.**) or replaying a turn already computed is a
dictionary lookup. Only new turns are simulated. The paths are computed once
per map and never recalculated.

### Complexity

| Step           | Cost                                                                     |
|----------------|--------------------------------------------------------------------------|
| Parsing        | O(H + C) for H hubs and C connections                                    |
| Path search    | O(number of simple paths). This is exponential in the worst case, but the search is pruned by blocked hubs, visited hubs and zero-capacity hops |
| Ranking        | O(P log P) for P paths found                                             |
| One turn       | O(L × D) for L links on the selected paths and D drones                  |
| Memory         | O(T × (H + C + D)) for the T turn snapshots                              |

The number of drones affects only the per-turn cost and the number of turns.
The path search does not depend on it, so the program handles large drone
counts well.

## Visual Representation

The subject asks for colored terminal output or a GUI. Fly-In provides both.

### Graphical interface (Tkinter)

- **Home screen.** One frame per level and one button per map. Maps are parsed
  only when their button is clicked. If a map is invalid, its button is
  disabled, so a broken file never stops you from testing the others.
- **Map canvas.** Hubs are drawn at their grid coordinates in their own color.
  Text is white on black hubs, and hubs whose color Tk does not know are drawn
  white. Each hub shows its name and `drones/max_drones`. Each connection is a
  line labeled with the number of drones crossing it, which makes transit
  toward restricted zones visible.
- **Hover tooltips.** Hovering over a hub highlights it in cyan and shows its
  capacity, zone, color and the IDs of the drones inside. Hovering over a
  connection highlights it in red and shows its capacity and the drones on it.
- **Controls.** **Next** and **Prev.** step one turn forward or back. **Play**
  runs the simulation automatically, one turn every 700 ms, and **Pause** stops
  it. Buttons turn on and off with the state: Prev. is disabled at turn 0, and
  Next and Play are disabled once every drone has arrived. A **Turn** counter
  shows the current turn.
- **Large maps.** The canvas is capped to the size of the screen, with
  horizontal and vertical scrollbars and mouse-wheel scrolling (hold Shift to
  scroll sideways).
- **Errors.** A parsing error, a map with no path or a deadlock opens a popup
  with the message, which is also printed to the terminal with its traceback.
  **Continue** returns to the home screen.
- **Menu.** **Home** goes back to the map list, and **Quit** closes the
  application.

### Terminal output

Each turn prints one line in the format the subject requires. Each move is
colored with the destination hub's color when colorama supports it. Errors are
printed in red.

Together, the two views make the algorithm easy to follow. You can watch drones
split across parallel branches, queue at a bottleneck or wait on a restricted
link, step back to inspect an earlier turn, and check the official output
format in the terminal.

## Resources

- [Python documentation: `tkinter`](https://docs.python.org/3/library/tkinter.html)
  and the [TkDocs tutorial](https://tkdocs.com/tutorial/)
- [Pydantic documentation](https://docs.pydantic.dev/): models and validators
- [pandas documentation](https://pandas.pydata.org/docs/): `DataFrame.sort_values`
- [colorama](https://pypi.org/project/colorama/): colored terminal output
- [uv documentation](https://docs.astral.sh/uv/)
- [mypy](https://mypy.readthedocs.io/) and [flake8](https://flake8.pycqa.org/)
- Depth-first search: [Wikipedia](https://en.wikipedia.org/wiki/Depth-first_search)
- Maximum flow and edge-disjoint paths:
  [Edmonds–Karp](https://en.wikipedia.org/wiki/Edmonds%E2%80%93Karp_algorithm)
  and [Suurballe's algorithm](https://en.wikipedia.org/wiki/Suurballe%27s_algorithm),
  background on sending many units through a capacity-limited graph

### AI usage

- This README was drafted with an AI assistant (Claude) from the source code and
  the subject, then reviewed.
- *TODO: describe any other tasks and parts of the project where AI was used.*
