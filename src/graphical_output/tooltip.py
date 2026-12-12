from typing import Callable
import tkinter as tk


class CanvasTooltip:
    """Shows a tooltip (pop_up) window next to the cursor
    when hovering canvas tags."""

    def __init__(self, canvas: tk.Canvas) -> None:
        self.canvas = canvas
        self.tip: tk.Toplevel | None = None
        self.label: tk.Label | None = None

    def bind(self, tag: str, text_fn: Callable[[], str]) -> None:
        """text_fn is called on every hover, so the info is always current."""
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda e: self._show(e, text_fn()), add="+")
        self.canvas.tag_bind(tag, "<Motion>", self._move, add="+")
        self.canvas.tag_bind(tag, "<Leave>", self._hide, add="+")

    def _show(self, event: tk.Event, text: str) -> None:
        """
        Shows the tooltip info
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
        """
        Move the tooltip following the cursor
        """
        if self.tip:
            self.tip.wm_geometry(f"+{event.x_root + 15}+{event.y_root + 15}")

    def _hide(self, _event: tk.Event | None) -> None:
        """
        Removes the tooltip
        """
        if self.tip:
            self.tip.destroy()
            self.tip = None
