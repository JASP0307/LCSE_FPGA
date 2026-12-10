"""Figura 1: diagrama de bloques del sistema completo (PICtop.vhd)."""
import sys
from drawio_lib import Diagram, RED, red

OUT = "fig1_sistema"
out = sys.argv[1]
d = Diagram("Fig1-PICtop")
B = 430          # borde inferior de DMA y CPU
D = 40           # desplazamiento de la mitad inferior respecto al primer borrador

# ---------------------------------------------------------------- bloques
# RS232top
d.box(100, 150, 100, 280, "<b>RS232top</b><br><font style='font-size:15px'>(P1, " + red("8E1") + ")</font>",
      extra="verticalAlign=bottom;spacingBottom=60;")
d.text(104, 190, 40, 20, "RD", 15, align="left")
d.text(104, 240, 40, 20, "TD", 15, align="left")
# DMA
d.box(340, 150, 150, 280, "<b>DMA</b>", extra="spacingTop=40;")
d.text(345, B - 28, 70, 20, "Databus", 15, align="left")
d.text(405, B - 64, 80, 60, "Address<br>Write_en<br>OE", 15, align="right", valign="bottom")
# CPU
d.box(630, 150, 150, 280, "<b>CPU</b>", extra="spacingTop=20;")
d.text(690, 230, 86, 20, "Alu_op", 15, align="right")
d.text(690, 260, 86, 20, "Index_Reg", 15, align="right")
d.text(690, 290, 86, 20, "Flags", 15, align="right")
d.text(635, B - 64, 90, 60, "RAM_Addr<br>RAM_Write<br>RAM_OE", 15, align="left", valign="bottom")
d.text(712, B - 28, 64, 20, "Databus", 15, align="right")
# ROM
d.box(630, 20, 150, 70, "<b>ROM</b><br><font style='font-size:15px'>" + red("512") + " × 12 bits</font>",
      extra="verticalAlign=middle;")
# ALU: puertos a la derecha, título a la izquierda
A0 = 620 + D
d.box(630, A0, 150, 160, "<b>ALU</b>",
      extra="verticalAlign=middle;align=left;spacingLeft=14;")
d.text(712, A0 + 5, 64, 20, "Databus", 15, align="right")
d.text(700, A0 + 50, 76, 20, "Flags", 15, align="right")
d.text(690, A0 + 80, 86, 20, "Index_Reg", 15, align="right")
d.text(690, A0 + 110, 86, 20, "Alu_op", 15, align="right")
# RAM con sus dos bancos
R0 = 620 + D
d.box(330, R0, 270, 160, "<b>RAM</b>", extra="spacingTop=4;")
d.text(338, R0 + 4, 70, 20, "Databus", 15, align="left")
d.text(470, R0 + 4, 125, 60, "Address<br>Write_en<br>OE", 15, align="right", valign="top")
d.box(342, R0 + 70, 120, 78, "<b>ep_ram</b><br>0x00–0x3F<br>con reset",
      extra="fontSize=15;strokeWidth=1;verticalAlign=middle;")
d.box(470, R0 + 70, 118, 78, "<b>gp_ram</b><br>0x40–0xFF<br>sin reset",
      extra="fontSize=15;strokeWidth=1;verticalAlign=middle;")

# ---------------------------------------------------------------- pines exteriores
d.wire([(0, 200), (100, 200)])
d.text(14, 178, 85, 20, "RS232_RX", 16, align="left")
d.wire([(100, 250), (0, 250)])
d.text(14, 228, 85, 20, "RS232_TX", 16, align="left")

# ---------------------------------------------------------------- RS232top <-> DMA
g1 = [(175, "RCVD_Data /8", "r", True), (205, "Empty", "r", False),
      (235, "Data_Read", "l", False), (275, "TX_Data /8", "l", True),
      (305, "Valid_D", "l", False), (335, "Ack_out", "r", False),
      (365, "TX_RDY", "r", False)]
for y, lab, dr, bus in g1:
    pts = [(200, y), (340, y)] if dr == "r" else [(340, y), (200, y)]
    d.wire(pts, bus=bus)
    d.text(198, y - 21, 136, 20, lab, 16)

# ---------------------------------------------------------------- DMA <-> CPU
g2 = [(180, "DMA_RQ", "r", False), (210, "DMA_ACK", "l", False),
      (255, "Send_comm", "l", False), (285, "READY", "r", False),
      (330, "INT", "r", True), (360, "INT_ACK", "l", True)]
for y, lab, dr, dashed in g2:
    pts = [(490, y), (630, y)] if dr == "r" else [(630, y), (490, y)]
    d.wire(pts, dashed=dashed)
    d.text(492, y - 21, 136, 20, lab, 16)

# ---------------------------------------------------------------- CPU <-> ROM
d.wire([(665, 150), (665, 90)], bus=True)
d.text(545, 108, 115, 20, "ROM_Addr /12", 16, align="right")
d.wire([(745, 90), (745, 150)], bus=True)
d.text(752, 108, 115, 20, "ROM_Data /12", 16, align="left")

# ---------------------------------------------------------------- CPU <-> ALU (por la derecha)
d.wire([(780, 240), (855, 240), (855, A0 + 120), (780, A0 + 120)])           # Alu_op
d.wire([(780, A0 + 90), (830, A0 + 90), (830, 270), (780, 270)], bus=True)  # Index_Reg /8
d.wire([(780, A0 + 60), (805, A0 + 60), (805, 300), (780, 300)], bus=True)  # Flags /4
d.text(833, 480, 20, 20, "8", 15, align="left")
d.text(808, 480, 20, 20, "4", 15, align="left")

# ---------------------------------------------------------------- arbitraje del bus de la RAM
M = 460 + D      # borde superior del multiplexor
d.vertex(500, M, 80, 36, "",
         "shape=trapezoid;perimeter=trapezoidPerimeter;whiteSpace=wrap;html=1;fixedSize=1;"
         "size=18;flipV=1;strokeWidth=2;fillColor=#FFFFFF;")
d.text(512, M + 2, 16, 18, "1", 15)
d.text(552, M + 2, 16, 18, "0", 15)
d.wire([(460, B), (460, M - 20), (520, M - 20), (520, M)], bus=True)
d.wire([(660, B), (660, M - 20), (560, M - 20), (560, M)], bus=True)
# puerta OR que genera la selección
d.vertex(600, M - 2, 44, 40, "",
         "shape=or;whiteSpace=wrap;html=1;flipH=1;strokeWidth=2;fillColor=#FFFFFF;")
d.wire([(600, M + 18), (571, M + 18)])
d.wire([(650, M + 8), (642, M + 8)], end="none")
d.wire([(650, M + 30), (642, M + 30)], end="none")
d.text(652, M - 2, 95, 20, "DMA_ACK", 15, align="left")
d.text(652, M + 21, 95, 20, "Send_comm", 15, align="left")
d.text(585, M + 45, 120, 20, "dma_owns_bus", 15, italic=True)

# ---------------------------------------------------------------- Databus triestado
Y = 560 + D
d.wire([(370, B), (370, Y), (750, Y)], end="none", start="none", bus=True)
d.wire([(750, B), (750, A0)], end="none", bus=True)
d.wire([(420, Y), (420, R0)], end="none", bus=True)
d.dot(750, Y)
d.dot(420, Y)
d.text(560, Y + 5, 185, 40, "<b>Databus /8</b><br>(triestado compartido)", 15)
# salida del multiplexor hacia la RAM (salta sobre el Databus)
d.wire([(540, M + 36), (540, R0)], bus=True, jump=True)

# ---------------------------------------------------------------- E/S de la RAM
outs = [(25, "switches /8", "#000000"), (55, "Temp_H /7", "#000000"),
        (85, "Temp_L /7", "#000000"), (115, "Temp_stat /8", RED)]
for dy, lab, col in outs:
    d.wire([(330, R0 + dy), (195, R0 + dy)], bus=True, color=col)
    d.text(212, R0 + dy - 21, 118, 20, lab, 16, align="left", color=col)
d.wire([(195, R0 + 145), (330, R0 + 145)], color=RED)
d.text(212, R0 + 124, 118, 20, "Disp_F", 16, align="left", color=RED)

# ---------------------------------------------------------------- notas y leyenda
d.text(0, 450, 320, 135,
       "<b>Databus</b>: un solo bus triestado. Lo conducen la DMA "
       "(RxWrite), la CPU (LD de una constante), la ALU (op_oeacc) y "
       "la RAM (OE = '0'); los demás lo dejan en 'Z'.<br>"
       "Clk (20 MHz) y Reset (activo a nivel bajo, asíncrono) llegan a "
       "todos los bloques.", 15, align="left", valign="top")
d.wire([(0, 605), (40, 605)], end="none", bus=True)
d.text(48, 595, 270, 20, "bus (nº de bits)", 15, align="left")
d.wire([(0, 630), (40, 630)], end="none", dashed=True)
d.text(48, 620, 270, 20, "añadido para la interrupción", 15, align="left")
d.wire([(0, 655), (40, 655)], end="none", color=RED, sw=3)
d.text(48, 645, 270, 20, "mejora", 15, align="left", color=RED)

d.save(out)
print("ok", out)
