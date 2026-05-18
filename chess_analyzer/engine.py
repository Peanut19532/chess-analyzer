from typing import Optional

try:
    from stockfish import Stockfish as _Stockfish

    _STOCKFISH_AVAILABLE = True
except ImportError:
    _STOCKFISH_AVAILABLE = False

try:
    import chess as _chess

    _CHESS_AVAILABLE = True
except ImportError:
    _CHESS_AVAILABLE = False


class ChessEngine:
    """Wraps Stockfish to calculate best moves from FEN positions."""

    def __init__(
        self,
        stockfish_path: Optional[str] = None,
        depth: int = 15,
    ) -> None:
        if not _STOCKFISH_AVAILABLE:
            raise RuntimeError(
                "stockfish Python package not installed. Run: pip install stockfish"
            )
        params = {"Depth": depth}
        try:
            self._sf = (
                _Stockfish(path=stockfish_path, parameters=params)
                if stockfish_path
                else _Stockfish(parameters=params)
            )
        except Exception as exc:
            raise RuntimeError(
                f"Failed to start Stockfish engine: {exc}\n"
                "Install Stockfish and ensure the binary is on PATH, "
                "or set STOCKFISH_PATH in your environment."
            ) from exc

    def get_best_move(self, fen: str) -> tuple[Optional[str], Optional[str]]:
        """
        Return (best_move_uci, evaluation_string) for the given FEN.
        best_move_uci is like 'e2e4'; evaluation is like '+0.85' or 'M3'.
        Both are None when the position is invalid or the engine errors.
        """
        try:
            if not self._sf.is_fen_valid(fen):
                return None, "Invalid FEN"

            self._sf.set_fen_position(fen)
            best_move = self._sf.get_best_move()

            evaluation: Optional[str] = None
            try:
                info = self._sf.get_evaluation()
                if info["type"] == "cp":
                    score = info["value"] / 100.0
                    evaluation = f"{score:+.2f}"
                elif info["type"] == "mate":
                    evaluation = f"M{info['value']}"
            except Exception:
                pass

            return best_move, evaluation
        except Exception:
            return None, None

    def uci_to_san(self, fen: str, uci_move: str) -> Optional[str]:
        """Convert a UCI move string (e2e4) to SAN algebraic notation (e4)."""
        if not _CHESS_AVAILABLE:
            return uci_move
        try:
            board = _chess.Board(fen)
            move = _chess.Move.from_uci(uci_move)
            return board.san(move)
        except Exception:
            return uci_move
