from .map_checker import Map, Connection


def _run_conn_changes(conn: Connection, turn: int) -> None:
    """

    """
    prev_hub, next_hub = conn.hubs[0], conn.hubs[1]
    # If drones in connection (next_hub is restricted).
    if conn.drone_count:
        pop_count = 0
        # Move from connection to next_hub.
        for i in range(conn.drone_count):
            if next_hub.max_drones > next_hub.drone_count:
                popped = conn.pop_drone(turn, i - pop_count)
                # If drone can be moved
                if popped:
                    next_hub.put_drone(popped, turn)
                    next_hub.drones_coming -= 1
                    pop_count += 1
            else:
                print("Hub can't fit the drone from the "
                      "connection. This shouldn't happen.")
                break
        pop_count = 0
        # Move from prev_hub to connection.
        for i in range(prev_hub.drone_count):
            # Checks if connection and hub can support the drone
            if (
                conn.max_drones > conn.drone_count
                and next_hub.max_drones > conn.drone_count
                and next_hub.drones_coming < next_hub.max_drones
            ):
                popped = prev_hub.pop_drone(turn, i - pop_count)
                if popped:
                    conn.put_drone(popped, turn)
                    next_hub.drones_coming += 1
                    pop_count += 1
            else:
                break

    # If hub is normal and prev_hub has drones, move to the next.
    elif prev_hub.drone_count:
        pop_count = 0
        for i in range(prev_hub.drone_count):
            if (next_hub.max_drones > next_hub.drone_count):
                popped = prev_hub.pop_drone(turn, i - pop_count)
                if popped:
                    next_hub.put_drone(popped, turn)
                    pop_count += 1
            else:
                break


def step_forward(map: Map) -> Map:
    """
    Do a turn on the drones movement
    """
    try:
        #restricted not working on the challenger
        turn = map.turn
        main_path = map.paths[0]
        main_names = [main_path.links[0].names[0]]
        for conn in main_path.links:
            main_names.append(conn.names[1])
        # Name of hubs on secondary paths
        other_hubs = []
        for path in map.paths[1:]:
            other_hubs += path.hub_names
        conns = reversed(main_path.links)
        for conn in conns:
            # Decides if uses prev or next hub to compare names
            _run_conn_changes(conn, turn)
            # If the 1st hub has another path, runs the other paths
            if any(name in other_hubs for name in conn.names):
                print("  conn hubs name is on a secondary path")
                for other in map.paths[1:]:
                    i = len(other.links) - 1
                    start_flag = False
                    while i >= 0:
                        # If the next hub of main is other's next hub, start
                        if any(name in other.links[i].names
                               for name in conn.names):
                            start_flag = True
                        elif other.links[i].names[0] in main_names:
                            start_flag = False
                        if start_flag:
                            # If the prev hub of main is other's prev hub, stop
                            _run_conn_changes(other.links[i], turn)
                        i -= 1

        map.turn += 1
        return map

    except Exception as err:
        raise Exception(f"While stepping forward: {err}\n")
