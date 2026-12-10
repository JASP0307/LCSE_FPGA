"""Figura 3: siguiente valor del PC (CPU.vhd) y mapa de la ROM (pic_asm.py --list)."""
import sys
from drawio_lib import Diagram, RED, red

OUT = "fig3_cpu_pc_rom"
d = Diagram("Fig3-PC-ROM")

# ---------------------------------------------------------------- multiplexor del PC
MX, MY, MW, MH = 300, 30, 130, 360
d.mux(MX, MY, MW, MH, size=60, horizontal=True)
rows = [70, 140, 210, 280, 350]         # y de cada entrada
conds = ["Fetch,<br>Op_Fetch", "JMP, JMPT<br>con Z = 1", "RETI", "ISR_CALL", "resto"]
for y, c in zip(rows, conds):
    dash = c in ("RETI", "ISR_CALL")
    d.text(MX + 8, y - 20, 90, 40, f"<i>{c}</i>", 14, align="left")
d.text(MX + 30, MY + MH - 2, 120, 20, "estado de la FSM", 13, italic=True)

# entrada 1: PC_reg + 1
d.text(150, 60, 130, 20, "PC_reg + 1", 16, align="right")
d.wire([(285, 70), (MX, 70)], bus=True)
# entrada 2: TMP_reg (9 bits)
d.box(160, 120, 120, 40, f"<b>TMP_reg</b> /{red('9')}", size=15, extra="verticalAlign=middle;")
d.wire([(280, 140), (MX, 140)], bus=True)
d.wire([(20, 140), (160, 140)], bus=True)
d.text(0, 117, 158, 20, f"ROM_Data({red('8')}..0)", 15, align="left")
d.text(0, 143, 158, 20, "<i>carga en Op_Fetch</i>", 14, align="left")
# entrada 3: PC_reg_backup (sombra del PC)
d.box(160, 185, 120, 50, f"<b>PC_reg_backup</b><br>/{red('9')}", size=15, dashed=True,
      extra="verticalAlign=middle;")
d.wire([(280, 210), (MX, 210)], bus=True, dashed=True)
d.wire([(20, 210), (160, 210)], bus=True, dashed=True)
d.text(0, 187, 158, 20, "PC_reg", 15, align="left")
d.text(0, 213, 158, 20, "<i>carga en ISR_CALL</i>", 14, align="left")
# entrada 4: vector
d.text(150, 260, 130, 40, "0x002<br><i>(vector)</i>", 16, align="right")
d.wire([(285, 280), (MX, 280)], bus=True, dashed=True)
# entrada 5: mantiene
d.text(150, 340, 130, 20, "PC_reg", 16, align="right")
d.wire([(285, 350), (MX, 350)], bus=True)

# ---------------------------------------------------------------- registro PC y salida a la ROM
d.wire([(MX + MW, 210), (470, 210)], bus=True)
d.box(470, 185, 95, 50, f"<b>PC_reg</b><br>/{red('9')}", size=15, extra="verticalAlign=middle;")
d.wire([(565, 210), (670, 210)], bus=True)
d.text(565, 160, 110, 48, f"ROM_Addr /12<br>= \"{red('000')}\" &amp; PC", 14)

# ---------------------------------------------------------------- flag on_ISR
d.box(470, 300, 95, 40, "<b>on_ISR</b>", size=15, dashed=True, extra="verticalAlign=middle;")
d.text(450, 345, 210, 70,
       "<i>← 1 en ISR_CALL, ← 0 en RETI.<br>Idle solo atiende INT<br>si on_ISR = 0.</i>",
       14, align="left", valign="top")

# ---------------------------------------------------------------- mapa de la ROM (no a escala)
RX, RW = 670, 250
blocks = [  # (alto, dirección, contenido, estilo)
    (34, "0x000", "JMP #MAIN (arranque)", "int"),
    (34, "0x002", "JMP #RUTINA (vector)", "int"),
    (70, "0x004–0x070", f"<b>#MAIN</b>: T_STAT °C → °F<br>en 0x32 (109 palabras)", "red"),
    (150, "0x071–0x141", "<b>#RUTINA</b>: decodifica el<br>comando, responde con<br>SEND y acaba en RETI<br>(5 salidas, 209 palabras)", "int2"),
    (62, "0x142–0x1FF", "libre (190 palabras)", "red"),
]
y = 30
d.text(RX, 2, RW, 24, "<b>ROM</b> (no a escala)", 15)
for h, addr, txt, kind in blocks:
    col = RED if kind == "red" else "#000000"
    va = "top;spacingTop=8" if kind == "int2" else "middle"
    d.box(RX, y, RW, h, f"<b>{addr}</b>  {txt}" if h < 40 else f"<b>{addr}</b><br>{txt}",
          size=14, sw=1.5, color=col if kind == "red" else "#000000",
          dashed=(kind == "int"), extra=f"verticalAlign={va};fontColor={col};")
    if kind == "int2":
        # 0x100: límite del PC de 8 bits original, dentro de la rutina
        yl = y + int(h * (0x100 - 0x071) / (0x142 - 0x071))
        d.wire([(RX - 10, yl), (RX + RW + 10, yl)], end="none", color=RED, sw=2,
               dashed=True)
        d.text(RX - 125, yl - 20, 115, 40, "0x100: límite<br>del PC de 8 bits", 13,
               align="right", color=RED)
    y += h

# ---------------------------------------------------------------- leyenda
d.wire([(0, 420), (40, 420)], end="none", dashed=True)
d.text(48, 410, 300, 20, "añadido para la interrupción", 15, align="left")
d.wire([(0, 445), (40, 445)], end="none", color=RED, sw=3)
d.text(48, 435, 400, 20, "mejora (PC de 9 bits, ROM de 512 palabras)", 15, align="left",
       color=RED)

d.save(sys.argv[1])
print("ok", sys.argv[1])
