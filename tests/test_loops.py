import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lexer.dnc_lexer import Lexer
from lexer.token_type import TokenType
from parser import Parser, ParserError
from semantic import SemanticAnalyzer


ROOT = Path(__file__).resolve().parent.parent


def analyze(source):
    lexer = Lexer('int mondongo() { ' + source + ' }')
    lexer.scan()
    program = Parser(lexer.get_all_tokens()).parse_program()
    analyzer = SemanticAnalyzer()
    analyzer.analyze(program)
    return analyzer.errors


class LoopTests(unittest.TestCase):
    def test_keywords(self):
        lexer = Lexer('for do forfeit doing')
        lexer.scan()
        self.assertEqual([token.type for token in lexer.tokens],
                         [TokenType.FOR, TokenType.DO, TokenType.IDENT, TokenType.IDENT, TokenType.EOF])

    def test_scopes_and_types(self):
        self.assertFalse(analyze('int i = 5; for (int i = i; i > 0; i = i - 1) { int i = 3; print(i); } print(i);'))
        self.assertFalse(analyze('int i = 0; for (i = 0; i < 2; i = i + 1) {} print(i);'))
        for source in (
            'for (int i = 0; i < 2; i = i + 1) {} print(i);',
            'for (int i = 0; i < 2; i = i + 1) { int local = 1; } print(local);',
            'for (int i = 0; i; i = i + 1) {}',
            'for (int i = 0; true; i = true) {}',
            'do { int x = 0; } while (x < 1);',
            'do {} while (1);',
        ):
            with self.subTest(source=source):
                self.assertTrue(analyze(source))

    def test_syntax_requires_clauses_braces_and_semicolon(self):
        for source in (
            'for (; true; i = 1) {}', 'for (int i = 0; true; i = 1) print(i);',
            'for (int i = 0; true; i++) {}', 'do print(1); while (false);',
            'do {} while (false)',
        ):
            with self.subTest(source=source), self.assertRaises(ParserError):
                analyze(source)

    @unittest.skipUnless(shutil.which('nasm') and shutil.which('ld'), 'NASM y ld son necesarios')
    def test_execute_loops(self):
        source = '''int mondongo() {
            int i = 99;
            for (int i = 0; i < 0; i = i + 1) { print(999); }
            for (int i = 0; i < 1; i = i + 1) { print(i); }
            for (int i = 0; i < 3; i = i + 1) {
                if (i == 1) { print(10); } else { print(i); }
                for (int j = 0; j < 2; j = j + 1) { print(j + 20); }
            }
            print(i);
            for (i = 0; i < 2; i = i + 1) { print(i + 30); }
            int x = 0; do { x = x + 1; print(x + 40); } while (false);
            do { x = x + 1; } while (x < 3); print(x);
            while (x > 1) { x = x - 1; print(x + 50); }
        }'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'loops.dnc'
            path.write_text(source, encoding='utf-8')
            for args in (['--emit-asm', str(path)], [str(path)]):
                result = subprocess.run([sys.executable, str(ROOT / 'dnc.py'), *args], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(path.with_suffix('.asm').exists())
            result = subprocess.run([str(path.with_suffix(''))], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, '0\n0\n20\n21\n10\n20\n21\n2\n20\n21\n99\n30\n31\n41\n3\n52\n51\n')
