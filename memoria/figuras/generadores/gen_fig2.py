"""Figura 2: FSM de la CPU con la interrupción (CPU.vhd, líneas 68-289)."""
import sys
from drawio_lib import Diagram, RED, red

OUT = "fig2_cpu_fsm"
d = Diagram("Fig2-CPU-FSM")
I = "<i>"; Ie = "</i>"

# ---------------------------------------------------------------- estados
# fila superior
d.state(70, 40, 160, 70, f"<b>Receive</b><br>{I}DMA_ACK = 1{Ie}")
d.state(620, 40, 180, 70, f"<b>Transmit</b><br>{I}Send_comm = 1{Ie}")
# fila central
d.state(70, 220, 140, 60, "<b>Idle</b>")
d.state(310, 210, 180, 80, f"<b>Fetch</b><br>{I}INS ← ROM_Data(7..0)<br>PC ← PC + 1{Ie}")
d.state(590, 220, 140, 60, "<b>Decode</b>")
# fila inferior
d.state(20, 410, 230, 140,
        f"<b>ISR_CALL</b><br>{I}PC_reg_backup ← PC<br>PC ← 0x002 (vector)<br>"
        f"Alu_op = op_alubackup<br>INT_ACK = 1<br>on_ISR ← 1{Ie}", dashed=True)
d.state(300, 410, 250, 140,
        f"<b>Execute</b><br>{I}Alu_op, acceso a RAM o salto<br>"
        f"RETI: PC ← PC_reg_backup,<br>op_alurestore, on_ISR ← 0{Ie}")
d.state(600, 410, 210, 80,
        f"<b>Op_Fetch</b><br>{I}TMP ← ROM_Data({red('8')}..0)<br>PC ← PC + 1{Ie}")

# ---------------------------------------------------------------- transiciones
# Reset -> Idle
d.wire([(0, 265), (70, 265)])
d.text(0, 268, 70, 20, "Reset", 15, align="left")
# Idle -> Receive (prioridad 1)
d.wire([(110, 220), (110, 110)])
d.text(115, 150, 110, 40, "① DMA_RQ = 1", 15, align="left")
# Receive -> Fetch (no vuelve a Idle)
d.wire([(230, 75), (400, 75), (400, 210)])
d.text(240, 52, 155, 20, "DMA_RQ = 0", 15, align="left")
# Idle -> Fetch
d.wire([(210, 250), (310, 250)])
d.text(212, 228, 96, 20, "③ si no", 15)
# Idle -> ISR_CALL (prioridad 2) y vuelta
d.wire([(100, 280), (100, 410)], dashed=True)
d.text(0, 300, 96, 80, "② INT = 1 y on_ISR = 0", 15, align="right")
d.wire([(170, 410), (170, 280)], dashed=True)
# Fetch -> Decode
d.wire([(490, 250), (590, 250)])
# Decode -> Transmit
d.wire([(680, 220), (680, 110)])
d.text(686, 150, 140, 40, "TYPE_4 (SEND)", 15, align="left")
# Transmit -> Idle (por arriba)
d.wire([(710, 40), (710, 15), (30, 15), (30, 240), (70, 240)])
d.text(300, -6, 200, 20, "DMA_READY = 1", 15)
# Decode -> Op_Fetch
d.wire([(700, 280), (700, 410)])
d.text(706, 320, 120, 40, "lleva operando", 15, align="left")
# Decode -> Execute (sin operando)
d.wire([(620, 280), (620, 350), (480, 350), (480, 410)])
d.text(346, 340, 128, 66, "sin operando:<br>TYPE_1, RETI,<br>LD …, .ACC", 14, align="right",
       valign="middle")
# Op_Fetch -> Execute
d.wire([(600, 470), (550, 470)])
# Execute -> Idle
d.wire([(340, 410), (340, 330), (190, 330), (190, 280)])

# ---------------------------------------------------------------- leyenda
d.wire([(0, 585), (40, 585)], end="none", dashed=True)
d.text(48, 575, 330, 20, "añadido para la interrupción", 15, align="left")
d.wire([(0, 610), (40, 610)], end="none", color=RED, sw=3)
d.text(48, 600, 330, 20, "mejora (PC de 9 bits, ROM de 512 palabras)", 15, align="left",
       color=RED)
d.text(420, 570, 400, 50,
       "En cada estado se permanece mientras no se cumpla ninguna condición de salida. "
       "①②③: orden de prioridad en Idle.", 14, align="left", valign="top")

d.save(sys.argv[1])
print("ok", sys.argv[1])
