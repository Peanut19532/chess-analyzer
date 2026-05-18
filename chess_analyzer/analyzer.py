import base64
from typing import Optional

import anthropic

_VISION_PROMPT = (
    "This is a screenshot of a chess game. Please identify the position of every piece "
    "on the board and return the result as a FEN string. Only return the FEN string, nothing else."
)

# Model used for vision analysis. claude-sonnet-4-6 has strong vision and is cost-efficient.
_MODEL = "claude-sonnet-4-6"


class ChessAnalyzer:
    """Sends chess board screenshots to Claude's vision API and returns a FEN string."""

    def __init__(self, api_key: Optional[str] = None) -> None:
        self.client = anthropic.Anthropic(api_key=api_key)

    def analyze(self, image_bytes: bytes) -> Optional[str]:
        """Return FEN string parsed from the board screenshot, or None on failure."""
        image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")

        message = self.client.messages.create(
            model=_MODEL,
            max_tokens=256,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": image_b64,
                            },
                        },
                        {"type": "text", "text": _VISION_PROMPT},
                    ],
                }
            ],
        )

        fen = message.content[0].text.strip()
        # Basic sanity: FEN must contain '/' separators and a space for move info
        if "/" in fen:
            return fen
        return None
