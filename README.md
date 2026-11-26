# Integrantes
1. Diego Jose Urbina Reyes (00544424)
2. Kevin Isaac Perez Obando (00544024)
3. Luis Guillermo Orozco Lazo (00588124)
4. Daniel Alejandro Melendez Delgado (00078623)

# Definitely Not C (DNC)

**Definitely Not C (DNC)** es un proyecto educativo desarrollado en Python que implementa un analizador para un subconjunto del lenguaje C.

El proyecto comprende las siguientes etapas:

- **Análisis léxico:** reconoce los elementos del código y los convierte en tokens.
- **Análisis sintáctico:** verifica la estructura del programa mediante un parser descendente recursivo y construye un árbol de sintaxis abstracta (AST).
- **Análisis semántico:** comprueba declaraciones de variables, ámbitos (scopes) y compatibilidad de tipos.
- **Generación de código:** produce código intermedio de tres direcciones y ensamblador NASM para Linux x86-64.

La gramática del lenguaje se encuentra en [docs/dnc_ebnf.txt](docs/dnc_ebnf.txt).

DNC compila programas para Linux x86-64. La instrucción `print` escribe valores enteros o booleanos (0 o 1), seguidos de un salto de línea.

## 1. Requisitos

- Python 3.
- Para compilar ejecutables: Linux x86-64, NASM y el enlazador `ld` (GNU binutils). Las demostraciones y la validación solo requieren Python.
- El código fuente del proyecto.

No es necesario utilizar un IDE.

Todos los comandos deben ejecutarse desde la **carpeta raíz del proyecto**, donde se encuentra `dnc.py`.

## 2. Ejecución en Ubuntu

Abrir una terminal en la carpeta del proyecto.

Para verificar que Python está instalado:

```bash
python3 --version
```

### Análisis léxico

```bash
python3 -m demo.lexer_demo demo/samples/valid.dnc
```

Muestra los tokens reconocidos, sus tipos, lexemas, posiciones y el total de tokens, incluyendo EOF.

### Análisis semántico

```bash
python3 -m demo.semantic_demo demo/samples/valid.dnc
```

Procesa el programa y muestra las tablas de símbolos de los diferentes ámbitos, incluyendo los nombres y tipos de las variables.

### Ejemplos con errores

Error léxico:

```bash
python3 -m demo.lexer_demo demo/samples/lexical_error.dnc
```

Error semántico:

```bash
python3 -m demo.semantic_demo demo/samples/semantic_error.dnc
```

Estos ejemplos permiten observar cómo el analizador identifica y reporta los errores.

## 3. Ejecución en Windows

Abrir PowerShell o CMD en la carpeta raíz del proyecto.

Verificar que Python está instalado:

```powershell
py -3 --version
```

### Análisis léxico

```powershell
py -3 -m demo.lexer_demo demo/samples/valid.dnc
```

### Análisis semántico

```powershell
py -3 -m demo.semantic_demo demo/samples/valid.dnc
```

### Ejemplos con errores

Error léxico:

```powershell
py -3 -m demo.lexer_demo demo/samples/lexical_error.dnc
```

Error semántico:

```powershell
py -3 -m demo.semantic_demo demo/samples/semantic_error.dnc
```

**Nota:** Si `py -3` no está disponible, se puede intentar con `python`, siempre que Python esté instalado y configurado en el PATH.

## 4. Uso del compilador

Para validar, inspeccionar el código intermedio o generar únicamente ensamblador:

```bash
python3 dnc.py --check programa.dnc
python3 dnc.py --emit-ir programa.dnc
python3 dnc.py --emit-asm programa.dnc  # genera programa.asm
```

Para compilar y luego ejecutar en Linux x86-64:

```bash
python3 dnc.py programa.dnc  # genera programa, sin ejecutarlo
./programa
```

El compilador invoca `nasm -f elf64` y `ld`; el ejecutable usa llamadas al sistema Linux y no necesita libc. Los enteros y booleanos ocupan 32 bits; las variables sin inicializar tienen valor indeterminado. La división entera usa división con signo y trunca hacia cero; dividir por cero o desbordar la división provoca una excepción del procesador. El programa termina implícitamente con estado 0.

DNC admite ciclos `while`, `for` y `do-while`, siempre con un bloque entre llaves:

```c
int mondongo() {
    for (int i = 0; i < 3; i = i + 1) {
        print(i);
    }
    int x = 0;
    do {
        x = x + 1;
    } while (x < 3);
}
```

En `for` se requieren inicializador (declaración o asignación), condición booleana y actualización por asignación. Una variable declarada en el inicializador existe solo dentro del ciclo. El cuerpo de `do-while` se ejecuta al menos una vez; el punto y coma final es obligatorio.

## 5. Funcionamiento del analizador

### Lexer

Recorre el código fuente y genera tokens con su tipo, lexema, línea y columna. También detecta caracteres no reconocidos.

### Parser

Recibe la lista de tokens y utiliza funciones basadas en las producciones de la gramática EBNF para verificar que el programa tenga una estructura válida.

Si el análisis es correcto, construye un AST. Si encuentra un error sintáctico, lo reporta con su ubicación.

### Analizador semántico

Recorre el AST y verifica:

- Que las variables utilizadas hayan sido declaradas y sean accesibles desde su ámbito.
- Que no existan declaraciones duplicadas dentro del mismo ámbito.
- Que las asignaciones y operaciones respeten los tipos de datos.
- Que las condiciones y los operadores reciban los tipos correspondientes.

Los bloques anidados pueden declarar variables con nombres existentes en ámbitos exteriores. Para resolver un identificador, el analizador busca desde el ámbito más interno hacia los exteriores.

DNC admite `int` y `bool`, sin conversiones implícitas entre estos tipos. No implementa comprobaciones de inicialización definitiva.

El algoritmo del análisis semántico se documenta en [SEMANTIC_ANALYZER_ALGORITHM.md](tasks/semantic/SEMANTIC_ANALYZER_ALGORITHM.md).

## 6. Pruebas automatizadas

Para ejecutar las pruebas del proyecto:

**Ubuntu:**

```bash
python3 -m unittest discover -s tests
```

**Windows:**

```powershell
py -3 -m unittest discover -s tests
```

Estas pruebas permiten verificar el comportamiento de los componentes implementados.

## 7. Reflexión: límites de una gramática libre de contexto (CFG)

Una gramática libre de contexto (CFG) permite definir la estructura sintáctica de un lenguaje. Por ejemplo, puede establecer cómo se escribe una declaración, una asignación o un bloque de instrucciones.

Sin embargo, existen verificaciones semánticas que no pueden expresarse de manera general mediante una CFG por sí sola.

Un ejemplo es la regla **«toda variable utilizada debe haber sido declarada previamente»**. Para comprobarla, no basta con reconocer que una instrucción contiene un identificador: también debemos recordar qué variables se declararon y determinar si son accesibles desde el ámbito donde se utilizan.

Lo mismo sucede con la detección de declaraciones duplicadas y la comprobación de tipos. Estas verificaciones requieren conservar y consultar información obtenida durante el análisis del programa.

Esto se relaciona con los **lenguajes sensibles al contexto**, que permiten expresar restricciones donde la validez de ciertos elementos depende del contexto que los rodea. Por ejemplo, comprobar la correspondencia entre nombres de identificadores arbitrarios exige relaciones que una CFG no puede imponer de forma general.

En DNC resolvemos estas limitaciones separando el análisis sintáctico del semántico. El Parser construye el AST siguiendo nuestra CFG, mientras que el analizador semántico utiliza tablas de símbolos y ámbitos para realizar las verificaciones adicionales.

Por tanto, **un programa puede cumplir todas las reglas sintácticas y aun así ser semánticamente incorrecto**. Esta es una de las principales conclusiones del proyecto.
