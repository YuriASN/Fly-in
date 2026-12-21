#!.venv/bin/python3.10
"""Print how many turns each map takes to finish."""
from map_parser import get_maps, map_creator
import contextlib
import os


if __name__ == "__main__":
    try:
        levels = get_maps("maps")
        print("Benchmark of all maps...")
        for level in levels:
            if level.name not in ["easy", "medium", "hard"]:
                continue
            print(f"Level: {level.name}")
            for location, pretty_name in level.maps.items():
                try:
                    # Block stdout with the drone movements
                    with (
                        open(os.devnull, "w") as devnull,
                        contextlib.redirect_stdout(devnull),
                    ):
                        map = map_creator(location, "maps")
                        while map.end_hub.drone_count != map.total_drones:
                            map.move(map.turn + 99)
                    print(f"\tMap '{map.name}': {map.turn} turns")
                except (Exception, BaseException) as err:
                    print(f"\tMap '{pretty_name}' ERROR: {err}")

    except Exception as err:
        print(f"Error benchmarking the maps: {err}")
