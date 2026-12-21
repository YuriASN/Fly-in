#!.venv/bin/python3.10
"""Run a map or directory passed as parameter without the graphical interface.
"""
from map_parser import get_maps, map_creator
from sys import argv


if __name__ == "__main__":
    try:
        if not len(argv) == 2:
            raise ValueError("More than one argument was provided.")
        levels = get_maps(argv[1])
        for level in levels:
            if level.name:
                print(f"Level: {level.name}")
            for location, pretty_name in level.maps.items():
                try:
                    map = map_creator(location, "maps")
                    print(f"\tMap '{map.name}':")
                    while map.end_hub.drone_count != map.total_drones:
                        map.move(map.turn + 99)
                    print(f"\t{map.turn} turns")
                except (Exception, BaseException) as err:
                    print(f"\tMap '{pretty_name}' ERROR: {err}")

    except Exception as err:
        print(f"Error running the maps: {err}")
