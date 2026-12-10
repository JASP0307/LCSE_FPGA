"""Figura 5: ALU, registros separados del núcleo combinacional y sombras (ALU.vhd)."""
import sys
from drawio_lib import Diagram

OUT = "fig5_alu"
d = Diagram("Fig5-ALU")

# ---------------------------------------------------------------- núcleo combinacional
CX, CY, CW, CH = 150, 60, 320, 350
d.box(CX, CY, CW, CH, "<b>Núcleo combinacional</b><br>"
      "<font style='font-size:14px'><i>(proceso Operaciones: case Alu_op)</i></font>",
      size=16, extra="spacingTop=4;")
d.text(CX + 10, CY + 50, CW - 20, 230,
       "<b>Por defecto: res_X ← X</b> (sin latches)<br>"
       "LD: res_A / B / ACC / IDX ← Databus<br>"
       "mov: res_A / B / IDX ← ACC<br>"
       "ADD: A + B en 9 bits → C = bit 8,<br>"
       "&nbsp;&nbsp;&nbsp;N = acarreo del nibble bajo, Z<br>"
       "SUB: C = préstamo, N = A(3..0) &lt; B(3..0), Z<br>"
       "SHIFTL / SHIFTR: solo ACC<br>"
       "AND / OR / XOR: ACC y Z<br>"
       "CMPE / CMPL / CMPG: solo Z<br>"
       "ASCII2BIN / BIN2ASCII: ACC y E",
       14, align="left", valign="top")
d.box(CX + 10, CY + 285, CW - 20, 55,
      "op_alubackup: res_X_backup ← X<br>op_alurestore: res_X ← X_backup",
      size=14, sw=1.5, dashed=True, extra="verticalAlign=middle;align=left;spacingLeft=8;")

# entradas
d.wire([(0, 110), (CX, 110)])
d.text(0, 88, 145, 20, "Alu_op (CPU)", 15, align="left")
d.wire([(0, 330), (CX, 330)], bus=True)
d.text(0, 308, 145, 20, "Databus /8", 15, align="left")

# ---------------------------------------------------------------- registros (proceso con reloj)
RX, RY, RW = 580, 80, 130
d.box(RX, RY, RW, 200, "<b>Registros</b>", size=15, extra="spacingTop=2;")
cells = ["A", "B", "ACC", "IDX", "Z C N E"]
for i, c in enumerate(cells):
    d.box(RX + 15, RY + 28 + 32 * i, RW - 30, 30, c, size=15, sw=1.5,
          extra="verticalAlign=middle;")
d.text(RX - 40, RY + 204, RW + 80, 20, "<i>Clk ↑; Reset asíncrono → 0</i>", 13)
# núcleo -> registros
d.wire([(CX + CW, 190), (RX, 190)], bus=True)
d.text(CX + CW + 2, 152, 106, 36, "res_A …<br>res_E", 14)
# registros -> núcleo (valor actual), por arriba
d.wire([(RX + 65, RY), (RX + 65, 30), (310, 30), (310, CY)], bus=True)
d.text(330, 6, 300, 20, "A, B, ACC, IDX, Z, C, N, E (valor actual)", 14)

# ---------------------------------------------------------------- sombras
SY = 330
d.box(RX, SY, RW, 80, "<b>Sombras</b><br>A, B, ACC, IDX,<br>Z, C, N, E", size=14,
      dashed=True, extra="verticalAlign=middle;")
d.wire([(CX + CW, 370), (RX, 370)], bus=True, dashed=True)
d.text(CX + CW + 2, 345, 106, 20, "res_X_backup", 13, extra="whiteSpace=nowrap;")
d.wire([(RX + 65, SY + 80), (RX + 65, 450), (310, 450), (310, CY + CH)], bus=True,
       dashed=True)
d.text(330, 452, 250, 20, "X_backup", 14)

# ---------------------------------------------------------------- salidas
ACC_Y = RY + 28 + 32 * 2 + 15
IDX_Y = RY + 28 + 32 * 3 + 15
FLG_Y = RY + 28 + 32 * 4 + 15
d.wire([(RX + RW - 15, ACC_Y), (760, ACC_Y)], bus=True)
d.vertex(760, ACC_Y - 15, 30, 30, "",
         "triangle;whiteSpace=wrap;html=1;strokeWidth=2;fillColor=#FFFFFF;direction=east;")
d.wire([(775, ACC_Y - 45), (775, ACC_Y - 8)])
d.text(735, ACC_Y - 68, 90, 20, "op_oeacc", 14, italic=True)
d.wire([(790, ACC_Y), (900, ACC_Y)], bus=True, end="none")
d.text(790, ACC_Y - 22, 90, 20, "Databus /8", 15, align="right")
d.wire([(RX + RW - 15, IDX_Y), (900, IDX_Y)], bus=True)
d.text(760, IDX_Y - 22, 120, 20, "Index_Reg /8", 15, align="right")
d.wire([(RX + RW - 15, FLG_Y), (900, FLG_Y)], bus=True)
d.text(740, FLG_Y - 22, 140, 20, "FlagZ, C, N, E", 15, align="right")
d.text(735, FLG_Y + 10, 170, 40, "<i>(a la CPU)</i>", 13)

# ---------------------------------------------------------------- leyenda
d.wire([(0, 495), (40, 495)], end="none", dashed=True)
d.text(48, 485, 300, 20, "añadido para la interrupción", 15, align="left")

d.save(sys.argv[1])
print("ok", sys.argv[1])
