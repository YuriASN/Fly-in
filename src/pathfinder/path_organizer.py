#!.venv/bin python3.10
"""Order the paths found and remove their repeated connections."""

from typing import List
from colorama import Style, Fore
from .path_finder import Path
import pandas as pd
import traceback


C_RED = Fore.RED
C_CLEAR = Style.RESET_ALL


def _remove_double(paths: List[Path]) -> List[Path]:
    """Remove from each path the connections used by a previous path.

    Only the connections that lead to a different path are left, so a turn
    doesn't search again the hubs that already changed.

    Args:
        paths: The paths, best first.

    Returns:
        The same paths without the repeated connections.

    Raises:
        Exception: If the connections can't be removed.
    """
    try:
        if not paths:
            return paths
        passed_conns: List[str] = [
            "_".join(link.names) for link in paths[0].links]
        for path in paths[1:]:
            removed = 0
            for i in range(len(path.links)):
                if (
                    "_".join(path.links[i - removed].names)
                    in passed_conns
                ):
                    path.links.pop(i - removed)
                    removed += 1
            # Update the hub names
            path.hub_names = [path.links[0].hubs[0].name]
            for link in path.links:
                path.hub_names.append(link.hubs[1].name)

        return paths
    except Exception as err:
        raise Exception(f"While removing double: {err}")


def order_paths(paths: List[Path], max_paths: int) -> List[Path]:
    """Order the paths by drones per turn ratio and priority.

    Args:
        paths: The paths to order.
        max_paths: How many paths to keep.

    Returns:
        The best max_paths paths, without repeated connections.

    Raises:
        Exception: If the paths can't be ordered.
    """
    try:
        df = pd.DataFrame({
            "path": paths,
            "priority": [path.priority for path in paths],
            "ratio": [path.moving / path.turns for path in paths]
        })
        df = df.sort_values(
            ["ratio", "priority"], ascending=False)

        sorted_list = [
            Path.model_validate(row)
            for row in df["path"][:max_paths]
        ]
        sorted_list = _remove_double(sorted_list)
        return sorted_list

    except Exception as err:
        raise Exception(f"{C_RED}Ordering paths: {err}{C_CLEAR}\n"
                        f"{traceback.format_exc()}") from err
