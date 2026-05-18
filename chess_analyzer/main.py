import os
import sys
import threading
import tkinter as tk
from typing import Optional

from . import session
from .analyzer import ChessAnalyzer
from .capture import RegionSelector, ScreenCapture
from .engine import ChessEngine
from .overlay import Overlay

# ── Configuration ─────────────────────────────────────────────────────────────
# Set STOCKFISH_PATH if the binary is not on your system PATH.
# e.g.  set STOCKFISH_PATH=C:\stockfish\stockfish.exe
STOCKFISH_PATH = os.environ.get("STOCKFISH_PATH")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
ANALYSIS_DEPTH = int(os.environ.get("CHESS_DEPTH", "15"))
# ─────────────────────────────────────────────────────────────────────────────


class ChessAnalyzerApp:
    def __init__(self) -> None:
        self._session_path: Optional[str] = None
        self._capture: Optional[ScreenCapture] = None
        self._analyzer: Optional[ChessAnalyzer] = None
        self._engine: Optional[ChessEngine] = None
        self._overlay: Optional[Overlay] = None
        self._root: Optional[tk.Tk] = None
        self._hotkey_listener = None
        self._analyzing = False

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def run(self) -> None:
        # 1. Clean up leftover sessions from any previous crash
        session.cleanup_stale_sessions()

        # 2. Create this session's temp folder
        self._session_path = session.create_session()
        print(f"Session folder: {self._session_path}")

        # 3. Initialise Claude analyzer
        self._analyzer = ChessAnalyzer(api_key=ANTHROPIC_API_KEY)

        # 4. Initialise Stockfish (optional — we degrade gracefully)
        try:
            self._engine = ChessEngine(stockfish_path=STOCKFISH_PATH, depth=ANALYSIS_DEPTH)
            print("Stockfish engine ready.")
        except RuntimeError as exc:
            print(f"Warning: {exc}")
            print("Continuing without Stockfish — FEN will still be parsed from screenshots.")
            self._engine = None

        # 5. Ask the user to draw a selection box over the chess board
        print("\nDraw a box around the chess board on screen…")
        region = RegionSelector().select()
        if not region:
            print("No region selected. Exiting.")
            self._cleanup()
            return
        print(f"Region: left={region[0]} top={region[1]} w={region[2]} h={region[3]}")
        self._capture = ScreenCapture(region, self._session_path)

        # 6. Build the always-on-top overlay window
        self._root = tk.Tk()
        self._root.withdraw()
        self._root.protocol("WM_DELETE_WINDOW", self._quit)

        self._overlay = Overlay(
            self._root,
            on_capture=self._trigger_analysis,
            on_quit=self._quit,
        )

        # 7. Register the global hotkey (Ctrl+Shift+C)
        self._start_hotkey_listener()

        print("Ready. Press Ctrl+Shift+C or click Analyze on the overlay.")
        self._root.mainloop()

    # ── Analysis pipeline ─────────────────────────────────────────────────────

    def _trigger_analysis(self) -> None:
        """Called from the UI thread (button click or hotkey)."""
        if self._analyzing:
            return
        self._analyzing = True
        self._overlay.set_analyzing()
        threading.Thread(target=self._do_analysis, daemon=True).start()

    def _do_analysis(self) -> None:
        """Runs on a background thread — never touches tkinter directly."""
        try:
            # Capture
            _filepath, image_bytes = self._capture.capture()

            # Vision API → FEN
            fen = self._analyzer.analyze(image_bytes)
            if not fen:
                self._post_error("Claude could not parse the board position")
                return

            # Stockfish → best move
            if self._engine:
                uci, evaluation = self._engine.get_best_move(fen)
                if uci:
                    move = self._engine.uci_to_san(fen, uci) or uci
                else:
                    move, evaluation = "N/A", "Invalid FEN"
            else:
                move = "No engine"
                evaluation = "Install Stockfish"

            self._root.after(0, lambda: self._overlay.set_result(move, evaluation, fen))

        except Exception as exc:
            self._post_error(str(exc)[:60])
        finally:
            self._analyzing = False

    def _post_error(self, message: str) -> None:
        self._analyzing = False
        if self._root:
            self._root.after(0, lambda: self._overlay.set_error(message))

    # ── Hotkey listener ───────────────────────────────────────────────────────

    def _start_hotkey_listener(self) -> None:
        try:
            from pynput import keyboard
        except ImportError:
            print("pynput not installed — hotkey disabled. Use the Analyze button instead.")
            return

        held: set = set()

        def _has_ctrl() -> bool:
            return keyboard.Key.ctrl_l in held or keyboard.Key.ctrl_r in held

        def _has_shift() -> bool:
            return (
                keyboard.Key.shift in held
                or keyboard.Key.shift_l in held
                or keyboard.Key.shift_r in held
            )

        def _has_c() -> bool:
            for k in held:
                if hasattr(k, "char") and k.char in ("c", "C"):
                    return True
                # Virtual key 67 = 'C' on Windows
                if hasattr(k, "vk") and k.vk == 67:
                    return True
            return False

        def on_press(key) -> None:
            held.add(key)
            if _has_ctrl() and _has_shift() and _has_c():
                self._root.after(0, self._trigger_analysis)

        def on_release(key) -> None:
            held.discard(key)

        self._hotkey_listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        self._hotkey_listener.daemon = True
        self._hotkey_listener.start()

    # ── Cleanup ───────────────────────────────────────────────────────────────

    def _cleanup(self) -> None:
        if self._hotkey_listener:
            try:
                self._hotkey_listener.stop()
            except Exception:
                pass
        if self._session_path:
            session.cleanup_session(self._session_path)
            print(f"Session folder deleted: {self._session_path}")

    def _quit(self) -> None:
        self._cleanup()
        if self._root:
            try:
                self._root.quit()
                self._root.destroy()
            except Exception:
                pass


def main() -> None:
    ChessAnalyzerApp().run()


if __name__ == "__main__":
    main()
