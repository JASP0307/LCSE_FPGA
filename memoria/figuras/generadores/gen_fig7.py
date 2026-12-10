"""Figura 7: cronograma (no a escala) de un comando completo, 'I41' -> 'OK'."""
import sys
from drawio_lib import Diagram, RED, red

OUT = "fig7_cronograma"
d = Diagram("Fig7-Cronograma")
X0, X1 = 150, 890
A = 11   # semiamplitud de una señal digital


def name(yc, txt, dashed=False):
    d.text(0, yc - 10, 140, 20, f"<i>{txt}</i>" if dashed else txt, 15, align="left")


def wave(yc, init, changes, dashed=False):
    """Señal digital: nivel inicial y lista de x donde conmuta."""
    lvl = init
    pts = [(X0, yc - A if lvl else yc + A)]
    for x in changes:
        y = yc - A if lvl else yc + A
        pts.append((x, y))
        lvl = 1 - lvl
        pts.append((x, yc - A if lvl else yc + A))
    pts.append((X1, yc - A if lvl else yc + A))
    d.wire(pts, end="none", dashed=dashed, sw=2)


def busrow(yc, segs, idle_line=True):
    """Fila de bus: segmentos (xa, xb, texto, color, discontinuo)."""
    last = X0
    for xa, xb, txt, col, dsh in segs:
        if idle_line and xa > last:
            d.wire([(last, yc), (xa, yc)], end="none", sw=2)
        st = (f"shape=hexagon;perimeter=hexagonPerimeter2;fixedSize=1;size=5;html=1;"
              f"whiteSpace=wrap;fontFamily=Arial;fontSize=13;strokeWidth=2;"
              f"fillColor=#FFFFFF;strokeColor=#000000;fontColor={col};spacing=0;")
        if dsh:
            st += "dashed=1;dashPattern=4 2;"
        d.vertex(xa, yc - A, xb - xa, 2 * A, txt, st)
        last = xb
    if idle_line and last < X1:
        d.wire([(last, yc), (X1, yc)], end="none", sw=2)


rows = {"rx": 50, "empty": 95, "rq": 140, "ack": 185, "int": 230, "intack": 275,
        "cpu": 325, "send": 375, "ready": 420, "tx": 465}

# ---------------------------------------------------------------- RS232_RX y FIFO
name(rows["rx"], "RS232_RX")
busrow(rows["rx"], [(150, 210, "'I'", "#000000", False), (260, 320, "'4'", "#000000", False),
                    (370, 430, "'1'", "#000000", False)])
name(rows["empty"], "RX_Empty")
wave(rows["empty"], 1, [215, 238, 325, 348, 435, 480])

# ---------------------------------------------------------------- DMA <-> CPU (bus)
name(rows["rq"], "DMA_RQ")
wave(rows["rq"], 0, [220, 238, 330, 348, 440, 480])
name(rows["ack"], "DMA_ACK")
wave(rows["ack"], 0, [226, 246, 336, 356, 450, 500])

# ---------------------------------------------------------------- interrupción
name(rows["int"], "INT", dashed=True)
wave(rows["int"], 0, [480, 595], dashed=True)
name(rows["intack"], "INT_ACK", dashed=True)
wave(rows["intack"], 0, [560, 595], dashed=True)

# ---------------------------------------------------------------- CPU
name(rows["cpu"], "CPU")
busrow(rows["cpu"], [
    (150, 226, "#MAIN (°F)", RED, False), (226, 246, "R", "#000000", False),
    (246, 336, "#MAIN (°F)", RED, False), (336, 356, "R", "#000000", False),
    (356, 450, "#MAIN (°F)", RED, False), (450, 500, "R", "#000000", False),
    (500, 560, "fin instr.", "#000000", False), (560, 595, "ISR", "#000000", True),
    (595, 640, "JMP", "#000000", True), (640, 720, "#RUTINA", "#000000", False),
    (720, 800, "Transmit", "#000000", False), (800, 845, "RETI", "#000000", True),
    (845, 890, "#MAIN", RED, False)], idle_line=False)

# ---------------------------------------------------------------- transmisión
name(rows["send"], "Send_comm")
wave(rows["send"], 0, [720, 805])
name(rows["ready"], "READY")
wave(rows["ready"], 1, [720, 800])
name(rows["tx"], "RS232_TX")
busrow(rows["tx"], [(725, 800, "'O'", "#000000", False), (805, 880, "'K'", "#000000", False)])

# ---------------------------------------------------------------- cotas y notas
# un byte en la línea
d.wire([(150, 22), (210, 22)], end="block", start="block", sw=1)
d.text(150, 0, 260, 20, "≈ 95,5 µs por byte (8E1 a 115 200 bps)", 13, align="left")
# guías verticales en los instantes clave
for x in (480, 560, 720, 800):
    d.wire([(x, 30), (x, 485)], end="none", sw=1,
           extra="strokeColor=#888888;dashed=1;dashPattern=2 3;")
# latencia de la interrupción
d.wire([(480, 505), (640, 505)], end="block", start="block", sw=1)
d.text(430, 510, 260, 20, "≈ 12 ciclos (0,6 µs) hasta la rutina", 13)
# espera en Transmit
d.wire([(720, 545), (800, 545)], end="block", start="block", sw=1)
d.text(650, 550, 240, 40, "la CPU espera en Transmit<br>a que salga 'O' (TX_RDY)", 13)
# notas de los tres primeros bytes
d.text(150, 515, 300, 40,
       "R = Receive: la CPU cede la RAM a la DMA<br>durante la escritura de cada byte", 13,
       align="left", valign="top")

# ---------------------------------------------------------------- leyenda
d.wire([(0, 610), (40, 610)], end="none", dashed=True)
d.text(48, 600, 280, 20, "añadido para la interrupción", 15, align="left")
d.wire([(330, 610), (370, 610)], end="none", color=RED, sw=3)
d.text(378, 600, 340, 20, "mejora (programa de fondo °C → °F)", 15, align="left", color=RED)
d.text(0, 630, 890, 20, "<i>Cronograma cualitativo, no a escala: los handshakes duran "
       "ciclos de 50 ns y cada byte serie unos 95 µs.</i>", 13, align="left")

d.save(sys.argv[1])
print("ok", sys.argv[1])
