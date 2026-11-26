from dataclasses import dataclass
from .token_type import TokenType

@dataclass(frozen=True)
class Token:
    """A token's type, original text, and one-based starting location.

    Guarda el tipo, el texto original y la posicion inicial del token desde uno.
    """

    type: TokenType
    lexeme: str
    line: int
    column: int
