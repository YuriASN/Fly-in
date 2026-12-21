"""Move the drones of a map one turn at a time."""
from .map_checker import Map, Connection
from typing import List, Tuple


class MovementError(BaseException):
    """Raised when no drone could move on a turn."""

    def __init__(self) -> None:
        """Create the error for a turn where no drone moved."""
        super().__init__("No drone was moved on this turn!")


def _conn_changes(conn: Connection, turn: int, swap: bool) -> List[str]:
    """Move the drones on a connection for the turn.

    Args:
        conn: Connection to do the drone movements on.
        turn: The current turn of the map.
        swap: True if the drones go from the second hub to the first.

    Returns:
        The drone id followed by where it moved to, for each move.

    Raises:
        Exception: If the drones can't be moved.
    """
    try:
        moves: List[str] = []
        conn.drones_passed.append(0)
        if swap:
            prev_hub, next_hub = conn.hubs[1], conn.hubs[0]
        else:
            prev_hub, next_hub = conn.hubs[0], conn.hubs[1]
        if (
            prev_hub.drone_count == 0
            and next_hub.drone_count == 0
            and conn.drone_count == 0
        ):
            return moves
        # If drones in connection (next_hub is restricted).
        if next_hub.zone == "restricted":
            pop_count = 0
            # Move from connection to next_hub.
            for i in range(conn.drone_count):
                if next_hub.max_drones > next_hub.drone_count:
                    try:
                        popped = conn.pop_drone(turn, i - pop_count)
                        # If drone can be moved
                        if popped:
                            moves.append(next_hub.put_drone(popped, turn))
                    except Exception:
                        continue
                    next_hub.incoming -= 1
                    pop_count += 1
                else:
                    break
            pop_count = 0
            # Move from prev_hub to connection.
            for i in range(prev_hub.drone_count):
                # Checks if connection and hub can support the drone
                if (
                    conn.max_drones > conn.drone_count
                    and next_hub.max_drones > conn.drone_count
                    and next_hub.incoming < next_hub.max_drones
                ):
                    try:
                        popped = prev_hub.pop_drone(turn, i - pop_count)
                        if popped:
                            moves.append(conn.put_drone(popped, turn))
                    except Exception:
                        continue
                    next_hub.incoming += 1
                    pop_count += 1
                else:
                    break

        # If hub is normal and prev_hub has drones, move to the next.
        elif prev_hub.drone_count:
            pop_count = 0
            for i in range(prev_hub.drone_count):
                if (
                    next_hub.max_drones > next_hub.drone_count
                    and conn.drones_passed[turn] < conn.max_drones
                ):
                    try:
                        popped = prev_hub.pop_drone(turn, i - pop_count)
                        if popped:
                            moves.append(next_hub.put_drone(popped, turn))
                            conn.drones_passed[turn] += 1
                    except Exception:
                        continue
                    pop_count += 1
                else:
                    break

        return moves
    except Exception as err:
        raise Exception(f"Moving drones on connection: {err}")


def _right_order(conn: Connection, swap: bool) -> Tuple[str, str]:
    """Get the connection hub names in the direction of the drones.

    Args:
        conn: The connection.
        swap: True if the drones go from the second hub to the first.

    Returns:
        The names of the previous and next hubs.
    """
    if swap:
        return conn.names[1], conn.names[0]
    return conn.names[0], conn.names[1]


def step_forward(map: Map) -> Map:
    """Move the map one turn forward, following its paths.

    The moves are printed on the terminal.

    Args:
        map: The current map.

    Returns:
        The map with the turn done.

    Raises:
        MovementError: If no drone could move.
        Exception: If the drones can't be moved.
    """
    try:
        moves: List[str] = []
        turn = map.turn
        main_names = map.paths[0].hub_names
        # Name of hubs on secondary paths
        other_hubs = []
        for path in map.paths[1:]:
            other_hubs += path.hub_names
        link_count = len(map.paths[0].links)
        for i, conn in enumerate(reversed(map.paths[0].links)):
            main_swap = map.paths[0].swap[link_count - i - 1]
            main_prev, main_next = _right_order(conn, main_swap)
            moves += _conn_changes(conn, turn, main_swap)
            # If any of conn hubs is in another path
            if any(name in other_hubs for name in conn.names):
                for other in map.paths[1:]:
                    j = len(other.links) - 1
                    start_flag = False
                    while j >= 0:
                        other_prev, other_next = _right_order(
                            other.links[j], other.swap[j])
                        if not start_flag:
                            # If next hub of main is other's next hub, start
                            if main_next == other_next:
                                start_flag = True
                            # If prev hub of main is other's prev hub
                            elif main_prev == other_prev:
                                # Only one movement will be done
                                moves += _conn_changes(other.links[j], turn,
                                                       other.swap[j])
                                break
                        if start_flag:
                            # If the prev hub of main is other's prev hub, stop
                            if other_prev in main_names:
                                break
                            moves += _conn_changes(other.links[j], turn,
                                                   other.swap[j])
                        j -= 1

        if not moves:
            raise MovementError()
        print(" ".join(moves))

        map.turn += 1
        return map

    except Exception as err:
        raise Exception(f"While stepping forward: {err}\n")
