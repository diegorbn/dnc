"""Simple three-address instructions generated from a validated AST.

Instrucciones de tres direcciones generadas desde un AST validado.
"""
from dataclasses import dataclass

from parser import ast


@dataclass(frozen=True)
class Constant:
    """Valor entero inmediato en el codigo intermedio."""
    value: int

    def __str__(self):
        return str(self.value)


@dataclass(frozen=True)
class Variable:
    """Variable con identificador unico, incluso entre ambitos anidados."""
    id: int
    name: str

    def __str__(self):
        return f"{self.name}#{self.id}"


@dataclass(frozen=True)
class Temporary:
    """Resultado intermedio de una expresion."""
    id: int

    def __str__(self):
        return f"t{self.id}"


@dataclass(frozen=True)
class Label:
    """Destino identificado de un salto."""
    id: int

    def __str__(self):
        return f"L{self.id}"


@dataclass(frozen=True)
class Instruction:
    """Operacion intermedia con resultado y hasta dos operandos."""
    op: str
    result: object = None
    left: object = None
    right: object = None

    def __str__(self):
        return " ".join(str(x) for x in (self.op, self.result, self.left, self.right) if x is not None)


class IRGenerator:
    """Convierte un AST validado en instrucciones de tres direcciones."""

    def __init__(self):
        self.instructions = []
        self.variables = []
        self.scopes = []
        self.temporary_count = 0
        self.label_count = 0

    def emit(self, op, result=None, left=None, right=None):
        """Agrega una instruccion a la secuencia generada."""
        self.instructions.append(Instruction(op, result, left, right))

    def temp(self):
        """Crea un temporal con identificador unico."""
        value = Temporary(self.temporary_count)
        self.temporary_count += 1
        return value

    def label(self):
        """Crea una etiqueta de salto unica."""
        value = Label(self.label_count)
        self.label_count += 1
        return value

    def resolve(self, name):
        """Busca la variable declarada en el ambito activo mas cercano."""
        return next(scope[name] for scope in reversed(self.scopes) if name in scope)

    def generate(self, program):
        """Genera y devuelve las instrucciones del cuerpo del programa."""
        self.block(program.body)
        return self.instructions

    def block(self, block):
        """Genera las sentencias del bloque dentro de un nuevo ambito."""
        self.scopes.append({})
        for statement in block.statements:
            self.statement(statement)
        self.scopes.pop()

    def statement(self, node):
        """Traduce una sentencia, incluidos sus saltos y ambitos."""
        if isinstance(node, ast.Block):
            self.block(node)
        elif isinstance(node, ast.Declaration):
            # Initializers resolve in the enclosing environment, as in semantic analysis.
            # El inicializador se resuelve antes de declarar la nueva variable.
            value = self.expression(node.initializer) if node.initializer else None
            variable = Variable(len(self.variables), node.name_token.lexeme)
            self.variables.append(variable)
            self.scopes[-1][variable.name] = variable
            if value is not None:
                self.emit('COPY', variable, value)
        elif isinstance(node, ast.Assignment):
            self.emit('COPY', self.resolve(node.name_token.lexeme), self.expression(node.value))
        elif isinstance(node, ast.Print):
            self.emit('PRINT', self.expression(node.value))
        elif isinstance(node, ast.If):
            otherwise = self.label()
            self.emit('JUMP_IF_FALSE', otherwise, self.expression(node.condition))
            self.block(node.then_block)
            if node.else_block is not None:
                end = self.label()
                self.emit('JMP', end)
                self.emit('LABEL', otherwise)
                self.block(node.else_block)
                self.emit('LABEL', end)
            else:
                self.emit('LABEL', otherwise)
        elif isinstance(node, ast.While):
            start, end = self.label(), self.label()
            self.emit('LABEL', start)
            self.emit('JUMP_IF_FALSE', end, self.expression(node.condition))
            self.block(node.body)
            self.emit('JMP', start)
            self.emit('LABEL', end)
        elif isinstance(node, ast.For):
            self.scopes.append({})
            self.statement(node.initializer)
            start, end = self.label(), self.label()
            self.emit('LABEL', start)
            self.emit('JUMP_IF_FALSE', end, self.expression(node.condition))
            self.block(node.body)
            self.statement(node.update)
            self.emit('JMP', start)
            self.emit('LABEL', end)
            self.scopes.pop()
        elif isinstance(node, ast.DoWhile):
            start, end = self.label(), self.label()
            self.emit('LABEL', start)
            self.block(node.body)
            self.emit('JUMP_IF_FALSE', end, self.expression(node.condition))
            self.emit('JMP', start)
            self.emit('LABEL', end)
        else:
            raise TypeError(f"Sentencia AST desconocida: {type(node).__name__}")

    def expression(self, node):
        """Genera las operaciones de una expresion y devuelve su resultado."""
        if isinstance(node, ast.IntLiteral):
            return Constant(int(node.token.lexeme))
        if isinstance(node, ast.BoolLiteral):
            return Constant(int(node.token.lexeme == 'true'))
        if isinstance(node, ast.Identifier):
            return self.resolve(node.token.lexeme)
        if isinstance(node, ast.Unary):
            value = self.expression(node.operand)
            if node.operator_token.lexeme == '+':
                return value
            result = self.temp()
            self.emit('NEG' if node.operator_token.lexeme == '-' else 'NOT', result, value)
            return result
        if isinstance(node, ast.Binary):
            left, right = self.expression(node.left), self.expression(node.right)
            result = self.temp()
            op = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV', '==': 'EQ',
                  '!=': 'NE', '<': 'LT', '<=': 'LE', '>': 'GT', '>=': 'GE'}[node.operator_token.lexeme]
            self.emit(op, result, left, right)
            return result
        raise TypeError(f"Expresión AST desconocida: {type(node).__name__}")
