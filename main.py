#!./venv/bin/ python3
"""Start the Fly-in graphical application."""
from graphical_output import Application

if __name__ == "__main__":
    try:
        app = Application("maps")

        app.mainloop()

    except Exception as err:
        print(err)
