"""Find the levels and maps in the maps directory."""
from typing import List, Dict
import pathlib
from pydantic import BaseModel, Field
from colorama import Style, Fore
import os
import traceback


C_RED = Fore.RED
C_CLEAR = Style.RESET_ALL


class Level(BaseModel):
    """Group of maps from the same directory."""

    name: str = Field(...,
                      description="The name of the level")
    maps_amount: int = Field(default=0,
                             description="The amount of maps this level has.")
    maps: Dict[str, str] = Field(...,
                                 description="Dict with maps name."
                                 "Raw as key, pretty as value")

    def __init__(self, name: str, maps: Dict[str, str]) -> None:
        """Create a level with its name and maps.

        Args:
            name: Level name.
            maps: Map file names as keys, pretty names as values.
        """
        super().__init__(name=name, maps_amount=len(maps), maps=maps)


def get_maps(location: str) -> List[Level]:
    """Find the levels in location, with their maps.

    Each directory is a level and each .txt file in it is a map.

    Args:
        location: Root directory of the maps.

    Returns:
        The levels found.

    Raises:
        PermissionError: If location can't be read.
        TypeError: If location isn't a directory.
        Exception: If the levels can't be created.
    """
    try:
        parent_dir = pathlib.Path(location)
        if not os.access(parent_dir, os.R_OK):
            raise PermissionError(
                f"{C_RED}Cannot access '{location}' directory.{C_CLEAR}")
        if not parent_dir.is_dir():
            raise TypeError(
                f"{C_RED}'{location}' isn't a directory.{C_CLEAR}")
        maps_path = [map for map in parent_dir.rglob("*.txt") if map.is_file()]

    except Exception as err:
        raise err

    try:
        levels: Dict[str, Dict[str, str]] = {}
        for map in maps_path:
            if map.parent.name not in levels.keys():
                levels[map.parent.name] = {}
            name = map.name[:map.name.rfind(".")].replace("_", " ")
            levels[map.parent.name][map.name] = name.title()

        levels_list: List[Level] = []
        for level, maps in levels.items():
            levels_list.append(Level(level, maps))

    except Exception as err:
        raise Exception(f"{C_RED}Creating levels: {err}"
                        f"{C_CLEAR}\n\n{traceback.format_exc()}")

    return levels_list
