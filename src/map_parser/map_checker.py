"""Create a map with all its items from a map file."""
from __future__ import annotations
from pydantic import (
    BaseModel, Field, model_validator, ValidationError, TypeAdapter)
from typing import Any, List, Tuple, Optional, Dict, Literal
from colorama import Style, Fore
from collections import Counter
from pathlib import Path
from abc import ABC
import traceback


C_RED = Fore.RED
C_CLEAR = Style.RESET_ALL
Zones = Literal["normal", "restricted", "priority", "blocked"]


class DuplicatedError(BaseException):
    """Raised when a value that must be unique is duplicated."""


class Coordinates(BaseModel):
    """A pair of x and y values."""

    x: int = 0
    y: int = 0


class MapSnapshot(BaseModel):
    """Copy of the hubs and connections of a map at a turn."""

    turn: int
    start_hub: Hub
    end_hub: Hub
    hubs: List[Hub]
    connections: List[Connection]

    def __init__(self, turn: int, start_hub: Hub, end_hub: Hub,
                 hubs: List[Hub], connections: List[Connection]) -> None:
        """Save the state of the map at a turn.

        Args:
            turn: The turn of the snapshot.
            start_hub: Copy of the start hub.
            end_hub: Copy of the end hub.
            hubs: Copies of the other hubs.
            connections: Copies of the connections.

        Raises:
            Exception: If the snapshot can't be created.
        """
        try:
            super().__init__(
                turn=turn,
                start_hub=start_hub,
                end_hub=end_hub,
                hubs=hubs,
                connections=connections
                )
        except Exception as err:
            raise Exception(f"Creating map snapshot: {err}")


class Drone(BaseModel):
    """A drone that travels from the start hub to the end hub."""

    move_turn: int = Field(
        default=0, description="The turn when it can leave the connection")
    next_hub: Optional["Hub"] = Field(
        default=None, description="Next hub it'll go to, when on a link")
    location: str = Field(..., description="Name of the drone's location")
    id: int = Field(..., description="Id number of the drone")

    def __init__(self, location: Hub | Connection, id: int) -> None:
        """Create a drone at location.

        Args:
            location: The hub or connection where the drone is.
            id: Id number of the drone.
        """
        super().__init__(location=location.name, id=id)


class DroneHandlers(ABC, BaseModel):
    """Base for the places that hold drones: hubs and connections."""

    name: str = Field(
        ..., description="Name of the hub/connection")
    max_drones: int = Field(
        default=1, ge=0, description="Max of drones it supports")
    drones_in: List[Drone] = Field(
        default=[], description="Current drones on it")
    drone_count: int = Field(
        default=0, description="The amount of drones on it")

    def __init__(self, **data: Any) -> None:
        """Create the model from the given fields.

        Args:
            **data: The values of the fields.

        Raises:
            ValidationError: If a field has an invalid value.
        """
        BaseModel.__init__(self, **data)

    def put_drone(self, drone: Drone, turn: int) -> str:
        """Add a drone to it.

        Args:
            drone: The drone to add.
            turn: The current turn. The drone can leave on the next one.

        Returns:
            The move as 'D<id>-<name>'.

        Raises:
            ValueError: If it's already full.
            Exception: If the drone can't be added.
        """
        if self.max_drones == self.drone_count:
            raise ValueError(f"{self.name} is already full!")
        try:
            drone.move_turn = turn + 1
            self.drones_in.append(drone)
            self.drone_count += 1

            return f"D{drone.id}-{self.name}"
        except Exception as err:
            raise Exception(f"Putting drone at '{type(self)}':\n\t{err}")

    def pop_drone(self, turn: int, index: int = 0) -> Drone | None:
        """Remove the drone at index if it can move this turn.

        Args:
            turn: The current turn.
            index: Position of the drone in drones_in.

        Returns:
            The drone removed, or None if it can't move yet.

        Raises:
            ValueError: If there are no drones.
            Exception: If the drone can't be removed.
        """
        if not self.drone_count:
            raise ValueError(f"No drone to pop on the '{type(self)}'.")
        try:
            if self.drones_in[index].move_turn <= turn:
                self.drone_count -= 1
                return self.drones_in.pop(index)
            return None
        except Exception as err:
            raise Exception(f"Removing drone from '{type(self)}':\n\t{err}")

    def tt_output(self) -> str:
        """Build the text shown on the tooltip.

        Returns:
            The max drones, the zone and color for hubs, and the drones on it.

        Raises:
            Exception: If the text can't be built.
        """
        try:
            drones_names = ""
            hub_data = ""
            if self.drone_count:
                drones_names = (
                    "\n" + " ".join(f"D{each.id}" for each in self.drones_in))
            if isinstance(self, Hub):
                hub_data = f"\nZone: {self.zone}\nColor: {self.color}"
            output = f"Max drones: {self.max_drones}{hub_data}{drones_names}"

        except Exception as err:
            raise Exception(
                f"While getting tooltip output from {self.name}: {err}")

        return output


class Hub(DroneHandlers):
    """A point of the map where drones can stop."""

    zone: Zones = Field(
        default="normal", description="The type of the zone")
    x: int = Field(
        ..., description="X coordinate of the hub")
    y: int = Field(
        ..., description="Y coordinate of the hub")
    color: str = Field(
        ..., description="Color to representate the hub")
    links: List["Connection"] = Field(
        default=[], description="The connections this Hub has outgoing")
    incoming: int = Field(default=0,
                          description="How many drones are on a "
                          "connection ready to come on the next turn.")

    def __init__(self, name: str, x: int, y: int, color: str,
                 max_drones: int = 1, zone: Zones | None = None) -> None:
        """Create a hub.

        Args:
            name: Name of the hub.
            x: X coordinate of the hub.
            y: Y coordinate of the hub.
            color: Color to show the hub with.
            max_drones: Max drones it supports.
            zone: Type of the zone. None means normal.

        Raises:
            ValidationError: If a field has an invalid value.
        """
        super().__init__(name=name, x=x, y=y, color=color,
                         max_drones=max_drones)
        if zone:
            self.zone = zone

    def put_drone(self, drone: Drone, turn: int) -> str:
        """Add a drone to the hub.

        Args:
            drone: The drone to add.
            turn: The current turn. The drone can leave on the next one.

        Returns:
            The move as 'D<id>-<name>', colored with the hub color if it's a
            terminal color.

        Raises:
            ValueError: If the hub is already full.
            Exception: If the drone can't be added.
        """
        base = super().put_drone(drone, turn)
        color = getattr(Fore, self.color.upper(), None)
        if type(color) is str:
            base = f"{color}{base}{Style.RESET_ALL}"
        return base

    @model_validator(mode="after")
    def validade_hub(self) -> "Hub":
        """Check the name, color and zone of the hub.

        Returns:
            The hub itself.

        Raises:
            ValueError: If the name has dashes or spaces, the color has spaces
                or the zone isn't valid.
        """
        all_zones = ["normal", "restricted", "priority", "blocked"]
        name = self.name
        if "-" in name:
            raise ValueError(
                f"Name '{name}' contains dashes.")
        if any(c.isspace() for c in name):
            raise ValueError(f"Name '{name}' has spaces.")
        if any(c.isspace() for c in self.color):
            raise ValueError(f"{name}'s color '{self.color}' isn't valid.")
        if self.zone not in all_zones:
            raise ValueError(f"{name}'s zone '{self.zone}' isn't valid.")

        return self


class Connection(DroneHandlers):
    """A link between two hubs that drones fly through."""

    names: List[str] = Field(
        ..., min_length=2, max_length=2, description="Names of both hubs")
    hubs: List[Hub] = Field(
        ..., min_length=2, max_length=2,
        description="Tuple with the 2 hubs connected")
    drones_passed: List[int] = Field(
        default=[], description="Matrix for drones_passed[turn] = value")

    def __init__(self, names: List[str], hubs: Tuple[Hub, Hub],
                 max_drones: int = 1) -> None:
        """Create a connection between two hubs.

        Args:
            names: Names of both hubs.
            hubs: The two hubs connected.
            max_drones: Max drones it supports at once.

        Raises:
            ValidationError: If a field has an invalid value.
        """
        super().__init__(name="-".join(names), names=names, hubs=hubs,
                         max_drones=max_drones)

    @model_validator(mode="after")
    def conn_validate(self) -> "Connection":
        """Check there's only one connection between the two hubs.

        Returns:
            The connection itself.

        Raises:
            DuplicatedError: If the hubs are already connected.
        """
        hub1_links = [
            "_".join(sorted(link.names)) for link in self.hubs[0].links]
        hub2_links = [
            "_".join(sorted(link.names)) for link in self.hubs[1].links]
        if len(set(hub1_links)) != len(hub1_links) or \
           len(set(hub2_links)) != len(hub2_links):
            raise DuplicatedError(
                            "There's more than one connection in between "
                            f"'{self.hubs[0].name}' and '{self.hubs[1].name}'")

        return self

    def add_to_hub(self) -> None:
        """Add the connection to the links of both hubs."""
        self.hubs[0].links.append(self)
        self.hubs[1].links.append(self)


# Rebuild Hub model with Connection
Hub.model_rebuild()


class Map(BaseModel):
    """A map with its hubs, connections, drones and paths."""

    level: str = Field(..., description="Level of the map")
    name: str = Field(..., description="Name of the map")
    file: str = Field(..., description="File location of the map")
    drones: List[Drone] = Field(..., description="All drones on the map")
    start_hub: Hub = Field(..., description="Hub where all the drones start")
    end_hub: Hub = Field(..., description="Goal hub for the drones")
    hubs: List[Hub] = Field(..., description="All the other hubs on the map")
    connections: List[Connection] = Field(
        ..., min_length=1, description="All the connections on the map")
    turn: int = Field(default=0, description="Current turn")
    grid_size: Coordinates = Field(default_factory=Coordinates,
                                   description="Size of the grid")
    total_drones: int = Field(..., ge=1,
                              description="Total amount of drones on this map")
    paths: List[Any] = Field(
        default=[], description="All the available paths on the map")

    def __init__(self, name: str, file: str, level: str, nb_drones: int,
                 start_hub: Hub, end_hub: Hub, hubs: List[Hub],
                 connections: List[Connection]) -> None:
        """Create the map and put all the drones on the start hub.

        Args:
            name: Name of the map.
            file: File name of the map.
            level: Level of the map.
            nb_drones: Amount of drones on the map.
            start_hub: Hub where all the drones start.
            end_hub: Goal hub for the drones.
            hubs: All the other hubs.
            connections: All the connections.

        Raises:
            ValidationError: If a field has an invalid value.
            DuplicatedError: If two hubs have the same name.
        """
        super().__init__(name=name, file=file, level=level, hubs=hubs,
                         total_drones=nb_drones, connections=connections,
                         start_hub=start_hub, end_hub=end_hub,
                         drones=[
                             Drone(start_hub, i + 1)
                             for i in range(nb_drones)])
        self.start_hub.drones_in = self.drones
        self.start_hub.drone_count = nb_drones
        self._fix_coordinates()

    @model_validator(mode="after")
    def validate_map(self) -> "Map":
        """Clear the level name of root maps and check for duplicated hubs.

        Returns:
            The map itself.

        Raises:
            DuplicatedError: If two hubs have the same name.
        """
        # Validate the level
        if self.level == "maps":
            self.level = ""
        # Validate Hub duplicated names
        duplicates = [
            name
            for name, count in Counter(item.name for item in self.hubs).items()
            if count > 1
        ]
        if duplicates:
            raise DuplicatedError(f"The {duplicates} are duplicated hubs!")

        return self

    def _fix_coordinates(self) -> None:
        """Shift hub coordinates to be non-negative and set the grid size.

        Raises:
            Exception: If the coordinates can't be fixed.
        """
        try:
            x = min(self.start_hub.x, self.end_hub.x)
            y = min(self.start_hub.y, self.end_hub.y)
            max_x, max_y = 0, 0
            for hub in [*self.hubs, self.start_hub, self.end_hub]:
                x = min(hub.x, x)
                y = min(hub.y, y)
                max_x = max(hub.x, max_x)
                max_y = max(hub.y, max_y)
            if x or y:
                for hub in [*self.hubs, self.start_hub, self.end_hub]:
                    hub.x = hub.x + (x * -1)
                    hub.y = hub.y + (y * -1)
                max_x = max_x + (x * -1)
                max_y = max_y + (y * -1)
            self.grid_size.x = max_x + 1
            self.grid_size.y = max_y + 1

        except Exception as err:
            raise Exception(f"Fixing coordinates: {err}") from err

    def move(self, go_turn: int) -> None:
        """Move the map to go_turn.

        Saved turns are loaded from their snapshot. New turns are done one
        step at a time and saved.

        Args:
            go_turn: The turn the map has to be on.

        Raises:
            MovementError: If no drone could move on a turn.
            Exception: If the turn is negative, the map has no paths or the
                move fails.
        """
        try:
            if go_turn < 0:
                raise ValueError(
                    f"Turn value '{go_turn}' is invalid.")
            if not self.paths:
                raise ValueError(
                    "Moving the map, no 'paths' provided."
                )

            # If it's first call creates the snapshot of turn 0
            if not hasattr(self, "_snapshots"):
                self._snapshots = {self.turn: MapSnapshot(
                    self.turn,
                    self.start_hub.model_copy(deep=True),
                    self.end_hub.model_copy(deep=True),
                    [hub.model_copy(deep=True) for hub in self.hubs],
                    [conn.model_copy(deep=True) for conn in self.connections]
                )}

            if go_turn == self.turn:
                return

            # If turn exists on a snapshot, just use it.
            if go_turn in self._snapshots.keys():
                self.turn = self._snapshots[go_turn].turn
                self.start_hub = self._snapshots[go_turn].start_hub
                self.end_hub = self._snapshots[go_turn].end_hub
                self.hubs = self._snapshots[go_turn].hubs
                self.connections = self._snapshots[go_turn].connections
                return

            # Call step forward to move the drones to the turn
            from .movement import step_forward
            if go_turn > self.turn:
                while (
                    go_turn != self.turn
                    and self.end_hub.drone_count != self.total_drones
                ):
                    self = step_forward(self)
                    self._snapshots.update(
                        {self.turn: MapSnapshot(
                            self.turn,
                            self.start_hub.model_copy(deep=True),
                            self.end_hub.model_copy(deep=True),
                            [hub.model_copy(deep=True)
                             for hub in self.hubs],
                            [conn.model_copy(deep=True)
                             for conn in self.connections]
                             )})
            else:
                raise ValueError(f"Turn {go_turn} should be on the snapshot!")

        except Exception as err:
            raise Exception(f"Moving the map: {err}")


def map_creator(map_file_name: str, root: str) -> Map:
    """Read a map file and create its Map, with its paths.

    Args:
        map_file_name: File name of the map.
        root: Root directory of all the maps.

    Returns:
        The map created.

    Raises:
        FileNotFoundError: If the file isn't found inside root.
        Exception: If the file has invalid data.
    """
    def hub_factory(value: str, nb_drones: int,
                    start_or_end: bool = False) -> Hub:
        """Create the Hub described by a hub line.

        Args:
            value: The line, without the key.
            nb_drones: Amount of drones on the map.
            start_or_end: True for the start and end hubs, which hold all
                the drones.

        Returns:
            The hub created.

        Raises:
            Exception: If the line has invalid data.
        """
        try:
            _zone_adapter: TypeAdapter[Zones] = TypeAdapter(Zones)
            zone = _zone_adapter.validate_python("normal")
            zone_flag = False
            name, x, y = value.split(" ")[:3]
            color = ""
            max_drones: int | None = None
            if value.find("[") != -1:
                values = value[value.find("[") + 1:value.rfind("]")].split(" ")
                for each in values:
                    if each.startswith("zone"):
                        if zone_flag:
                            raise DuplicatedError(
                                f"On hub '{name}' zone is duplicated!")
                        raw_zone = each.split("=")[1]
                        zone = _zone_adapter.validate_python(raw_zone)
                        zone_flag = True
                    elif each.startswith("color"):
                        if color:
                            raise DuplicatedError(
                                f"On hub '{name}' color is duplicated!")
                        color = each.split("=")[1]
                    elif each.startswith("max_drones"):
                        if max_drones is not None:
                            raise DuplicatedError(
                                f"On hub '{name}' max_drones is duplicated!")
                        max_drones = int(each.split("=")[1])
                    else:
                        raise KeyError(
                            f"'{each.split('=')[0]}' isn't a valid "
                            "metadata for a hub!")
            if not color:
                color = "none"
            if start_or_end:
                max_drones = nb_drones
            elif max_drones is None:
                max_drones = 1
            hub = Hub(name, int(x), int(y), color, max_drones, zone)

        except (ValidationError, DuplicatedError) as err:
            raise Exception(f"Error validating hub: {err}")
        except Exception as err:
            raise Exception(f"Getting data for a hub: {err}")

        return hub

    def connection_factory(
            value: str, start: Hub, end: Hub, hubs: List[Hub]) -> Connection:
        """Create the Connection described by a connection line.

        The connection is also added to both hubs.

        Args:
            value: The line, without the key.
            start: The start hub.
            end: The end hub.
            hubs: All the other hubs.

        Returns:
            The connection created.

        Raises:
            Exception: If the line has invalid data.
        """
        try:
            max_drones = 1
            if value.find("[") != -1:
                metadata = value[value.find("[") + 1:value.rfind("]")]
                value = value[:value.find(" ")]
                if not metadata.startswith("max_link_capacity"):
                    raise KeyError(f"'{metadata.split('=')[0]}' isn't a valid "
                                   "metada for a connection!")
                max_drones = int(metadata.split("=")[1])
            points = value.split("-")
            if points[0] == points[1]:
                raise ValueError("Connection is in and out of the same hub "
                                 f"'{points[0]}'")
            objects_by_name: Dict[str, Hub] = {
                obj.name: obj for obj in [*hubs, start, end]}
            hub1 = objects_by_name.get(points[0])
            hub2 = objects_by_name.get(points[1])
            if not hub1:
                raise ValueError(f"hub '{points[0]}' doesn't exist.")
            if not hub2:
                raise ValueError(f"hub '{points[1]}' doesn't exist.")
            conn = Connection(value.split("-"), (hub1, hub2), max_drones)
            conn.add_to_hub()

        except (ValidationError, DuplicatedError) as err:
            raise Exception(f"Error validating hub: {err}")
        except Exception as err:
            raise Exception(f"Getting data for a connection: {err}")
        return conn

    files = Path(root).rglob(map_file_name)
    map_file = next(files, None)
    if not map_file:
        raise FileNotFoundError(f"'{map_file_name}' isn't a valid file.")

    try:
        hubs: List[Hub] = []
        connections: List[Connection] = []
        with map_file.open("r") as file:
            # Check if first line is nb_drones
            line = file.readline()
            while line.strip().startswith("#") or line.isspace():
                line = file.readline()
            key, value = line.split(":")
            if key == "nb_drones":
                nb_drones = int(value)
                if nb_drones < 1:
                    raise ValueError(
                        f"Number of drones '{nb_drones}' "
                        "isn't greater than 0!"
                    )
            else:
                raise ValueError(f"First key '{key}' should be 'nb_drones'")

            # Retreives the rest of the data
            while True:
                line = file.readline()
                if not line:
                    break
                if line.strip().startswith("#") or line.isspace():
                    continue
                key, value = line.split(":")
                if key == "hub":
                    hubs.append(hub_factory(value.strip(), nb_drones))
                elif key == "start_hub":
                    start_hub: Hub = hub_factory(
                        value.strip(), nb_drones, True)
                elif key == "end_hub":
                    end_hub: Hub = hub_factory(value.strip(), nb_drones, True)
                elif key == "connection":
                    connections.append(
                        connection_factory(value.strip(), start_hub,
                                           end_hub, hubs))
                elif key == "nb_drones":
                    raise DuplicatedError("Key 'nb_drones' is duplicated")
                else:
                    raise KeyError(f"{key} isn't a valid input")
        name = map_file.name[:map_file.name.rfind(".")]
        name = name.replace("_", " ").title()
        map = Map(name, map_file.name, map_file.parent.name, nb_drones,
                  start_hub, end_hub, hubs, connections)

    except (ValidationError, DuplicatedError) as err:
        raise Exception(
            f"{C_RED}Creating map '{map_file.name}': {err}{C_CLEAR}")
    except Exception as err:
        raise Exception(f"{C_RED}Creating map '{map_file.name}': {err}"
                        f"{C_CLEAR}\n\n{traceback.format_exc()}")

    from pathfinder import get_path
    map.paths = get_path(map.start_hub, map.end_hub.name, [], [])

    return map
