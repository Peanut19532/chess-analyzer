import tkinter as tk
from typing import Callable, Optional

_BG = "#1a1a2e"
_HEADER_BG = "#16213e"
_ACCENT = "#e94560"
_MOVE_FG = "#00d4ff"
_EVAL_FG = "#a0e4b0"
_MUTED = "#666666"


class Overlay(tk.Toplevel):
    """Always-on-top overlay window showing the recommended chess move."""

    def __init__(
        self,
        parent: tk.Tk,
        on_capture: Callable[[], None],
        on_quit: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self._on_capture = on_capture
        self._on_quit = on_quit
        self._drag: dict[str, int] = {"x": 0, "y": 0}

        self.title("Chess Analyzer")
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.93)
        self.resizable(False, False)
        self.geometry("320x230+60+60")
        self.configure(bg=_BG)
        self.protocol("WM_DELETE_WINDOW", self._quit)

        self._build()

    # ------------------------------------------------------------------
    # Public update methods (safe to call from any thread via root.after)
    # ------------------------------------------------------------------

    def set_analyzing(self) -> None:
        self._dot.config(fg="#ffa500")
        self._move.config(text="…")
        self._eval.config(text="—")
        self._set_status("Analyzing board…", "#ffa500")

    def set_result(
        self,
        move: str,
        evaluation: Optional[str],
        fen: Optional[str],
    ) -> None:
        self._dot.config(fg="#00ff88")
        self._move.config(text=move)
        self._eval.config(text=evaluation or "—")
        if fen:
            short = fen[:52] + "…" if len(fen) > 52 else fen
            self._fen.config(text=short)
        self._set_status("Analysis complete", "#00ff88")

    def set_error(self, message: str) -> None:
        self._dot.config(fg="#ff4444")
        self._move.config(text="Err")
        self._set_status(message[:55], "#ff4444")

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build(self) -> None:
        # ── Header bar ──────────────────────────────────────────────
        header = tk.Frame(self, bg=_HEADER_BG, pady=5)
        header.pack(fill=tk.X)
        header.bind("<ButtonPress-1>", self._drag_start)
        header.bind("<B1-Motion>", self._drag_move)

        tk.Label(
            header,
            text="Chess Analyzer",
            fg=_ACCENT,
            bg=_HEADER_BG,
            font=("Arial", 10, "bold"),
        ).pack(side=tk.LEFT, padx=10)

        self._dot = tk.Label(header, text="●", fg=_MUTED, bg=_HEADER_BG, font=("Arial", 11))
        self._dot.pack(side=tk.RIGHT, padx=10)

        # ── Move area ────────────────────────────────────────────────
        move_frame = tk.Frame(self, bg=_BG, pady=6)
        move_frame.pack(fill=tk.X, padx=14)

        tk.Label(move_frame, text="Best Move", fg="#888", bg=_BG, font=("Arial", 8)).pack(
            anchor="w"
        )
        self._move = tk.Label(
            move_frame, text="—", fg=_MOVE_FG, bg=_BG, font=("Arial", 34, "bold")
        )
        self._move.pack(anchor="w")

        # ── Evaluation row ───────────────────────────────────────────
        eval_row = tk.Frame(self, bg=_BG)
        eval_row.pack(fill=tk.X, padx=14)

        tk.Label(eval_row, text="Eval: ", fg="#888", bg=_BG, font=("Arial", 9)).pack(
            side=tk.LEFT
        )
        self._eval = tk.Label(eval_row, text="—", fg=_EVAL_FG, bg=_BG, font=("Arial", 9, "bold"))
        self._eval.pack(side=tk.LEFT)

        # ── FEN display ──────────────────────────────────────────────
        self._fen = tk.Label(
            self,
            text="No position analyzed yet",
            fg="#444",
            bg=_BG,
            font=("Courier", 7),
            wraplength=295,
            justify=tk.LEFT,
        )
        self._fen.pack(fill=tk.X, padx=14, pady=3)

        tk.Frame(self, bg="#2a2a40", height=1).pack(fill=tk.X, padx=14)

        # ── Buttons ──────────────────────────────────────────────────
        btn_row = tk.Frame(self, bg=_BG, pady=7)
        btn_row.pack(fill=tk.X, padx=14)

        tk.Button(
            btn_row,
            text="Analyze  [Ctrl+Shift+C]",
            command=self._on_capture,
            bg=_ACCENT,
            fg="white",
            font=("Arial", 9, "bold"),
            relief=tk.FLAT,
            padx=8,
            pady=4,
            cursor="hand2",
            activebackground="#c73650",
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            btn_row,
            text="Quit",
            command=self._quit,
            bg="#2a2a40",
            fg="#888",
            font=("Arial", 9),
            relief=tk.FLAT,
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT)

        # ── Status bar ───────────────────────────────────────────────
        self._status = tk.Label(
            self,
            text="Ready — press hotkey or click Analyze",
            fg=_MUTED,
            bg=_HEADER_BG,
            font=("Arial", 8),
            pady=3,
        )
        self._status.pack(fill=tk.X, side=tk.BOTTOM)

    def _set_status(self, text: str, color: str = _MUTED) -> None:
        self._status.config(text=text, fg=color)
        self.update_idletasks()

    def _drag_start(self, event: tk.Event) -> None:
        self._drag["x"] = event.x
        self._drag["y"] = event.y

    def _drag_move(self, event: tk.Event) -> None:
        x = self.winfo_x() + event.x - self._drag["x"]
        y = self.winfo_y() + event.y - self._drag["y"]
        self.geometry(f"+{x}+{y}")

    def _quit(self) -> None:
        self._on_quit()
