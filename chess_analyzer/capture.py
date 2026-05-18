import io
import os
import time
import tkinter as tk
from typing import Optional

import mss
from PIL import Image

# (left, top, width, height) in screen pixels
Region = tuple[int, int, int, int]


class RegionSelector:
    """Fullscreen overlay that lets the user drag-select the chess board region."""

    def __init__(self) -> None:
        self.region: Optional[Region] = None
        self._start_x = 0
        self._start_y = 0
        self._rect_id: Optional[int] = None

    def select(self) -> Optional[Region]:
        """Block until the user draws a selection rectangle. Returns None if cancelled."""
        self.region = None

        root = tk.Tk()
        root.title("")
        root.attributes("-fullscreen", True)
        root.attributes("-alpha", 0.35)
        root.attributes("-topmost", True)
        root.configure(bg="black")

        canvas = tk.Canvas(root, cursor="cross", bg="grey15", highlightthickness=0)
        canvas.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            canvas,
            text="Drag to select the chess board area — press Escape to cancel",
            fg="white",
            bg="grey15",
            font=("Arial", 13),
        ).place(relx=0.5, rely=0.06, anchor="center")

        def on_press(event: tk.Event) -> None:
            self._start_x, self._start_y = event.x, event.y
            if self._rect_id:
                canvas.delete(self._rect_id)

        def on_drag(event: tk.Event) -> None:
            if self._rect_id:
                canvas.delete(self._rect_id)
            self._rect_id = canvas.create_rectangle(
                self._start_x, self._start_y, event.x, event.y,
                outline="#00ff88", width=2,
            )

        def on_release(event: tk.Event) -> None:
            x1 = min(self._start_x, event.x)
            y1 = min(self._start_y, event.y)
            x2 = max(self._start_x, event.x)
            y2 = max(self._start_y, event.y)
            if x2 - x1 > 20 and y2 - y1 > 20:
                self.region = (x1, y1, x2 - x1, y2 - y1)
                root.destroy()
            elif self._rect_id:
                canvas.delete(self._rect_id)

        def on_escape(_event: tk.Event) -> None:
            root.destroy()

        canvas.bind("<ButtonPress-1>", on_press)
        canvas.bind("<B1-Motion>", on_drag)
        canvas.bind("<ButtonRelease-1>", on_release)
        root.bind("<Escape>", on_escape)

        root.mainloop()
        return self.region


class ScreenCapture:
    """Captures screenshots of a fixed screen region, saving each to the session folder."""

    def __init__(self, region: Region, session_path: str) -> None:
        self.region = region
        self.session_path = session_path
        self._counter = 0

    def capture(self) -> tuple[str, bytes]:
        """Grab a screenshot. Returns (saved_path, png_bytes)."""
        self._counter += 1
        filename = f"capture_{self._counter:04d}_{int(time.time())}.png"
        filepath = os.path.join(self.session_path, filename)

        left, top, width, height = self.region
        monitor = {"left": left, "top": top, "width": width, "height": height}

        with mss.mss() as sct:
            raw = sct.grab(monitor)
            img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        image_bytes = buf.getvalue()

        with open(filepath, "wb") as f:
            f.write(image_bytes)

        return filepath, image_bytes
