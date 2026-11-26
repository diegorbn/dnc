"""Command-line entry point for the DNC compiler.

Punto de entrada de linea de comandos del compilador DNC.
"""

import argparse
import sys
import subprocess
import tempfile
from pathlib import Path

from lexer.dnc_lexer import Lexer
from parser import Parser, ParserError
from semantic import SemanticAnalyzer
from backend.ir import IRGenerator
from backend.nasm import generate_assembly



class SpanishHelpFormatter(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, prefix="uso: ")


class SpanishArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: error: argumentos no válidos\n")


def main():
    """Validate and compile a UTF-8 DNC source file.

    Valida y compila un archivo fuente DNC codificado en UTF-8.
    """
    parser = SpanishArgumentParser(
        description="Compilar un archivo fuente DNC para Linux x86-64.",
        usage="%(prog)s [-h] [--check | --emit-asm | --emit-ir] archivo",
        add_help=False,
        formatter_class=SpanishHelpFormatter,
    )
    parser._positionals.title = "argumentos posicionales"
    parser._optionals.title = "opciones"
    parser.add_argument("-h", "--help", action="help", help="mostrar esta ayuda y salir")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="validar la sintaxis y la semántica")
    modes.add_argument("--emit-asm", action="store_true", help="generar ensamblador NASM")
    modes.add_argument("--emit-ir", action="store_true", help="mostrar el código intermedio")
    parser.add_argument("file", nargs="?", type=Path, metavar="archivo",
                        help="ruta del archivo fuente DNC")
    args, unknown = parser.parse_known_args()
    if unknown:
        parser.print_usage(sys.stderr)
        parser.exit(2, f"{parser.prog}: error: argumentos no reconocidos: {' '.join(unknown)}\n")
    if args.file is None:
        parser.print_usage(sys.stderr)
        parser.exit(2, f"{parser.prog}: error: falta el argumento obligatorio: archivo\n")

    try:
        source = args.file.read_text(encoding="utf-8")
        lexer = Lexer(source)
        lexer.scan()
    except OSError as error:
        parser.exit(1, f"No se pudo leer el archivo {args.file}: error del sistema {error.errno}\n")
    except UnicodeError:
        parser.exit(1, f"El archivo {args.file} no contiene texto UTF-8 válido\n")
    except ValueError as error:
        parser.exit(1, f"{error}\n")

    try:
        program = Parser(lexer.get_all_tokens()).parse_program()
    except ParserError as error:
        parser.exit(1, f"{error}\n")
    analyzer = SemanticAnalyzer()
    if not analyzer.analyze(program):
        parser.exit(1, "\n".join(str(error) for error in analyzer.errors) + "\n")
    if args.check:
        return

    generator = IRGenerator()
    instructions = generator.generate(program)
    if args.emit_ir:
        for instruction in instructions:
            print(instruction)
        return
    assembly = generate_assembly(instructions, generator.variables)
    try:
        if args.emit_asm:
            output = args.file.with_suffix('.asm')
            if output == args.file:
                parser.exit(1, "El archivo de salida coincide con el archivo fuente\n")
            output.write_text(assembly, encoding='utf-8')
            print(f"Ensamblador generado: {output}")
            return
        output = args.file.with_suffix('')
        if output == args.file:
            parser.exit(1, "El archivo de salida coincide con el archivo fuente\n")
        with tempfile.TemporaryDirectory() as directory:
            asm = Path(directory) / 'program.asm'
            obj = Path(directory) / 'program.o'
            exe = Path(directory) / 'program'
            asm.write_text(assembly, encoding='utf-8')
            for command, tool in ((['nasm', '-f', 'elf64', '-o', str(obj), str(asm)], 'NASM'),
                                  (['ld', '-o', str(exe), str(obj)], 'ld')):
                try:
                    result = subprocess.run(command, capture_output=True, text=True)
                except FileNotFoundError:
                    parser.exit(1, f"No se encontró la herramienta {tool}\n")
                if result.returncode:
                    parser.exit(1, f"Error al ejecutar {tool}:\n{result.stderr}")
            output.write_bytes(exe.read_bytes())
            output.chmod(0o755)
        print(f"Ejecutable generado: {output}")
    except OSError as error:
        parser.exit(1, f"No se pudo generar el archivo: error del sistema {error.errno}\n")


if __name__ == "__main__":
    main()
