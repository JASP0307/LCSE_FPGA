#!/usr/bin/env python3
"""
pic_asm.py: ensamblador del PIC de LCSE (PROGRAM -> ROM.vhd).

Sustituye al compilador del profesor, que no tenemos. Sigue la sintaxis del
enunciado (sección 9) y genera ROM.vhd con el mismo formato que el original:
una constante Wn por palabra, escrita con las constantes de PIC_pkg, y un
'with Program_counter select'.

Uso (desde LCSE_FPGA/):
    python PIC/pic_asm.py PIC/PROGRAM                 # escribe PIC/ROM.vhd
    python PIC/pic_asm.py PIC/PROGRAM --list          # además, listado dirección/palabra
    python PIC/pic_asm.py PIC/PROGRAM --check PIC/ROM.vhd   # solo compara, no escribe

Validación: con el PROGRAM original, la salida es idéntica byte a byte al
ROM.vhd del profesor (--check).

Sintaxis admitida:
    NOMBRE : valor          constante (valor en Xhex, Bbin o decimal)
    #ETIQUETA [instrucción] etiqueta (no en una línea con salto)
    ; ...                   comentario
    ADD SUB SHIFTL SHIFTR AND OR XOR CMPE CMPG CMPL ASCII2BIN BIN2ASCII SEND
    RETI                    fin de la rutina de interrupción (una palabra)
    JMP #etq | Xdir         JMPT (o JMPTRUE) #etq | Xdir
    LD .A|.B|.INDEX, .ACC
    LD .A|.B|.INDEX|.ACC, valor | [dir]
    LDI .A|.B|.INDEX|.ACC, [dir]
    WR [.ACC,] dir          WRI [.ACC,] dir

Para añadir una instrucción nueva: definir su constante en PIC_pkg.vhd y
añadir una entrada a SIMPLE (una palabra, sin operandos) o a JUMPS (dos
palabras, con destino). El ensamblador comprueba contra PIC_pkg que cada
palabra mida 12 bits, así que una constante mal escrita da error.

Interrupción: RETI es tipo 2 con la constante RETI de PIC_pkg ("000010") y
ocupa una sola palabra (la CPU no pasa por Op_Fetch). Si el programa define la
etiqueta #VECTOR, tiene que caer en VECTOR_ADDR, la dirección fija que la CPU
carga en el PC al aceptar INT.

Tamaño: el PC es de 9 bits, así que caben 512 palabras (0x000-0x1FF) y los
destinos de salto llegan a 0x1FF. Los datos de LD/WR siguen siendo de 8 bits
(bus de datos), y uno mayor de 0xFF da error.
"""

import argparse
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Tablas de instrucciones (expresiones VHDL con las constantes de PIC_pkg)
# ---------------------------------------------------------------------------

# Una palabra, sin operandos
SIMPLE = {
    "ADD":       'X"0" & TYPE_1 & ALU_ADD',
    "SUB":       'X"0" & TYPE_1 & ALU_SUB',
    "SHIFTL":    'X"0" & TYPE_1 & ALU_SHIFTL',
    "SHIFTR":    'X"0" & TYPE_1 & ALU_SHIFTR',
    "AND":       'X"0" & TYPE_1 & ALU_AND',
    "OR":        'X"0" & TYPE_1 & ALU_OR',
    "XOR":       'X"0" & TYPE_1 & ALU_XOR',
    "CMPE":      'X"0" & TYPE_1 & ALU_CMPE',
    "CMPG":      'X"0" & TYPE_1 & ALU_CMPG',
    "CMPL":      'X"0" & TYPE_1 & ALU_CMPL',
    "ASCII2BIN": 'X"0" & TYPE_1 & ALU_ASCII2BIN',
    "BIN2ASCII": 'X"0" & TYPE_1 & ALU_BIN2ASCII',
    "SEND":      'X"0" & TYPE_4 & "000000"',
    "RETI":      'X"0" & TYPE_2 & RETI',
}

# Dos palabras: instrucción + dirección de destino
JUMPS = {
    "JMP":     'X"0" & TYPE_2 & JMP_UNCOND',
    "JMPT":    'X"0" & TYPE_2 & JMP_COND',
    "JMPTRUE": 'X"0" & TYPE_2 & JMP_COND',
}

REGS = {".A": "DST_A", ".B": "DST_B", ".INDEX": "DST_INDX", ".ACC": "DST_ACC"}

MAX_WORDS = 512  # el PC de la CPU es de 9 bits (ROM_Addr <= "000" & PC_reg)
MAX_DATA = 0xFF   # los datos (LD/WR) van por el bus de 8 bits: TMP_reg(7 downto 0)

VECTOR_ADDR = 0x002  # vector de interrupción: la CPU carga esta dirección en el PC

EOL = "\r\n"     # el ROM.vhd original usa CRLF


class AsmError(Exception):
    pass


# ---------------------------------------------------------------------------
# Valores y constantes
# ---------------------------------------------------------------------------

def parse_literal(tok):
    """Literal numérico -> (valor, formato) o None. Formato: 'hex' | 'bin'."""
    if re.fullmatch(r"[xX][0-9A-Fa-f]+", tok):
        return int(tok[1:], 16), "hex"
    if re.fullmatch(r"[bB][01]+", tok):
        return int(tok[1:], 2), "bin"
    if re.fullmatch(r"\d+", tok):
        return int(tok), "hex"   # el original no usa decimales; se emiten en hex
    return None


def check_range(val, where):
    if val > 0xFFF:
        raise AsmError(f"{where}: el valor 0x{val:X} no cabe en 12 bits (máx. 4095)")


def resolve_value(tok, consts, lineno):
    """Operando de dato: constante definida o literal."""
    if tok in consts:
        return consts[tok][0], consts[tok][1]
    lit = parse_literal(tok)
    if lit is None:
        raise AsmError(f"línea {lineno}: '{tok}' no es una constante definida ni un número")
    check_range(lit[0], f"línea {lineno}")
    return lit


def check_data(val, tok, lineno):
    """Operando de LD/WR: viaja por el bus de datos, de 8 bits."""
    if val > MAX_DATA:
        raise AsmError(f"línea {lineno}: el dato '{tok}' = 0x{val:X} no cabe en 8 bits "
                       f"(bus de datos)")


def data_word(val, fmt):
    """Palabra de dato (2ª palabra de LD/WR), con el formato del original."""
    if fmt == "bin":
        return f'"{val:012b}"'
    return f' X"{val:03X}"'


def jump_word(addr):
    """Dirección de salto (2ª palabra de JMP/JMPT): sin espacio delante."""
    return f'X"{addr:03X}"'


# ---------------------------------------------------------------------------
# Ensamblado
# ---------------------------------------------------------------------------

def split_operands(rest):
    rest = rest.strip()
    if not rest:
        return []
    return [op.strip() for op in rest.split(",")]


def instr_size(mnem, ops, lineno):
    """Número de palabras de una instrucción (para la 1ª pasada)."""
    if mnem in SIMPLE:
        return 1
    if mnem in JUMPS:
        return 2
    if mnem == "LD" and len(ops) == 2 and ops[1].upper() == ".ACC":
        return 1
    if mnem in ("LD", "LDI", "WR", "WRI"):
        return 2
    raise AsmError(f"línea {lineno}: instrucción desconocida '{mnem}'")


def parse_source(text):
    """1ª pasada: constantes, etiquetas y lista de instrucciones con su dirección."""
    consts = {}   # nombre -> (valor, formato, línea)
    labels = {}   # nombre -> (dirección, línea)
    instrs = []   # (dirección, mnemónico, operandos, línea, texto)
    addr = 0

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue

        m = re.fullmatch(r"([A-Za-z][A-Za-z0-9_]*)\s*:\s*(\S+)", line)
        if m:
            name, valtok = m.groups()
            if name in consts:
                raise AsmError(f"línea {lineno}: constante '{name}' ya definida "
                               f"en la línea {consts[name][2]}")
            lit = parse_literal(valtok)
            if lit is None:
                raise AsmError(f"línea {lineno}: valor '{valtok}' no válido para '{name}'")
            check_range(lit[0], f"línea {lineno}")
            if parse_literal(name) is not None:
                print(f"aviso: línea {lineno}: la constante '{name}' también se lee como "
                      f"número; en los operandos manda la constante", file=sys.stderr)
            consts[name] = (lit[0], lit[1], lineno)
            continue

        m = re.match(r"#([A-Za-z0-9_]+)\s*(.*)", line)
        if m:
            name, line = m.group(1), m.group(2).strip()
            if name in labels:
                raise AsmError(f"línea {lineno}: etiqueta '#{name}' ya definida "
                               f"en la línea {labels[name][1]}")
            labels[name] = (addr, lineno)
            if not line:
                continue
            if line.split()[0].upper() in JUMPS:
                raise AsmError(f"línea {lineno}: una etiqueta no puede ir en una línea "
                               f"con salto (enunciado, 9.3)")

        parts = line.split(None, 1)
        mnem = parts[0].upper()
        ops = split_operands(parts[1] if len(parts) > 1 else "")
        size = instr_size(mnem, ops, lineno)
        instrs.append((addr, mnem, ops, lineno, raw.strip()))
        addr += size

    return consts, labels, instrs, addr


def strip_brackets(op):
    if op.startswith("[") and op.endswith("]"):
        return op[1:-1].strip(), True
    return op, False


def encode(mnem, ops, consts, labels, lineno):
    """2ª pasada: lista de palabras (expresiones VHDL) de una instrucción."""
    def nops(n):
        if len(ops) != n:
            raise AsmError(f"línea {lineno}: {mnem} lleva {n} operando(s), tiene {len(ops)}")

    if mnem in SIMPLE:
        nops(0)
        return [SIMPLE[mnem]]

    if mnem in JUMPS:
        nops(1)
        tgt = ops[0]
        if tgt.startswith("#"):
            name = tgt[1:]
            if name not in labels:
                raise AsmError(f"línea {lineno}: etiqueta '{tgt}' no definida")
            addr = labels[name][0]
        else:
            lit = parse_literal(tgt)
            if lit is None or not tgt.upper().startswith("X"):
                raise AsmError(f"línea {lineno}: destino '{tgt}' no válido "
                               f"(solo #etiqueta o dirección en hex)")
            addr = lit[0]
        if addr >= MAX_WORDS:
            raise AsmError(f"línea {lineno}: destino 0x{addr:X} fuera de la ROM")
        return [JUMPS[mnem], jump_word(addr)]

    if mnem in ("LD", "LDI"):
        nops(2)
        dst, src = ops[0].upper(), ops[1]
        if dst not in REGS:
            raise AsmError(f"línea {lineno}: destino '{ops[0]}' no es un registro "
                           f"(.A, .B, .INDEX, .ACC)")
        if src.upper() == ".ACC":
            if mnem == "LDI" or dst == ".ACC":
                raise AsmError(f"línea {lineno}: entre registros solo vale LD .A|.B|.INDEX, .ACC")
            return [f'X"0" & TYPE_3 & LD & SRC_ACC & {REGS[dst]}']
        if src.upper() in REGS:
            raise AsmError(f"línea {lineno}: solo se puede copiar desde .ACC "
                           f"(LD {ops[0]}, {src} es ilegal)")
        inner, is_mem = strip_brackets(src)
        if mnem == "LDI":
            if not is_mem:
                raise AsmError(f"línea {lineno}: LDI necesita una dirección entre corchetes")
            source = "SRC_INDXD_MEM"
        else:
            source = "SRC_MEM" if is_mem else "SRC_CONSTANT"
        val, fmt = resolve_value(inner, consts, lineno)
        check_data(val, inner, lineno)
        return [f'X"0" & TYPE_3 & LD & {source} & {REGS[dst]}', data_word(val, fmt)]

    if mnem in ("WR", "WRI"):
        if len(ops) == 2 and ops[0].upper() == ".ACC":   # forma 'WR .ACC, dir'
            ops = ops[1:]
        nops(1)
        inner, _ = strip_brackets(ops[0])
        val, fmt = resolve_value(inner, consts, lineno)
        check_data(val, inner, lineno)
        dst = "DST_MEM" if mnem == "WR" else "DST_INDXD_MEM"
        return [f'X"0" & TYPE_3 & WR & SRC_ACC & {dst}', data_word(val, fmt)]

    raise AsmError(f"línea {lineno}: instrucción desconocida '{mnem}'")


def assemble(text):
    consts, labels, instrs, size = parse_source(text)
    if size > MAX_WORDS:
        raise AsmError(f"el programa ocupa {size} palabras y solo caben {MAX_WORDS} "
                       f"(PC de 9 bits)")
    if "VECTOR" in labels and labels["VECTOR"][0] != VECTOR_ADDR:
        addr, lineno = labels["VECTOR"]
        raise AsmError(f"línea {lineno}: #VECTOR cae en 0x{addr:03X}, pero la CPU salta "
                       f"a 0x{VECTOR_ADDR:03X} al aceptar INT")
    words = []    # (expresión, línea, texto o None si es 2ª palabra)
    for addr, mnem, ops, lineno, src in instrs:
        assert addr == len(words)
        for i, w in enumerate(encode(mnem, ops, consts, labels, lineno)):
            words.append((w, lineno, src if i == 0 else None))
    return words, labels


# ---------------------------------------------------------------------------
# Comprobación contra PIC_pkg (cada palabra debe medir 12 bits)
# ---------------------------------------------------------------------------

def load_pkg(path):
    consts = {}
    text = Path(path).read_text(encoding="latin-1")
    for m in re.finditer(r"constant\s+(\w+)\s*:\s*std_logic(?:_vector\s*\([^)]*\))?"
                         r"\s*:=\s*([^;]+);", text, re.IGNORECASE):
        try:
            consts[m.group(1)] = eval_expr(m.group(2), consts)
        except AsmError:
            pass   # constantes que no son de bits (direcciones, etc. sí lo son; resto se ignora)
    return consts


def eval_expr(expr, pkg):
    bits = ""
    for part in expr.split("&"):
        part = part.strip()
        if m := re.fullmatch(r'[xX]"([0-9A-Fa-f]+)"', part):
            bits += "".join(f"{int(c, 16):04b}" for c in m.group(1))
        elif m := re.fullmatch(r'"([01]+)"', part):
            bits += m.group(1)
        elif m := re.fullmatch(r"'([01])'", part):
            bits += m.group(1)
        elif part in pkg:
            bits += pkg[part]
        else:
            raise AsmError(f"'{part}' no es una constante de PIC_pkg")
    return bits


def check_words(words, pkg):
    values = []
    for addr, (w, lineno, _) in enumerate(words):
        try:
            bits = eval_expr(w, pkg)
        except AsmError as e:
            raise AsmError(f"línea {lineno} (palabra {addr:03X}): {e}")
        if len(bits) != 12:
            raise AsmError(f"línea {lineno} (palabra {addr:03X}): '{w.strip()}' mide "
                           f"{len(bits)} bits, no 12")
        values.append(int(bits, 2))
    return values


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------

HEADER = [
    "----------------------------------------------------------------",
    "--   Nombre      :  ROM.vhd",
    "--   Descripcion :  Memoria de programa del PIC",
    "----------------------------------------------------------------",
    "--   Version   :  1.0",
    "----------------------------------------------------------------",
    " ",
    "LIBRARY IEEE;",
    "USE IEEE.std_logic_1164.all;",
    "USE IEEE.numeric_std.all;",
    "",
    "USE work.PIC_pkg.all;",
    " ",
    " ",
    "entity ROM is",
    "  port (",
    "    Instruction     : out std_logic_vector(11 downto 0);  -- Instruction bus",
    "    Program_counter : in  std_logic_vector(11 downto 0));",
    "end ROM;",
    " ",
    "architecture AUTOMATIC of ROM is",
    "",
]


def render_rom(words):
    out = list(HEADER)
    for i, (w, _, _) in enumerate(words):
        out.append(f"constant W{i}  : std_logic_vector(11 downto 0) :={w};")
    out += [" ", " ", "begin  -- AUTOMATIC", " ",
            "with Program_counter select", "    Instruction <="]
    for i in range(len(words)):
        out.append(f" W{i} when X\"{i:03X}\",")
    out += ['    X"0" & TYPE_1 & ALU_ADD when others;', " ", "end AUTOMATIC;", "", ""]
    return EOL.join(out)


def render_listing(words, values, labels):
    by_addr = {}
    for name, (addr, _) in labels.items():
        by_addr.setdefault(addr, []).append("#" + name)
    lines = []
    for addr, ((_, lineno, src), val) in enumerate(zip(words, values)):
        for lab in by_addr.get(addr, []):
            lines.append(f"{'':16}{lab}")
        txt = f"{src}" if src is not None else ""
        lines.append(f"{addr:03X}  {val:03X}  l.{lineno:<4} {txt}")
    return "\n".join(lines)


def main():
    for stream in (sys.stdout, sys.stderr):   # tildes legibles en la consola de Windows
        stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Ensamblador del PIC: PROGRAM -> ROM.vhd")
    ap.add_argument("source", help="programa en ensamblador (p. ej. PIC/PROGRAM)")
    ap.add_argument("-o", "--output", help="ROM.vhd de salida (por defecto, junto al fuente)")
    ap.add_argument("--pkg", help="PIC_pkg.vhd para validar (por defecto, junto al fuente)")
    ap.add_argument("--check", metavar="ROM", help="compara con este ROM.vhd y no escribe nada")
    ap.add_argument("--list", action="store_true", help="imprime el listado dirección/palabra")
    args = ap.parse_args()

    src = Path(args.source)
    pkg_path = Path(args.pkg) if args.pkg else src.with_name("PIC_pkg.vhd")
    try:
        words, labels = assemble(src.read_text(encoding="latin-1"))
        values = check_words(words, load_pkg(pkg_path))
    except AsmError as e:
        sys.exit(f"error: {e}")
    except FileNotFoundError as e:
        sys.exit(f"error: no existe {e.filename}")

    rom = render_rom(words)
    if args.list:
        print(render_listing(words, values, labels))

    if args.check:
        ref = Path(args.check).read_bytes().decode("latin-1")
        if ref == rom:
            print(f"OK: idéntico a {args.check} ({len(words)} palabras)")
            return
        a, b = ref.split("\r\n"), rom.split("\r\n")
        for i, (x, y) in enumerate(zip(a, b), start=1):
            if x != y:
                sys.exit(f"DIFIERE en la línea {i}:\n  {args.check}: {x!r}\n  generado: {y!r}")
        sys.exit(f"DIFIERE: longitudes distintas ({len(a)} y {len(b)} líneas)")

    out = Path(args.output) if args.output else src.with_name("ROM.vhd")
    out.write_bytes(rom.encode("ascii"))
    print(f"{out}: {len(words)} palabras de {MAX_WORDS} "
          f"({MAX_WORDS - len(words)} libres)")


if __name__ == "__main__":
    main()
