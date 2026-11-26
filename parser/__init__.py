"""Recursive-descent parser and abstract syntax tree for DNC.

Analizador sintactico descendente y arbol sintactico abstracto de DNC.
"""

from .dnc_parser import Parser, ParserError

__all__ = ["Parser", "ParserError"]
