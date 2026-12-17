from __future__ import annotations
import tkinter as tk
from colorama import Fore, Style
import traceback
from . import window as wnd


C_RED = Fore.RED
C_CLEAR = Style.RESET_ALL
MAINFONT = ("Arial", 10)


class Popup:
    def __init__(self, app: wnd.Application, error: str) -> None:
        """
        Creates a popup window with the error message and a button to close
        the popup and go to the homescreen.
        Agrs:
            app: The main window where the popup will be displayed.
            error: The error message to be displayed.
        """
        self.app = app
        app._control_widget(forward=False, play=False)
        popup = tk.Toplevel(
            app, class_="Error", name="error")
        popup.title("Error")
        trace = traceback.format_exc()
        tback = ""
        if trace.strip() != "NoneType: None":
            tback = f"\n\n{trace}"
        print(f"{C_RED}{error}{C_CLEAR}{tback}")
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
