"""Figura 4: DMA, FSM y ruta de datos (DMA.vhd)."""
import sys
from drawio_lib import Diagram, RED

OUT = "fig4_dma"
d = Diagram("Fig4-DMA")
I, Ie = "<i>", "</i>"

# ================================================================ FSM
d.state(50, 195, 150, 70, f"<b>Idle</b><br>{I}READY = 1 si<br>Send_comm = 0{Ie}", size=14)
d.state(260, 50, 150, 70, f"<b>RxBusReq</b><br>{I}DMA_RQ = 1{Ie}")
d.state(500, 25, 230, 120,
        f"<b>RxWrite</b><br>{I}DMA_RQ = 1<br>Data_Read = 1 y Write_en = 1<br>"
        f"Address = 0x00 + cnt<br>Databus ← RCVD_Data{Ie}", size=14)
d.state(780, 50, 110, 70, "<b>RcvDone</b>")
d.state(260, 300, 300, 110,
        f"<b>TxSend</b><br>{I}OE = 0, Address = 0x04 + tx_cnt<br>TX_Data ← Databus<br>"
        f"Valid_D = 0 si TX_RDY = 1 y Ack_out = 1{Ie}", size=14)
d.state(670, 320, 140, 70, f"<b>TxDone</b><br>{I}READY = 1{Ie}")

# Reset -> Idle
d.wire([(0, 245), (50, 245)])
d.text(0, 248, 60, 20, "Reset", 15, align="left")
# Idle -> RxBusReq (prioridad 2)
d.wire([(130, 195), (130, 85), (260, 85)])
d.text(136, 125, 122, 40, "② RX_Empty = 0", 14, align="left")
# Idle -> TxSend (prioridad 1)
d.wire([(130, 265), (130, 355), (260, 355)])
d.text(136, 300, 122, 40, "① Send_comm = 1", 14, align="left")
# RxBusReq -> RxWrite
d.wire([(410, 85), (500, 85)])
d.text(412, 62, 86, 20, "DMA_ACK = 1", 13, extra="whiteSpace=nowrap;")
# RxWrite -> RcvDone
d.wire([(730, 85), (780, 85)])
# RcvDone -> Idle (por arriba)
d.wire([(835, 50), (835, 8), (90, 8), (90, 195)])
d.text(400, -14, 200, 20, "DMA_ACK = 0", 14)
# RxBusReq -> TxSend: arreglo del interbloqueo (trazo grueso)
d.wire([(335, 120), (335, 300)], sw=3.5)
d.text(341, 160, 160, 110,
       "<b>Send_comm = 1</b><br>(tiene prioridad sobre DMA_ACK)<br><b>evita el interbloqueo</b>",
       14, align="left")
# TxSend -> TxDone
d.wire([(560, 355), (670, 355)])
d.text(562, 312, 106, 40, "Ack_out = 0<br>y tx_cnt = 1", 14)
# TxDone -> Idle (por abajo)
d.wire([(740, 390), (740, 440), (90, 440), (90, 265)])
d.text(300, 442, 200, 20, "Send_comm = 0", 14)

# ================================================================ ruta de datos
Y0 = 500
d.text(0, Y0 - 12, 300, 20, "<b>Ruta de datos</b>", 15, align="left")
# contadores
d.box(0, Y0 + 20, 140, 50, f"<b>cnt</b> (0..2)<br>{I}+1 en RxWrite, 2 → 0{Ie}", size=14,
      dashed=True, extra="verticalAlign=middle;")
d.box(0, Y0 + 95, 140, 50, f"<b>tx_cnt</b> (0..1)<br>{I}+1 si Ack_out = 0{Ie}", size=14,
      extra="verticalAlign=middle;")
# sumadores
d.vertex(175, Y0 + 27, 36, 36, "+", "ellipse;html=1;fontFamily=Arial;fontSize=20;"
         "strokeWidth=2;fillColor=#FFFFFF;")
d.vertex(175, Y0 + 102, 36, 36, "+", "ellipse;html=1;fontFamily=Arial;fontSize=20;"
         "strokeWidth=2;fillColor=#FFFFFF;")
d.wire([(140, Y0 + 45), (175, Y0 + 45)])
d.wire([(140, Y0 + 120), (175, Y0 + 120)])
d.wire([(193, Y0 - 2), (193, Y0 + 27)], bus=True)
d.text(198, Y0 - 12, 50, 20, "0x00", 14, align="left")
d.wire([(193, Y0 + 165), (193, Y0 + 138)], bus=True)
d.text(140, Y0 + 145, 48, 20, "0x04", 14, align="right")
# multiplexor de Address
MX, MY = 260, Y0 + 15
d.mux(MX, MY, 100, 165, size=30, horizontal=True)
d.wire([(211, Y0 + 45), (MX, Y0 + 45)], bus=True)
d.wire([(211, Y0 + 120), (MX, Y0 + 120)], bus=True)
d.wire([(235, Y0 + 160), (MX, Y0 + 160)], bus=True)
d.text(205, Y0 + 150, 28, 20, "0", 14, align="right")
d.text(MX + 6, Y0 + 35, 80, 20, f"{I}RxWrite{Ie}", 14, align="left")
d.text(MX + 6, Y0 + 110, 80, 20, f"{I}TxSend{Ie}", 14, align="left")
d.text(MX + 6, Y0 + 150, 80, 20, f"{I}resto{Ie}", 14, align="left")
d.wire([(MX + 100, Y0 + 97), (470, Y0 + 97)], bus=True)
d.text(365, Y0 + 74, 100, 20, "Address /8", 15)

# flag de INT
FX, FY = 700, Y0 + 30
d.box(FX, FY, 110, 90, "<b>INT</b><br>(flag)", size=15, dashed=True,
      extra="verticalAlign=middle;")
d.text(FX + 4, FY + 10, 20, 20, "S", 14, align="left")
d.text(FX + 4, FY + 60, 20, 20, "R", 14, align="left")
d.wire([(FX - 10, FY + 20), (FX, FY + 20)], dashed=True)
d.text(FX - 175, FY + 10, 163, 20, "RxWrite y cnt = 2", 14, align="right")
d.wire([(FX - 10, FY + 70), (FX, FY + 70)], dashed=True)
d.text(FX - 175, FY + 60, 163, 20, "INT_ACK", 14, align="right")
d.wire([(FX + 110, FY + 45), (FX + 170, FY + 45)], dashed=True)
d.text(FX + 115, FY + 22, 55, 20, "INT", 15)
d.text(FX - 175, FY + 100, 345, 50,
       f"{I}Se activa con el 3.<sup>er</sup> byte y queda pendiente aunque la FSM "
       f"siga transmitiendo o recibiendo.{Ie}", 13, align="left", valign="top")

# ================================================================ leyenda
d.wire([(0, 715), (40, 715)], end="none", dashed=True)
d.text(48, 705, 300, 20, "añadido para la interrupción", 15, align="left")
d.wire([(380, 715), (420, 715)], end="none", sw=3.5)
d.text(428, 705, 360, 20, "transición que corrige el interbloqueo CPU↔DMA", 15, align="left")

d.save(sys.argv[1])
print("ok", sys.argv[1])
