import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import tkinter as tk
from app.interface import App


def main():
    root = tk.Tk()
    root.resizable(True, True)
    app = App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
