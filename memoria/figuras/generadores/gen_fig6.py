"""Figura 6: RAM, decodificación de bancos, ep_ram y gp_ram (RAM.vhd, EP_RAM.vhd, GP_RAM.vhd)."""
import sys
from drawio_lib import Diagram, RED, red

OUT = "fig6_ram"
d = Diagram("Fig6-RAM")

# ---------------------------------------------------------------- decodificación
d.box(80, 20, 240, 130,
      "<b>Decodificación</b><br>sel_ded = (Address(7..6) = \"00\")<br>"
      "Write_en y OE solo llegan al banco<br>elegido (el otro: we = 0, oe = 1)",
      size=14, extra="verticalAlign=middle;")
d.wire([(0, 70), (80, 70)])
d.text(0, 48, 78, 20, "Write_en", 15, align="left")
d.wire([(0, 110), (80, 110)])
d.text(0, 88, 78, 20, "OE", 15, align="left")

# ---------------------------------------------------------------- gp_ram
d.box(80, 300, 240, 120,
      "<b>gp_ram</b> (0x40–0xFF)<br>array 0..255, <b>sin reset</b><br>→ RAM distribuida (LUTRAM)<br>"
      "<i>el índice nunca sale de rango</i>", size=14, extra="verticalAlign=middle;")

# ---------------------------------------------------------------- Address
d.wire([(0, 200), (380, 200), (380, 100), (425, 100)], bus=True)
d.text(0, 178, 110, 20, "Address /8", 15, align="left")
d.wire([(120, 200), (120, 150)], bus=True)
d.dot(120, 200)
d.text(126, 160, 90, 20, "(7..6)", 13, align="left")
d.wire([(200, 200), (200, 300)], bus=True)
d.dot(200, 200)
d.text(330, 112, 46, 20, "(5..0)", 13, align="right")
# habilitaciones hacia cada banco
d.wire([(320, 60), (410, 60)])
d.text(322, 18, 86, 40, "we_ded,<br>oe_ded", 14)
d.wire([(280, 150), (280, 300)], jump=True)
d.text(286, 240, 90, 40, "we_gp,<br>oe_gp", 14, align="left")

# ---------------------------------------------------------------- ep_ram
EX, EY, EW, EH = 410, 20, 390, 400
d.box(EX, EY, EW, EH, "", size=14)
d.text(EX + 10, EY + 4, EW - 20, 40,
       "<b>ep_ram</b> (0x00–0x3F): 64 registros con reset asíncrono", 14)
cells = [  # (alto, texto, rojo)
    (28, "0x00–0x02 RCBUF", False), (28, "0x04–0x05 TXBUF", False),
    (40, "0x10–0x17 SWITCH", False), (28, "0x20–0x29 LEVER", False),
    (30, "0x31 T_STAT ← 0x24", False), (30, "0x32 T_FAH ← 0x75", True),
    (28, "…", False)]
y = 80
pos = {}
for h, t, r in cells:
    d.box(425, y, 140, h, t, size=13, sw=1.5, color=RED if r else "#000000",
          extra=f"verticalAlign=middle;fontColor={RED if r else '#000000'};")
    pos[t[:4]] = (y, h)
    y += h
d.text(425, y + 2, 140, 20, "<i>Reset: valores iniciales</i>", 12)

# switches: bit 0 de 0x10..0x17
ys, hs = pos["0x10"]
d.wire([(565, ys + hs // 2), (910, ys + hs // 2)], bus=True)
d.text(780, ys + hs // 2 - 21, 113, 20, "Switches /8", 15, align="right")
d.text(575, ys + hs // 2 + 2, 200, 20, "<i>bit 0 de cada registro</i>", 13, align="left")

# T_STAT -> Temp_stat (LED tricolor)
yt, ht = pos["0x31"]
d.wire([(565, yt + 6), (910, yt + 6)], bus=True, color=RED)
d.text(760, yt - 15, 133, 20, "Temp_stat /8", 15, align="right", color=RED)

# multiplexor °C / °F y decodificadores BCD -> 7 segmentos
yf, hf = pos["0x32"]
MX, MY = 610, yt + 6
d.mux(MX, MY, 40, 60, size=10, horizontal=True, color=RED)
d.wire([(565, yt + 20), (MX, yt + 20)], bus=True)
d.wire([(565, yf + 15), (MX, yf + 15)], bus=True, color=RED)
d.text(MX + 3, yt + 11, 14, 18, "0", 13)
d.text(MX + 3, yf + 6, 14, 18, "1", 13, color=RED)
d.wire([(MX + 20, 470), (MX + 20, MY + 55)], color=RED)
d.text(MX + 25, 448, 150, 20, "Disp_F (SW13)", 15, align="left", color=RED)
BY = MY + 70
d.box(680, BY, 100, 60, "BCD → 7 seg<br>(×2)", size=14, extra="verticalAlign=middle;")
d.wire([(MX + 40, MY + 30), (665, MY + 30), (665, BY + 30), (680, BY + 30)], bus=True)
d.wire([(780, BY + 12), (910, BY + 12)], bus=True)
d.text(785, BY - 9, 108, 20, "Temp_H /7", 15, align="right")
d.wire([(780, BY + 48), (910, BY + 48)], bus=True)
d.text(785, BY + 51, 108, 20, "Temp_L /7", 15, align="right")

# ---------------------------------------------------------------- Databus
d.wire([(0, 470), (500, 470), (500, 420)], end="none", bus=True)
d.wire([(200, 470), (200, 420)], end="none", bus=True)
d.dot(200, 470)
d.text(0, 448, 150, 20, "Databus /8", 15, align="left")
d.text(215, 472, 280, 20, "<i>cada banco conduce solo con su oe = '0'</i>", 13, align="left")

# ---------------------------------------------------------------- leyenda
d.wire([(0, 520), (40, 520)], end="none", color=RED, sw=3)
d.text(48, 510, 500, 20, "mejora (registro 0x32 en °F, selección C/F y salida para el LED tricolor)",
       15, align="left", color=RED)

d.save(sys.argv[1])
print("ok", sys.argv[1])
