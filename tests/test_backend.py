import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from backend.ir import IRGenerator
from lexer.dnc_lexer import Lexer
from parser import Parser
from semantic import SemanticAnalyzer

ROOT = Path(__file__).resolve().parent.parent


def generate(source):
    lexer = Lexer(source)
    lexer.scan()
    program = Parser(lexer.get_all_tokens()).parse_program()
    assert SemanticAnalyzer().analyze(program)
    generator = IRGenerator()
    return generator, generator.generate(program)


class BackendTests(unittest.TestCase):
    def test_scopes_and_loop_ir(self):
        generator, instructions = generate('''int mondongo() {
            int x = 2; { int x = x + 1; print(x); }
            while (x > 0) { x = x - 1; } print(x);
        }''')
        self.assertEqual(len(generator.variables), 2)
        outer, inner = generator.variables
        self.assertNotEqual(outer, inner)
        add = next(i for i in instructions if i.op == 'ADD')
        self.assertEqual(add.left, outer)
        labels = [i.result for i in instructions if i.op == 'LABEL']
        self.assertEqual(len(labels), len(set(labels)))
        self.assertLess(next(i for i, x in enumerate(instructions) if x.op == 'LABEL'),
                        next(i for i, x in enumerate(instructions) if x.op == 'GT'))

    @unittest.skipUnless(shutil.which('nasm') and shutil.which('ld'), 'NASM y ld son necesarios')
    def test_compiled_program(self):
        source = '''int mondongo() {
            int x = 2 + 3 * 4; print(x); print((2 + 3) * 4);
            print(-7 / 3); print(7 / -3); print(-2147483648);
            print(-2 < -1); print(-1 == -1); print(1 != 2);
            print(2 <= 2); print(3 >= 4); print(3 > 2); print(!false);
            if (false) { print(999); } else { print(10); }
            if (true) { print(11); } else { print(999); }
            while (x < 0) { print(999); }
            int i = 0; while (i < 3) { print(i); i = i + 1; }
            { int x = x + 1; print(x); { int x = 8; print(x); } }
            print(x); int z; z = 5; z = z - 2; print(z);
        }'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sample.dnc'
            path.write_text(source, encoding='utf-8')
            result = subprocess.run([sys.executable, str(ROOT / 'dnc.py'), str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn('14\n', result.stdout)
            result = subprocess.run([str(path.with_suffix(''))], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, '14\n20\n-2\n-2\n-2147483648\n1\n1\n1\n1\n0\n1\n1\n10\n11\n0\n1\n2\n15\n8\n14\n3\n')

    def test_cli_modes_and_semantic_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sample.dnc'
            path.write_text('int mondongo() { int x = 1; print(x); }', encoding='utf-8')
            for mode in ('--check', '--emit-ir', '--emit-asm'):
                result = subprocess.run([sys.executable, str(ROOT / 'dnc.py'), mode, str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                if mode == '--emit-ir':
                    self.assertIn('COPY x#0 1', result.stdout)
            self.assertIn('global _start', path.with_suffix('.asm').read_text())
            path.with_suffix('.asm').unlink()
            path.write_text('int mondongo() { print(missing); }', encoding='utf-8')
            result = subprocess.run([sys.executable, str(ROOT / 'dnc.py'), '--emit-asm', str(path)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('no está declarada', result.stderr)
            self.assertFalse(path.with_suffix('.asm').exists())

    def test_missing_assembler_and_assembler_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'sample.dnc'
            source.write_text('int mondongo() {}', encoding='utf-8')
            env = dict(os.environ, PATH=directory)
            command = [sys.executable, str(ROOT / 'dnc.py'), str(source)]
            result = subprocess.run(command, env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('No se encontró la herramienta NASM', result.stderr)
            fake = root / 'nasm'
            fake.write_text('#!/bin/sh\necho fallo >&2\nexit 1\n', encoding='utf-8')
            fake.chmod(0o755)
            result = subprocess.run(command, env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Error al ejecutar NASM', result.stderr)
            self.assertFalse(source.with_suffix('').exists())
