"""Translate structured TAC into Linux x86-64 NASM assembly.

Traduce codigo de tres direcciones a NASM para Linux x86-64.
"""
from .ir import Constant, Variable, Temporary


def generate_assembly(instructions, variables):
    """Traduce el codigo intermedio a ensamblador NASM para Linux x86-64."""
    # Cada variable y temporal ocupa cuatro bytes; el marco se alinea a 16.
    slots = {variable: 4 * (i + 1) for i, variable in enumerate(variables)}
    for instruction in instructions:
        for operand in (instruction.result, instruction.left, instruction.right):
            if isinstance(operand, Temporary) and operand not in slots:
                slots[operand] = 4 * (len(slots) + 1)
    frame = (len(slots) * 4 + 15) // 16 * 16

    def value(operand):
        """Formatea una constante o una posicion de la pila como operando NASM."""
        if isinstance(operand, Constant):
            # NASM immediates are reduced to the target 32-bit representation.
            # Los valores inmediatos se reducen a su representacion de 32 bits.
            return str(operand.value & 0xffffffff)
        if isinstance(operand, (Variable, Temporary)):
            return f"dword [rbp - {slots[operand]}]"
        raise TypeError(f"Operando IR desconocido: {operand}")

    lines = ['global _start', 'section .text', '_start:', '    push rbp',
             '    mov rbp, rsp', f'    sub rsp, {frame}']
    for ins in instructions:
        op = ins.op
        if op == 'LABEL':
            lines.append(f'{ins.result}:')
        elif op == 'JMP':
            lines.append(f'    jmp {ins.result}')
        elif op == 'JUMP_IF_FALSE':
            lines.extend([f'    mov eax, {value(ins.left)}', '    test eax, eax', f'    jz {ins.result}'])
        elif op == 'PRINT':
            lines.extend([f'    mov edi, {value(ins.result)}', '    call print_int'])
        else:
            lines.append(f'    mov eax, {value(ins.left)}')
            if op in ('ADD', 'SUB', 'MUL', 'DIV', 'EQ', 'NE', 'LT', 'LE', 'GT', 'GE'):
                lines.append(f'    mov ecx, {value(ins.right)}')
                if op == 'DIV':
                    lines.extend(['    cdq', '    idiv ecx'])
                elif op in ('ADD', 'SUB', 'MUL'):
                    lines.append(f"    { {'ADD': 'add', 'SUB': 'sub', 'MUL': 'imul'}[op]} eax, ecx")
                else:
                    condition = {'EQ': 'e', 'NE': 'ne', 'LT': 'l', 'LE': 'le', 'GT': 'g', 'GE': 'ge'}[op]
                    lines.extend(['    cmp eax, ecx', f'    set{condition} al', '    movzx eax, al'])
            elif op == 'NEG':
                lines.append('    neg eax')
            elif op == 'NOT':
                lines.extend(['    test eax, eax', '    sete al', '    movzx eax, al'])
            elif op != 'COPY':
                raise ValueError(f"Instrucción IR desconocida: {op}")
            lines.append(f'    mov {value(ins.result)}, eax')
    lines.extend(['    mov rsp, rbp', '    pop rbp', '    mov eax, 60', '    xor edi, edi', '    syscall'])
    # Build the decimal representation backwards in a local buffer. 64-bit
    # negation handles the smallest signed 32-bit integer without overflow.
    # Los digitos se escriben en orden inverso; negar en 64 bits evita
    # desbordamiento con el menor entero con signo de 32 bits.
    lines.extend(['', 'print_int:', '    sub rsp, 40', '    lea rsi, [rsp + 39]',
                  '    mov byte [rsi], 10', '    movsxd rax, edi', '    xor r8d, r8d',
                  '    test rax, rax', '    jns .digits', '    neg rax', '    mov r8d, 1',
                  '.digits:', '    mov ecx, 10', '.loop:', '    xor edx, edx',
                  '    div rcx', "    add dl, '0'", '    dec rsi', '    mov [rsi], dl',
                  '    test rax, rax', '    jnz .loop', '    test r8d, r8d',
                  '    jz .write', '    dec rsi', "    mov byte [rsi], '-'", '.write:',
                  '    lea rdx, [rsp + 40]', '    sub rdx, rsi', '    mov eax, 1',
                  '    mov edi, 1', '    syscall', '    add rsp, 40', '    ret', ''])
    return '\n'.join(lines)
