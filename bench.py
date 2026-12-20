#!.venv/bin/python3.10
import src
import contextlib
import os


if __name__ == "__main__":
    try:
        levels = src.get_maps("maps")
        print("Benchmark of all maps...")
        for level in levels:
            print(f"Level: {level.name}")
            for location, pretty_name in level.maps.items():
                try:
                    map = src.map_creator(location, "maps")
                    # Block stdout with the drone movements
                    with (
                        open(os.devnull, "w") as devnull,
                        contextlib.redirect_stdout(devnull),
                    ):
                        while map.end_hub.drones_in != map.total_drones:
                            map.move(map.turn + 99)
                    print(f"\tMap '{map.name}': {map.turn} turns")
                except Exception as err:
                    print(f"\tMap '{pretty_name}' ERROR: {err}")

    except Exception as err:
        print(f"Error benchmarking the maps: {err}")
