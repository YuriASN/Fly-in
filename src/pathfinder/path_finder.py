"""Find every path from the start hub to the end hub."""
from map_parser import Hub, Connection
from typing import List
from pydantic import Field, BaseModel, ValidationError
import traceback
from colorama import Style, Fore


C_RED = Fore.RED
C_CLEAR = Style.RESET_ALL


class Path(BaseModel):
    """Connections from the start hub to the end hub, with their stats."""

    links: List[Connection] = Field(
        ..., description="List of valid connections "
        "connecting start_hub to end_hub")
    swap: List[bool] = Field(default=[],
                             description="Boolean telling if that connection "
                             "works the other way around")
    turns: int = Field(
        ..., description="Total amount of turns a drone need to go through "
        "this path")
    moving: int = Field(
        ..., description="Max amount of drones that the path can move at once")
    priority: int = Field(
        ..., description="Amount of priority hubs on this path")
    hub_names: List[str] = Field(default=[],
                                 description="Name of all Hubs on the path")

    def __init__(self, start: str, links: List[Connection], turns: int,
                 moving: int, priority: int) -> None:
        """Create a path from start and record the direction of each link.

        Args:
            start: Name of the hub where the path starts.
            links: Connections from start to the end hub, in order.
            turns: Turns a drone needs to go through the path.
            moving: Max drones the path can move at once.
            priority: Amount of priority hubs on the path.

        Raises:
            ValidationError: If a field has an invalid value.
        """
        super().__init__(
            links=links,
            turns=turns,
            moving=moving,
            priority=priority,
        )
        for _ in links:
            self.swap.append(False)
        self.hub_names = [links[0].hubs[0].name, links[0].hubs[1].name]
        if self.hub_names[0] != start:
            self.hub_names = [links[0].hubs[1].name, links[0].hubs[0].name]
            self.swap[0] = True
        for i, link in enumerate(links[1:]):
            if self.hub_names[-1] == link.names[1]:
                self.swap[i + 1] = True
                self.hub_names.append(link.names[0])
            else:
                self.hub_names.append(link.names[1])

        self.hub_names += [link.hubs[1].name for link in links]


def get_path_recursive(hub: Hub, start: str, end: str, all_paths: List[Path],
                       conns: List[Connection], turns: int = 0,
                       priority: int = 0, moving: int = -1) -> List[Path]:
    """Find all the paths from hub to end.

    It searches recursively, skipping blocked hubs and hubs already on the
    path, until the end hub is found.

    Args:
        hub: The hub to search from.
        start: Name of the hub where the paths start.
        end: Name of the hub where the paths end.
        all_paths: The paths found so far.
        conns: The connections of the current path.
        turns: Turns needed to get to hub.
        priority: Priority hubs passed to get to hub.
        moving: Max drones the current path can move at once. -1 if there
            are no connections yet.

    Returns:
        all_paths with the new paths found.

    Raises:
        Exception: If a path can't be created.
    """
    try:
        for link in hub.links:
            turns_add = 1
            priority_add = 0
            if link.hubs[0].name == hub.name:
                next_hub = link.hubs[1]
            else:
                next_hub = link.hubs[0]
            # If any of the passed links has the next hub
            if any(next_hub.name in conn.names for conn in conns):
                continue
            if next_hub.zone == "blocked":
                continue
            elif next_hub.zone == "restricted":
                turns_add += 1
            elif next_hub.zone == "priority":
                priority_add = 1
            if moving == -1:
                moving_new = min(link.max_drones, next_hub.max_drones)
            else:
                moving_new = min(
                    [link.max_drones, next_hub.max_drones, moving]
                )
            if moving_new == 0:
                continue
            conns.append(link)

            if next_hub.name == end:
                all_paths.append(
                    Path(start, links=list(conns), turns=turns + turns_add,
                         moving=moving_new, priority=priority + priority_add))
                conns.pop()
                continue
            else:
                all_paths = get_path_recursive(
                    next_hub, start, end, all_paths, conns, turns + turns_add,
                    priority + priority_add, moving_new)
                conns.pop()

        return all_paths

    except ValidationError as err:
        raise Exception(f"{C_RED}Getting path from map:\n"
                        f"\t{err}{C_CLEAR}") from err
    except Exception as err:
        raise Exception(f"{C_RED}Getting path from map:\n"
                        f"\t{err}{C_CLEAR}\n\n{traceback.format_exc()}")


def get_path(start: Hub, end: str, all_paths: List[Path],
             conns: List[Connection]) -> List[Path]:
    """Find the best paths from start to end, ordered.

    The amount of paths is limited by how many drones can leave start.

    Args:
        start: The hub where the paths start.
        end: Name of the hub where the paths end.
        all_paths: Paths already found, usually empty.
        conns: Connections already on the path, usually empty.

    Returns:
        The paths, ordered by turns and priority.

    Raises:
        Exception: If the paths can't be found or ordered.
    """
    max_paths = 1
    for link in start.links:
        max_paths += min(link.max_drones, link.hubs[1].max_drones)
    all_paths = get_path_recursive(start, start.name, end, all_paths, conns)
    from .path_organizer import order_paths
    return order_paths(all_paths, max_paths)
