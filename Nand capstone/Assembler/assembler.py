#!/usr/bin/env python3
"""
Hack Assembler  (Nand to Tetris - I, ETCCNT301 Capstone, Part B)

Roll number ends in 242  ->  K = 42
K mod 3 = 0              ->  extra feature: save all labels and variables
                             with their addresses in symbols.txt

Usage:
    python assembler.py Prog.asm            # writes Prog.hack and symbols.txt
    python assembler.py Prog.asm out.hack   # custom output name
"""

import os
import sys

K = 42  # last two digits of roll number

# ---------------------------------------------------------------- tables
COMP = {
    "0":   "0101010", "1":   "0111111", "-1":  "0111010",
    "D":   "0001100", "A":   "0110000", "!D":  "0001101",
    "!A":  "0110001", "-D":  "0001111", "-A":  "0110011",
    "D+1": "0011111", "A+1": "0110111", "D-1": "0001110",
    "A-1": "0110010", "D+A": "0000010", "D-A": "0010011",
    "A-D": "0000111", "D&A": "0000000", "D|A": "0010101",
    # same operations using M (a-bit = 1)
    "M":   "1110000", "!M":  "1110001", "-M":  "1110011",
    "M+1": "1110111", "M-1": "1110010", "D+M": "1000010",
    "D-M": "1010011", "M-D": "1000111", "D&M": "1000000",
    "D|M": "1010101",
}

DEST = {
    "":    "000", "M":   "001", "D":   "010", "MD":  "011",
    "A":   "100", "AM":  "101", "AD":  "110", "AMD": "111",
}

JUMP = {
    "":    "000", "JGT": "001", "JEQ": "010", "JGE": "011",
    "JLT": "100", "JNE": "101", "JLE": "110", "JMP": "111",
}


def predefined_symbols():
    table = {f"R{i}": i for i in range(16)}
    table.update({
        "SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4,
        "SCREEN": 16384, "KBD": 24576,
    })
    return table


class AsmError(Exception):
    """Assembly error carrying the original source line number."""

    def __init__(self, line_no, message):
        super().__init__(f"Line {line_no}: {message}")
        self.line_no = line_no


# ---------------------------------------------------------------- helpers
def clean(line):
    """Remove comments and all whitespace."""
    line = line.split("//", 1)[0]
    return "".join(line.split())


def valid_symbol(name):
    if not name or name[0].isdigit():
        return False
    return all(c.isalnum() or c in "_.$:" for c in name)


# ---------------------------------------------------------------- pass 1
def first_pass(lines):
    """Strip comments/blank lines, record label addresses.

    Returns (instructions, symbols, labels) where instructions is a list of
    (source_line_number, text) and labels is the set of user labels.
    """
    symbols = predefined_symbols()
    labels = set()
    instructions = []

    for line_no, raw in enumerate(lines, start=1):
        text = clean(raw)
        if not text:
            continue

        if text.startswith("("):
            if not text.endswith(")"):
                raise AsmError(line_no, f"invalid label '{text}' (missing ')')")
            name = text[1:-1]
            if not valid_symbol(name):
                raise AsmError(line_no, f"invalid label name '{name}'")
            if name in symbols:
                raise AsmError(line_no, f"label '{name}' is already defined")
            symbols[name] = len(instructions)   # address of NEXT instruction
            labels.add(name)
        else:
            instructions.append((line_no, text))

    return instructions, symbols, labels


# ---------------------------------------------------------------- pass 2
def encode_a(line_no, text, symbols, variables, next_var):
    """Encode an A-instruction. Returns (bits, next_free_variable_address)."""
    value = text[1:]
    if value == "":
        raise AsmError(line_no, "empty A-instruction '@'")

    if value.isdigit():
        number = int(value)
        if number > 32767:
            raise AsmError(line_no, f"address {number} out of range (0-32767)")
    else:
        if not valid_symbol(value):
            raise AsmError(line_no, f"invalid symbol '{value}'")
        if value not in symbols:
            symbols[value] = next_var          # new variable
            variables.add(value)
            next_var += 1
        number = symbols[value]

    return format(number, "016b"), next_var


def encode_c(line_no, text):
    """Encode a C-instruction  dest=comp;jump."""
    dest, comp, jump = "", text, ""

    if "=" in comp:
        dest, comp = comp.split("=", 1)
    if ";" in comp:
        comp, jump = comp.split(";", 1)

    if dest not in DEST:
        raise AsmError(line_no, f"invalid destination '{dest}'")
    if comp not in COMP:
        raise AsmError(line_no, f"invalid instruction (bad computation '{comp}')")
    if jump not in JUMP:
        raise AsmError(line_no, f"invalid jump '{jump}'")

    return "111" + COMP[comp] + DEST[dest] + JUMP[jump]


def second_pass(instructions, symbols):
    """Translate every instruction to 16 bits. Variables start at RAM 16."""
    out = []
    variables = set()
    next_var = 16

    for line_no, text in instructions:
        if text.startswith("@"):
            bits, next_var = encode_a(line_no, text, symbols, variables, next_var)
        else:
            bits = encode_c(line_no, text)
        out.append(bits)

    return out, variables


# ---------------------------------------------------------------- feature
def write_symbols(path, symbols, labels, variables):
    """K mod 3 == 0 feature: save all labels and variables with addresses."""
    with open(path, "w") as f:
        f.write(f"# Symbol table  (K = {K})\n")
        f.write("# Labels  (ROM address)\n")
        for name in sorted(labels, key=lambda n: symbols[n]):
            f.write(f"{name:<20}{symbols[name]}\n")
        f.write("\n# Variables  (RAM address)\n")
        for name in sorted(variables, key=lambda n: symbols[n]):
            f.write(f"{name:<20}{symbols[name]}\n")


# ---------------------------------------------------------------- main
def assemble(asm_path, hack_path=None):
    if hack_path is None:
        hack_path = os.path.splitext(asm_path)[0] + ".hack"

    with open(asm_path) as f:
        lines = f.read().splitlines()

    instructions, symbols, labels = first_pass(lines)
    binary, variables = second_pass(instructions, symbols)

    with open(hack_path, "w", newline="\n") as f:
        f.write("\n".join(binary) + ("\n" if binary else ""))

    symbols_path = os.path.join(os.path.dirname(os.path.abspath(hack_path)),
                                "symbols.txt")
    write_symbols(symbols_path, symbols, labels, variables)

    print(f"Assembled {len(binary)} instructions -> {hack_path}")
    print(f"Symbols  ({len(labels)} labels, {len(variables)} variables) "
          f"-> {symbols_path}")


def main():
    if len(sys.argv) not in (2, 3):
        print("Usage: python assembler.py Prog.asm [Prog.hack]")
        sys.exit(1)
    try:
        assemble(*sys.argv[1:])
    except FileNotFoundError as e:
        print(f"Error: cannot open {e.filename}")
        sys.exit(1)
    except AsmError as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()