#! .venv/bin python3.10

from .path_finder import Path
from ..map_parser import get_maps, Map
from typing import List, TypedDict
from colorama import Fore, Style
import traceback


class MapData(TypedDict):
    map: Map
    all_paths: List[Path]


def print_hubs_xy(maps: List[Map]) -> None:
    for map in maps:
        print(f"Map: {map.name}")
        print(f"{map.start_hub}: x={map.start_hub.x} y={map.start_hub.y}")
        print(f"{map.end_hub}: x={map.end_hub.x} y={map.end_hub.y}")
        for hub in map.hubs:
            print(f"{hub.name}: x={hub.x} y={hub.y}")
        print()
    print("\n")


def print_hub_links(all_maps: List[Map]) -> None:
    for each in all_maps:
        print(f"In map {each.name}:")
        hubs = [each.start_hub, *each.hubs, each.end_hub]
        for hub in hubs:
            print(f"\thub {hub.name} has {len(hub.links)} links")
    # exit()


def print_paths(paths: List[Path]) -> None:
    for each in paths:
        hub_list = each.links[0].names[0]
        for conn in each.links:
            hub_list += " -> " + conn.names[1]
        print(f"\t({len(each.links)} - {each.priority} - "
              f"{each.moving / each.turns:.3}) {hub_list}")


def print_maps_paths(all_data: List[MapData]) -> None:

    # Print map name and all it's paths
    for map in all_data:
        print(f"Map {map['map'].name} has paths:\n\t", end="")
        print_paths(map["all_paths"])


if __name__ == "__main__":
    try:
        all_data: List[Map] = []
        all_maps = get_maps("maps")
        # print_hub_links(all_maps)
        # print_hubs_xy(all_maps)
        # print_maps_paths(all_data)
        for each in all_data:
            print(f"\n{Fore.GREEN}Map '{each.name}':\n"
                  f"Normal:{Style.RESET_ALL}")
            print_paths(each.paths)
            print("-" * 50)

    except KeyboardInterrupt as interr:
        print(f"{interr}\n\n{traceback.format_exc()}")
    except BaseException as err:
        print(f"{err}\n\n{traceback.format_exc()}")
