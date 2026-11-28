from __future__ import annotations
import tkinter as tk
from typing import Tuple, List, TypedDict, Literal, Callable, Dict
from map_parser import Level, Map, Connection, Hub
from pathfinder import get_path
from colorama import Fore, Style
from functools import partial
import traceback


C_RED = Fore.RED
C_CLEAR = Style.RESET_ALL
MAINFONT = ("Arial", 10)


class LevelData(TypedDict):
    frame: tk.LabelFrame
    maps: List[tk.Button]


def _get_curr_screen_size() -> Tuple[int, int]:
    """
    Workaround to get the size of the current screen in a multi-screen setup.

    Returns:
        int: width
        int: height
    """
    root = tk.Tk()
    root.update_idletasks()
    root.attributes('-fullscreen', True)
    root.state('iconic')
    geometry = root.winfo_geometry()
    root.destroy()

    x_index = geometry.find("x")
    plus_index = geometry.find("+")
    return int(geometry[:x_index]), int(geometry[x_index + 1:plus_index])


class Popup:
    def __init__(self, app: Application, error: str) -> None:
        """
        Creates a popup window with the error message and a button to close
        the popup and go to the homescreen.
        Agrs:
            app: The main window where the popup will be displayed.
            error: The error message to be displayed.
        """
        self.app = app
        app._control_widget(False, False, False)
        popup = tk.Toplevel(
            app, class_="Error", name="error")
        popup_frame = tk.Message(popup, font=MAINFONT, text=error)
        popup_frame.grid(row=0, column=0, padx=10, pady=10, sticky="n")
        popup_button = tk.Button(
            popup, font=MAINFONT, text="Continue", command=self._popup_close)
        popup_button.grid(row=1, column=0, padx=10, pady=10, sticky="n")

        # Deactivate that map's button
        if app.map:
            map_name = app.map.name.lower()
            bt = app.levels[app.map.level]["frame"].children[map_name]
            if isinstance(bt, tk.Button):
                bt.config(state="disabled")

        self.window = popup

    def _popup_close(self) -> None:
        """
        Closes the popup window and goes to the home screen of the apllication.
        """
        self.window.destroy()
        self.app._home_loader()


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


class Application(tk.Tk):
    def __init__(self, levels: List[Level]) -> None:
        try:
            self.screen_x, self.screen_y = _get_curr_screen_size()
            tk.Tk.__init__(self, className="Fly-In")
            self.configure(
                width=int(self.screen_x * 0.8),
                height=int(self.screen_y * 0.8),
                padx=2, pady=2
            )
            self.title("Window")
        except Exception as err:
            raise Exception(f"{C_RED}Initializing tkinter: {err}"
                            f"{C_CLEAR}\n\n{traceback.format_exc()}")

        self.map_frame: tk.LabelFrame | None = None
        self.map: Map | None = None
        self.map_canvas: tk.Canvas | None = None
        self.scroll_x: tk.Scrollbar | None = None
        self.scroll_y: tk.Scrollbar | None = None
        self.playing: bool = False
        self.speed = 700
        self._menu_widget()
        self._get_levels_grid(levels)
        self._control_widget()
        self._turn_widget()
        self._home_loader()
        self.grid()

    def _clear_grid(self, row: int | None = None) -> None:
        grids = self.grid_slaves(row=row)
        for grid in grids:
            if grid.cget("text") != "Menu":
                grid.grid_forget()

    def _move_forward(self, from_play: bool = False) -> None:
        if not self.map:
            raise ValueError(f"{C_RED}No map or path available to move forward"
                             f"{C_CLEAR}\n\n{traceback.format_exc()}")
        self.map.move(self.map.turn + 1)
        if self.map.turn == 1:
            self._control_widget(backward=True)
        if self.map.total_drones == self.map.end_hub.drone_count:
            self._control_widget(forward=False, play=False)

        # Stop the play if Next is hit during it's execution
        if self.playing is True and from_play is False:
            self.playing = False

        self._map_put(self.map)

    def _move_backwards(self) -> None:
        if not self.map:
            raise ValueError(f"{C_RED}No map or path available to move"
                             f"backwards{C_CLEAR}\n\n{traceback.format_exc()}")
        if not self.map.turn:
            raise ValueError(f"{C_RED}No movement done to undo!"
                             f"{C_CLEAR}\n\n{traceback.format_exc()}")
        self.map.move(self.map.turn - 1)
        self._control_widget(play=True, forward=True)
        if self.map.turn == 0:
            self._control_widget(backward=False)

        # Stop the play if Prev. is hit during it's execution
        if self.playing:
            self.playing = False
        self._map_put(self.map)

    def _play_pause(self, loop_call: bool = False) -> None:
        def _stop_play() -> None:
            self.playing = False
            self.play_button.config(text="Play")

        if not self.map:
            raise ValueError(f"{C_RED}No map available to play!"
                             f"{C_CLEAR}\n\n{traceback.format_exc()}")
        try:
            """ Stops if isn't a loop call and it's playing (when click pause).
            Or if it's a loop call and button was disable (no more turns).
            Or it's a loop call but playing is false (Prev. or Next clicked)"""
            if (
                (loop_call is False and self.playing is True)
                or
                (loop_call is True and (
                    self.play_button.cget("state") == "disabled"
                    or self.playing is False))
            ):
                _stop_play()
                return

            if not self.playing and not loop_call:
                self.playing = True
                self.play_button.configure(text="Pause")

            self._move_forward(True)
            self.after(self.speed, self._play_pause, True)

        except Exception as err:
            raise Exception(f"While playing: {err}")

    def _map_put(self, map: Map) -> None:
        CELL_W, CELL_H, MARGIN = 240, 120, 60
        HUB_RELATION = 1.7
        HUB_W, HUB_H = int(CELL_W // HUB_RELATION), int(CELL_H // HUB_RELATION)

        def _color_check(color: str) -> bool:
            try:
                self.winfo_rgb(color)
                return True
            except tk.TclError:
                return False

        def _put_hub(canvas: tk.Canvas, color: str, letter: str,
                     hub: Hub, x: int, y: int) -> None:
            """
            Places a hub on the canvas using x and y pixel coordinates.
            """
            x += HUB_W
            y += HUB_H
            canvas.create_oval(x, y, x + HUB_W, y + HUB_H, fill=color,
                               outline=color, tags=[hub.name, "hub"],
                               activefill="cyan", activeoutline="blue")
            canvas.create_text(
                x + HUB_W // 2, y + HUB_H // 2, state="disabled",
                text=f"{hub.name.capitalize()}\nDrones: {hub.drone_count}",
                justify="center", offset="center", fill=letter,
                font=MAINFONT, tags=[hub.name, "text"])

            # Binds hovering data
            self.tooltip.bind(
                hub.name, lambda: f"Max drones: {hub.max_drones}\nZone: "
                                  f"{hub.zone}\nColor: {hub.color}")

        def _put_conn(canvas: tk.Canvas, conn: Connection) -> None:
            """
            Places the conn inside the canvas using it's hubs to figure out
            the coordinates.
            """
            # Coordinates position for the width plus space
            x_left = HUB_W - 10  # Left of cicle
            x_middle = int(HUB_W * 1.5)  # Middle of circle width
            x_right = HUB_W * 2 + 10  # Right of circle

            # Coordinates position for the height plus space
            y_top = HUB_H - 10  # Top of circle
            y_middle = int(HUB_H * 1.5)  # Middle of circle height
            y_bottom = HUB_H * 2 + 10  # Bottom of circle

            # Coordinates to move the drone count out of the line
            text_x, text_y = 0, -10
            justf: Literal["left", "center", "right"] = "center"

            hub1_x, hub1_y = conn.hubs[0].x, conn.hubs[0].y
            hub2_x, hub2_y = conn.hubs[1].x, conn.hubs[1].y

            x1 = hub1_x * CELL_W + MARGIN + x_right
            y1 = hub1_y * CELL_H + MARGIN + y_middle
            x2 = hub2_x * CELL_W + MARGIN + x_left
            y2 = hub2_y * CELL_H + MARGIN + y_middle

            if hub1_x == hub2_x:
                x1 = hub1_x * CELL_W + MARGIN + x_middle
                x2 = hub2_x * CELL_W + MARGIN + x_middle
                y1 = hub1_y * CELL_H + MARGIN + y_bottom
                y2 = hub2_y * CELL_H + MARGIN + y_top
                text_x = 10
                justf = "left"
                text_y = 0
                if hub1_y > hub2_y:
                    y1 = hub1_y * CELL_H + MARGIN + y_top
                    y2 = hub2_y * CELL_H + MARGIN + y_bottom
            elif hub1_x > hub2_x:
                x1 = hub1_x * CELL_W + MARGIN + x_left
                x2 = hub2_x * CELL_W + MARGIN + x_right
            if hub1_y > hub2_y:
                text_x = -10
                justf = "right"
                text_y = 0
            elif hub1_y < hub2_y:
                text_x = 10
                justf = "left"
                text_y = 0

            tag = "_".join(conn.names)
            canvas.create_line(x1, y1, x2, y2, tags=[tag, "line"],
                               smooth=True, width=2, activefill="red")
            canvas.create_text(text_x + x1 + (x2 - x1) // 2,
                               text_y + y1 + (y2 - y1) // 2,
                               tags=[tag, "text"],
                               font=MAINFONT, activefill="red",
                               text=str(len(conn.drones_in)), justify=justf)

            # Bind tags of line and text to change both colors when hovering
            def _set_conn_color(_event: tk.Event, curr_tag: str,
                                color: str) -> None:
                canvas.itemconfig(curr_tag, fill=color)

            canvas.tag_bind(
                tag, "<Enter>", partial(
                    _set_conn_color, curr_tag=tag, color="red")
            )
            canvas.tag_bind(
                tag, "<Leave>", partial(
                    _set_conn_color, curr_tag=tag, color="black")
            )

            # Binds hovering data
            self.tooltip.bind(
                tag, lambda: f"{conn.names[0].capitalize()} -> "
                f"{conn.names[1].capitalize()}\nMax drones: {conn.max_drones}")
        try:
            if not self.map:  # Creates the frames hubs and everything
                self.map = map.model_copy(deep=True)
                self.map_frame = tk.LabelFrame(
                    self, text=map.name, labelanchor="nw",
                    font=MAINFONT, name=map.name.lower())

                self.map.paths = get_path(
                    self.map.start_hub, self.map.end_hub.name, [], [])

                self._clear_grid(row=1)
                full_w = map.grid_size.x * CELL_W + MARGIN * 2
                full_h = map.grid_size.y * CELL_H + MARGIN * 2

                # Cap the *visible* size to a portion of the screen
                max_w = int(self.winfo_screenwidth() * 0.9)
                max_h = int(self.winfo_screenheight() * 0.8)

                map_canvas = tk.Canvas(self.map_frame,
                                       width=min(full_w, max_w),
                                       height=min(full_h, max_h),
                                       highlightthickness=0)
                self.map_canvas = map_canvas
                # Hoovering data tooltip
                self.tooltip = CanvasTooltip(self.map_canvas)

                for conn in map.connections:
                    _put_conn(map_canvas, conn)

                for hub in [*map.hubs, map.start_hub, map.end_hub]:
                    letter = "white" if hub.color == "black" else "black"
                    color = hub.color if _color_check(hub.color) else "white"
                    _put_hub(map_canvas, color, letter, hub,
                             hub.x * CELL_W + MARGIN, hub.y * CELL_H + MARGIN)

                # Set scroll for big maps
                self.scroll_y = tk.Scrollbar(
                    self.map_frame, orient=tk.VERTICAL,
                    command=map_canvas.yview)
                self.scroll_x = tk.Scrollbar(
                    self.map_frame, orient=tk.HORIZONTAL,
                    command=map_canvas.xview)
                map_canvas.configure(xscrollcommand=self.scroll_x.set,
                                     yscrollcommand=self.scroll_y.set)
                map_canvas.bind("<MouseWheel>",
                                lambda e: map_canvas.yview_scroll(
                                    -1 * (e.delta // 120), "units"))
                map_canvas.bind("<Shift-MouseWheel>",
                                lambda e: map_canvas.xview_scroll(
                                    -1 * (e.delta // 120), "units"))
                bounds = map_canvas.bbox("all")
                if bounds is None:
                    map_canvas.configure(scrollregion=(0, 0, 0, 0))
                else:
                    map_canvas.configure(scrollregion=(bounds))
                self.map_canvas = map_canvas

                # Canvas at 0,0, vertical bar at 0,1, horizontal bar at 1,0
                map_canvas.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
                self.scroll_y.grid(row=0, column=1, sticky="ns")
                self.scroll_x.grid(row=1, column=0, sticky="ew")
                # Activate home button
                self.home_button.configure(state="normal")

                # If no path can be found
                if not len(self.map.paths):
                    Popup(self,
                          f"Map '{self.map.name}' doesn't have a valid path!")
                    self.update_idletasks()
            elif self.map_canvas:  # Just update the values of the texts
                for conn in map.connections:
                    itens = self.map_canvas.find_withtag("_".join(conn.names))
                    for item in itens:
                        if "text" in self.map_canvas.itemcget(item, "tags"):
                            self.map_canvas.itemconfigure(
                                item, text=str(len(conn.drones_in))
                            )
                for hub in [*self.map.hubs,
                            self.map.start_hub, self.map.end_hub]:
                    itens = self.map_canvas.find_withtag(hub.name)
                    for item in itens:
                        if "text" in self.map_canvas.itemcget(item, "tags"):
                            self.map_canvas.itemconfigure(
                                item, text=hub.name.capitalize() +
                                "\nDrones: " + str(len(hub.drones_in))
                            )

            if self.map_frame:
                self.map_frame.grid(
                    row=1, column=0, padx=4, pady=4, sticky="nsew"
                )

            # Update the control frame if changed
            if not self.control_frame.winfo_ismapped():
                self.control_frame.grid(row=0, column=0, sticky="N")

            self._turn_widget(self.map.turn)

            self.update_idletasks()

        except Exception as err:
            print(f"{C_RED}While putting map '{map.name}': {err}"
                  f"{C_CLEAR}\n\n{traceback.format_exc()}")
            self._home_loader()

    def _get_levels_grid(self, levels: List[Level]) -> None:
        """
        Saves the whole level grid for future use
        """
        try:
            self.levels: Dict[str, LevelData] = {}
            for level in levels:
                new_lf = tk.LabelFrame(self, labelanchor="nw", text=level.name,
                                       padx=6, pady=6, name=level.name.lower())
                maps_buttoms: List[tk.Button] = []
                for map in level.maps:
                    maps_buttoms.append(
                        tk.Button(new_lf, text=map.name, name=map.name.lower(),
                                  padx=6, pady=6,
                                  command=partial(self._map_put, map)
                                  )
                                  )
                self.levels[level.name] = {
                    "frame": new_lf,
                    "maps": maps_buttoms
                }
        except Exception as err:
            raise Exception(f"{C_RED}Getting Levels frame and maps buttons: "
                            f"{err}{C_CLEAR}\n\n{traceback.format_exc()}")

    def _home_loader(self) -> None:
        "Goes to the map choosing screen"
        try:
            if self.map_frame:
                self.home_button.configure(state="disabled")
                self.map_frame.destroy()
                self.map_canvas = None
                self.scroll_x = None
                self.scroll_y = None
                self.map_frame = None
                self.map = None
                self._control_widget(forward=True, backward=False, play=True)
                self.playing = False

            self._clear_grid()
            for i, each in enumerate(self.levels.values()):
                for j, buttom in enumerate(each["maps"]):
                    buttom.grid(column=0, row=j)
                each["frame"].grid(row=1, column=i)

        except Exception as err:
            raise Exception(f"{C_RED}Loading map: {err}"
                            f"{C_CLEAR}\n\n{traceback.format_exc()}")

    def _menu_widget(self) -> None:
        def _quit_widget(self) -> None:
            quit_button = tk.Button(
                self.menu_frame, text="Quit", padx=6, pady=6,
                font=MAINFONT, command=self.quit)
            quit_button.grid(row=0, column=1)

        def _home_widget(self) -> tk.Button:
            home_button = tk.Button(
                self.menu_frame, text="Home", padx=6, pady=6,
                font=MAINFONT, command=self._home_loader,
                state="disabled")
            home_button.grid(row=0, column=0)

            return home_button

        try:
            self.menu_frame = tk.LabelFrame(
                self, labelanchor="nw", text="Menu", padx=6, pady=6,
                font=MAINFONT, name="menu")
            self.home_button = _home_widget(self)
            _quit_widget(self)
            self.menu_frame.grid(row=0, column=0, sticky="NW")

        except Exception as err:
            raise Exception(f"{C_RED}Creating menu: {err}"
                            f"{C_CLEAR}\n\n{traceback.format_exc()}")

    def _turn_widget(self, turn: int | None = None) -> None:

        def _turn_update(self, turn: int) -> None:
            self._turn_counter.configure(text=f"{turn}")

        if turn is None:
            self._turn_display = tk.LabelFrame(
                self, text="Turn", padx=6, pady=6,
                font=MAINFONT, name="turn", labelanchor="n")
            self._turn_counter = tk.Label(
                self._turn_display, anchor="center", padx=6, pady=6,
                relief="raised", text="0")
            self._turn_counter.grid(padx=2, pady=2)
        else:
            _turn_update(self, turn)
            self._turn_display.grid(row=0, column=0,
                                    sticky="ne", padx=2, pady=2)

    def _control_widget(self, forward: bool | None = None,
                        backward: bool | None = None,
                        play: bool | None = None,
                        turn: int | None = None) -> None:
        def _forward_widget(activate: bool) -> None:
            if activate:
                self.forward_button.configure(state="normal")
            else:
                self.forward_button.configure(state="disabled")

        def _backward_widget(activate: bool) -> None:
            if activate:
                self.backward_button.configure(state="normal")
            else:
                self.backward_button.configure(state="disabled")

        def _play_pause_widget(activate: bool) -> None:
            if activate:
                self.play_button.configure(state="normal")
            else:
                self.play_button.configure(state="disabled", text="Play")

        if all(each is None for each in [forward, backward, play, turn]):
            self.control_frame = tk.LabelFrame(self, labelanchor="nw",
                                               text="Controls", padx=6, pady=6,
                                               font=MAINFONT,
                                               name="control")
            self.backward_button = tk.Button(
                self.control_frame, text="Prev.", padx=6, pady=6,
                font=MAINFONT, state="disabled",
                command=self._move_backwards)
            self.backward_button.grid(row=0, column=0)

            self.play_button = tk.Button(
                self.control_frame, text="Play", padx=6, pady=6,
                font=MAINFONT, width=5,
                command=self._play_pause)
            self.play_button.grid(row=0, column=1)

            self.forward_button = tk.Button(
                self.control_frame, text="Next", padx=6, pady=6,
                font=MAINFONT, command=self._move_forward)
            self.forward_button.grid(row=0, column=2)

        if isinstance(forward, bool):
            _forward_widget(forward)
        if isinstance(backward, bool):
            _backward_widget(backward)
        if isinstance(play, bool):
            _play_pause_widget(play)
