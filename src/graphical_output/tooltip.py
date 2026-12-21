"""Tooltip for the items drawn on a canvas."""
from typing import Callable
import tkinter as tk


class CanvasTooltip:
    """Tooltip shown next to the cursor when hovering canvas tags."""

    def __init__(self, canvas: tk.Canvas) -> None:
        """Attach the tooltip to a canvas.

        Args:
            canvas: The canvas whose items show the tooltip.
        """
        self.canvas = canvas
        self.tip: tk.Toplevel | None = None
        self.label: tk.Label | None = None

    def bind(self, tag: str, text_fn: Callable[[], str]) -> None:
        """Show the text from text_fn when hovering items with tag.

        Args:
            tag: Tag of the canvas items that show the tooltip.
            text_fn: Function returning the text. It's called on every hover,
                so the info is always current.
        """
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda e: self._show(e, text_fn()), add="+")
        self.canvas.tag_bind(tag, "<Motion>", self._move, add="+")
        self.canvas.tag_bind(tag, "<Leave>", self._hide, add="+")

    def _show(self, event: tk.Event, text: str) -> None:
        """Show a tooltip with text next to the cursor.

        Args:
            event: The mouse event that triggered the tooltip.
            text: The text to show.
        """
        self._hide(None)
        self.tip = tk.Toplevel(self.canvas)
        self.tip.wm_overrideredirect(True)
        self.label = tk.Label(self.tip, text=text, justify="left",
                              background="lightyellow", relief="solid",
                              borderwidth=1, padx=4, pady=2)
        self.label.pack()
        self._move(event)

    def _move(self, event: tk.Event) -> None:
        """Move the tooltip to follow the cursor.

        Args:
            event: The mouse event with the cursor position.
        """
        if self.tip:
            self.tip.wm_geometry(f"+{event.x_root + 15}+{event.y_root + 15}")

    def _hide(self, _event: tk.Event | None) -> None:
        """Remove the tooltip if it's shown.

        Args:
            _event: The mouse event that triggered it. Not used.
        """
        if self.tip:
            self.tip.destroy()
            self.tip = None
