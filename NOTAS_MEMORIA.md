# Notas para la memoria final (LCSE: PIC)

Material en bruto para rellenar `LCSE- Plantilla Memoria Final.docx`. Va ordenado según
los apartados de la plantilla. La plantilla pide explicar **cómo** se resolvió cada reto,
no repetir el enunciado. Límite: 10 páginas más las mejoras, en Arial 12.

Última actualización: 11/12/2026 (simulación con retardos post‑PAR superada con `tb_Nexys_PICtop_timing`).

---

## Tabla "Retos técnicos superados" (estado actual)

| Reto | Estado | Evidencia |
|---|---|---|
| RS‑232 + DMA + RAM | **SÍ** | `tb_DMA_RX` con 0 errores (24/10), prueba en placa con `Nexys_PICtop2` (24/10) y `tb_Terna` con el interbloqueo corregido, 8 casos y 0 errores (23/11) |
| ALU | **SÍ** | `tb_ALU`: 0 errores de comprobación y 0 de bus (21/11) |
| Sistema completo sin interrupción | **SÍ** (simulación) | `tb_PICtop`: 29 comandos, 0 errores, también desde el proyecto de Vivado (23/11). Falta en placa |
| Sistema completo con interrupción | **SÍ** (simulación) | Rama `interrupcion`: `tb_PICtop` con 29 comandos, 0 errores, 29 entradas a la rutina y 29 RETI (07/12). Falta en placa |
| Simulación Behavioral funcionando | **SÍ** | `tb_ALU`, `tb_Terna` y `tb_PICtop` sin errores (23/11); `tb_PICtop` con interrupción y °F, 59 comandos (08/12); `tb_Nexys_PICtop_timing` (top de placa, 8 casos) 20/20 bytes, 0 errores desde el proyecto (10/12) |
| Simulación con retardos funcionando | **SÍ** | Post‑implementación con SDF (corner lento), el mismo `tb_Nexys_PICtop_timing`: 8 casos, 20/20 bytes, 0 errores (10/12). Ver 2.2 |
| Síntesis sin errores | **SÍ** | síntesis + implementación + bitstream sin errores; a 20 MHz WNS = 35,56 ns, WHS = 0,037 ns (10/12) |
| Sistema funcionando en placa | pendiente | top `Nexys_PICtop` por USB‑UART |

Mejoras: rellenar con las del RS‑232 (P1) y las que se hagan después (ver `MejorasPIC.pdf`).

---

## Figuras de la memoria (hechas el 10/12/2026)
En `memoria/figuras/`: un `.drawio` editable y su `.png` (exportado a escala 3) por figura.
Los generadores en Python están en `memoria/figuras/generadores/`
(`bash build.sh fig1 fig2 …`). Si se retoca un `.drawio` a mano, **no volver a generarlo**,
porque se perderían los retoques.

| Figura | Apartado | Qué cuenta del «cómo» |
|---|---|---|
| `fig1_sistema` | 2.1 general | arbitraje (OR `dma_owns_bus` + multiplexor 2:1), `Databus` triestado único, 3 pares de handshake |
| `fig2_cpu_fsm` | 2.1 CPU/INT | `ISR_CALL` en un ciclo, prioridad ① `DMA_RQ` ② INT ③ Fetch, RETI directo a `Execute`, Receive → Fetch |
| `fig3_cpu_pc_rom` | 2.1 CPU/INT | multiplexor del siguiente PC (PC+1, TMP, sombra, vector 0x002), `on_ISR`, mapa de la ROM con el límite 0x100 |
| `fig4_dma` | 2.1 DMA | FSM con `RxBusReq → TxSend` (interbloqueo), `cnt`/`tx_cnt` + base, flag INT S/R |
| `fig5_alu` | 2.1 ALU | registros separados del núcleo, `res_X ← X` por defecto, sombras, triestado `op_oeacc` |
| `fig6_ram` | 2.1 RAM | decodificación de bancos, bit 0 de los switches, multiplexor °C/°F con `Disp_F`, gp_ram 0..255 |
| `fig7_cronograma` | 2.1 comunicación | comando `I41` → `OK`: 3 bytes con `DMA_RQ`/`DMA_ACK`, INT/INT_ACK, ~12 ciclos hasta la rutina, la CPU espera en Transmit a que salga el 1.er byte |

Código de colores (lo eligió el usuario): **rojo = mejora** (8E1, ROM de 512 palabras/PC de
9 bits, 0x32 °F + `Disp_F`, `Temp_stat` para el LED tricolor, `#MAIN` en °F);
**discontinuo = añadido para la interrupción** (es un reto de la tabla, no una mejora); trazo
grueso = bus. En `fig6` el multiplexor °C/°F se dibuja sobre los datos, pero en el VHDL elige la
*dirección* (`Temp_Display`); funcionalmente es lo mismo y conviene decirlo en el texto.

---

## 1) Introducción (ideas)
- Microcontrolador de aplicación específica en VHDL con arquitectura Harvard: ROM de
  programa de 12 bits y RAM de datos de 8 bits.
- Recibe comandos de 3 bytes por RS‑232 desde un PC, los decodifica y responde con 2 bytes.
- Bloques: RS232top (de la P1), DMA, RAM (dos bancos), ALU, CPU y ROM (estas dos
  proporcionadas).
- FPGA Artix‑7 `xc7a100tcsg324-1` (Nexys 4), reloj del sistema de 20 MHz (`clk_wiz` desde
  100 MHz), serie a 115 200 bps con tramas **8E1**.

---

## 2.1) Descripción del sistema

### Diagrama de bloques general (señales a dibujar)
- RS232top ↔ DMA: `RCVD_Data`, `RX_Empty`, `Data_Read`, `TX_Data`, `Valid_D`, `Ack_out`, `TX_RDY`.
- DMA ↔ CPU: `DMA_RQ`, `DMA_ACK`, `Send_comm`, `READY`.
- CPU ↔ ROM: `ROM_Addr[11..0]` y `ROM_Data[11..0]`.
- CPU ↔ ALU: `Alu_op`, `Index_Reg` y los flags `Z C N E`.
- Bus de RAM tras el arbitraje: `Address`, `Write_en`, `OE`.
- **`Databus` triestado compartido** por CPU, ALU, RAM y DMA.
- Salidas: `switches` y `Temp_H`/`Temp_L` (siete segmentos).

### Arbitraje del bus de la RAM (`PICtop.vhd`)
- `dma_owns_bus <= DMA_ACK or Send_comm`: la DMA tiene la RAM cuando la CPU le concede los
  buses (estado Receive) o le pide transmitir (estado Transmit). El resto del tiempo la
  tiene la CPU.
- Hay multiplexores en `Address`, `Write_en` y `OE`. `Databus` es un único bus triestado:
  cada bloque lo deja en `'Z'` cuando no conduce.
- Polaridades: `Reset` activo a nivel bajo y asíncrono en todo el diseño; `Write_en` activo
  a nivel alto; `OE` activo a nivel **bajo**; `Valid_D` y `Ack` activos a nivel bajo.

### RAM (Etapa 1)
- La entidad `RAM` es estructural: decodifica `Address(7..6)` y reparte `Write_en`/`OE`
  entre dos bancos.
  - `ep_ram` (0x00–0x3F): con reset asíncrono, porque son registros de significado
    específico. `T_STAT` arranca en 0x24. Salidas `Switches` (bit 0 de 0x10–0x17) y dos
    decodificadores BCD→7 segmentos para T_STAT (0x31).
  - `gp_ram` (0x40–0xFF): **sin reset**, para que Vivado la infiera como RAM distribuida
    en vez de con flip‑flops sueltos.
- La lectura es asíncrona (combinacional), y la CPU cuenta con ello: en el mismo ciclo de
  Execute pone `RAM_OE='0'` y la ALU captura el dato en el flanco.
- **Fallo de índice fuera de rango en `gp_ram` (lo destapó `tb_PICtop`, 23/11):**
  - Síntoma: XSim aborta en `T19` con `Index 0 out of bound 255 downto 64`
    (`GP_RAM.vhd`, lectura concurrente). `T19` es el primer comando que usa 0x40–0xFF
    (`WR TMP` / `LD .B, [TMP]` sobre 0x41). `tb_Terna` y el TB del profesor nunca acceden a
    esa zona, por eso no salía antes.
  - Causa: **ciclos delta**. Cada nivel de lógica combinacional añade un delta. Traza
    medida al final del `LD .B, [TMP]` (flanco de 9 827 050 ns):

    | delta | `cpu_ram_addr` | `address_mem` | `sel` | `oe_gp` |
    |---|---|---|---|---|
    | it3 | 00 | 41 | 1 | 0 |
    | it4 | 00 | **00** | 1 (viejo) | 0 (viejo) → se lee `contents_ram(0)` → error |

    Al **empezar** una lectura no pasa nada: la dirección llega antes que la habilitación
    (`address_mem` en it4, `sel` en it5, `oe_gp` en it6). Al **terminar**, la dirección cambia
    mientras la habilitación aún está activa. En hardware sería un glitch inofensivo; en
    simulación es fatal porque el índice sale del rango del tipo.
  - La escritura no tiene el problema: el `rising_edge(Clk)` se evalúa en it1, antes de
    que cambie ninguna dirección (it3 en adelante), con todos los valores estables.
  - La forma de onda no muestra deltas (un valor por instante); la traza se sacó con un
    proceso sonda que hace `report` en cada cambio (la iteración sale en el mensaje).
  - Alternativas evaluadas, sintetizando `gp_ram` aislada (xc7a100t, fuera de contexto):

    | Versión | LUTRAM | LUT lógica | Total | ¿Índice siempre en rango? |
    |---|---|---|---|---|
    | Original: array 64..255, `to_integer` directo | 24 (RAM128X1S + RAM64X1S) | 10 | 34 | no |
    | **Elegida: array 0..255** | 32 (RAM256X1S) | 9 | 41 | sí, también con `'X'` (→ 0) |
    | Array 64..255 + función que pliega a 64 | 24 | 17 | 41 | sí |
    | Array 64..255 + función que suma 64 (solo pone a 1 el bit 6) | 24 | 11 | 35 | sí |

    Vivado no recorta las 64 posiciones que nunca se escriben. Se eligió 0..255 por
    sencillez: cuesta 8 LUTRAM más (un 0,01 % de la FPGA) a cambio de que el rango quede
    garantizado por el propio tipo. Para el oral: es un intercambio de área por robustez.
    Guardar la lectura con `address` en vez de con `sel` también evitaba el error, pero no
    cubre los metavalores (`"XX" /= "00"` es verdadero y `to_integer` devuelve 0).

### DMA (Etapa 2): retos resueltos
- **La FIFO de la P1 es First‑Word‑Fall‑Through.** Al leer en un estado y escribir en el
  siguiente se guardaba el byte *siguiente* al leído (lo destapó el TB). Se arregló
  activando `Data_Read` y `Write_en` **en el mismo ciclo** (estado `RxWrite`). La DMA
  depende de que la FIFO siga en modo FWFT.
- **RX:** `RX_Empty='0'` → `DMA_RQ` → espera `DMA_ACK` → escribe en 0x00..0x02. Tras el
  tercer byte escribe 0xFF en `NEW_INST` (0x03), baja `DMA_RQ` y espera `DMA_ACK='0'`. Un
  contador `cnt` (0..3) recuerda el byte por el que va entre comandos.
- **TX:** dos estados. `TxSend` lee 0x04 y 0x05 y los entrega al transmisor; `TxDone`
  mantiene `READY='1'` hasta que baja `Send_comm`. `READY` es combinacional y baja en
  cuanto sube `Send_comm`. `Valid_D` baja solo con `TX_RDY='1'`, así que sube en el mismo
  ciclo que cae `Ack_out` (Figura 3).
- En Idle, `Send_comm` tiene prioridad sobre la recepción.
- **Interbloqueo CPU↔DMA (encontrado al integrar el 21/11, corregido el 23/11):**

  | Ciclo | CPU | DMA |
  |---|---|---|
  | n | Idle con `DMA_RQ=0` → Fetch | Idle, llega un byte → RxBusReq |
  | n+1 | Fetch del SEND (ya no mira `DMA_RQ`) | RxBusReq, `DMA_RQ=1` |
  | n+2 | Decode → Transmit, `Send_comm=1` | RxBusReq, espera `DMA_ACK` |
  | n+3… | espera `READY=1` | `READY=0`, porque no está en Idle/TxDone → **bloqueo** |

  Decisión: se arregla **en la DMA** sin tocar la CPU proporcionada. En `RxBusReq`, si
  llega `Send_comm`, pasa a TxSend. Todavía no ha leído la FIFO ni escrito en RAM, así que
  no se pierde nada, y como `RX_Empty` sigue a '0' retoma la recepción al volver a Idle.
  - **Implementación:** en `RxBusReq`, un segundo `if Send_comm = '1' then NextState <=
    TxSend` después del de `DMA_ACK`. La última asignación gana, así que `Send_comm` tiene
    prioridad. Da igual en la práctica, porque la CPU no puede estar en Receive y en
    Transmit a la vez: `DMA_ACK` y `Send_comm` son excluyentes. `READY` no hubo que
    tocarlo, porque el camino nuevo pasa por TxDone. `cnt` tampoco cambia, porque solo
    avanza en RxWrite.
  - **Evidencia:** caso 8 de `tb_Terna`. Antes del arreglo, 8b y 8c fallaban por timeout
    de READY (5 errores) y 8a pasaba gracias a la prioridad de Idle. Después pasan los tres.

### ALU (Etapa 3): cómo se ha resuelto
Estructura de la Figura 6: **registros separados del núcleo combinacional**.
- Proceso secuencial con A, B, ACC, INDEX y los flags Z, C, N, E: reset asíncrono a 0,
  carga en el flanco de subida (cada operación dura un ciclo, como exige el enunciado).
- Proceso combinacional que calcula el valor siguiente (`res_*`). **Valor por defecto =
  valor actual** de cada registro, así una operación solo cambia lo que le toca y no se
  infieren latches.
- Puertos conectados de forma concurrente desde las señales internas
  (`FlagZ <= Z`, `Index_Reg <= IDX`).
- `Databus` en `'Z'` por defecto; conduce ACC solo en `op_oeacc`.

Semántica de las operaciones (decisiones de diseño a explicar):

| Operación | ACC | Flags |
|---|---|---|
| ADD | A+B | suma en 9 bits: **C = bit 8**; **N = bit 4** de la suma de nibbles en 5 bits; Z sobre los 8 bits |
| SUB | A−B | C = bit 8 de la resta en 9 bits = **préstamo**; N = préstamo de nibble (`A(3..0) < B(3..0)`); Z |
| SHIFTL / SHIFTR | ACC desplazado, entra un 0 | ninguno |
| AND / OR / XOR | A op B | Z |
| CMPE / CMPL / CMPG | **sin cambios** | solo Z (1 = verdadero), comparación sin signo |
| ASCII2BIN | A ∈ [0x30, 0x39] → `"0000" & A(3..0)`; si no, 0xFF | E |
| BIN2ASCII | A ≤ 9 → `"0011" & A(3..0)`; si no, 0xFF | E |
| LD / mov / nop / oeacc | según el destino | **ninguno** (se conservan) |

- N es el *half‑carry* de otros micros (H en Z80/AVR, AC en 8085, DC en PIC). En la resta
  se tomó 1 = préstamo, coherente con C. En los PIC de Microchip DC va invertido, así que
  conviene justificarlo.
- Las conversiones aceptan solo 0–9 por indicación del profesor (el enunciado decía
  "menores de 0x10").
- **Por qué importa que se conserven flags y ACC (ejemplos de la ROM):**
  - `CMPE; JMPT; LD .B, I; CMPE; JMPT`: un LD entre comparación y salto no puede tocar Z.
  - `#SWITCH`: `ASCII2BIN` → `LD .A,.ACC` → `LD .B,X01` → `CMPG` → `WRI SWBASE` escribe
    **ACC**, así que la comparación no puede tocar ACC.

Errores encontrados y corregidos en la ALU (útil para "retos superados"):
1. Proceso combinacional sin valores por defecto → **latches** en `res_*`, en los flags y en
   `Databus`.
2. `FlagC`/`FlagN` sin asignar (`'U'`); flags no registrados.
3. Z calculado con el ACC **anterior** (una señal no se actualiza dentro del proceso).
4. Puertos `out` leídos dentro de la arquitectura (VHDL‑93 no lo permite) → se pasó a
   señales internas.
5. Lazos combinacionales al copiar `res_*` en `Z`/`IDX` dentro del mismo proceso.
6. Anchos: una suma de 8 bits asignada a 9; 4 bits asignados a 8 (`res_ACC <= A(3..0)`).
7. N tomando `A(4..0)`/`B(4..0)` (bit del nibble alto) en vez de ampliar `A(3..0)` a 5 bits.
8. ASCII2BIN solo miraba el nibble bajo (`'I'`=0x49 daba 9 sin error).
9. BIN2ASCII concatenaba 12 bits en 8 y no marcaba error para A ≥ 0x10.
10. `ACC = (others=>'0')` sin contexto de tipo: rompió la síntesis del 17/11.

### CPU y ROM (proporcionadas): lo revisado
- La ROM coincide con `PIC/PROGRAM` (programa hasta 0x0E0).
- **Ensamblador propio (01/12).** Vivado no lee `PROGRAM`: sintetiza `ROM.vhd`, que generó
  el ensamblador del profesor, y ese ensamblador no lo tenemos. Para poder cambiar el programa
  (interrupción DMA → CPU) sin recalcular los saltos a mano, Claude escribió
  `PIC/pic_asm.py` (Python, solo usa la biblioteca estándar). Sigue la sintaxis de la sección 9
  del enunciado y genera `ROM.vhd` con el mismo formato.
  - **Validación:** al ensamblar el `PROGRAM` original sale un fichero **idéntico byte a byte**
    al `ROM.vhd` del profesor (225 palabras; `--check`).
  - **Comprobaciones:** detecta etiquetas sin definir, etiquetas en una línea con salto,
    `LD` entre registros ilegales, valores de más de 12 bits y programas de más de 256
    palabras (el PC es de 8 bits). Además, evalúa cada palabra con las constantes de
    `PIC_pkg` y exige que mida 12 bits.
  - **Uso:** `python PIC/pic_asm.py PIC/PROGRAM` (escribe `PIC/ROM.vhd`); con `--list`
    saca el listado dirección/palabra/línea, útil para seguir el PC en simulación.
  - **Instrucción nueva (p. ej. `RETI`):** se define su constante en `PIC_pkg` y se
    añade una entrada a `SIMPLE` o `JUMPS` en el script.
  - **Ocupación:** el programa actual usa 0x000–0x0E0, así que quedan 31 palabras libres.
- La CPU es una FSM `Idle → Fetch → Decode → (Op_Fetch) → Execute → Idle`, más
  `Receive` (cede buses mientras `DMA_RQ=1`) y `Transmit` (`Send_comm=1` hasta
  `DMA_READY=1`). Registros PC, INS y TMP. Solo atiende `DMA_RQ` en Idle, entre
  instrucciones.
- Instrucciones de 1 palabra: tipo 1, `LD reg, .ACC` y SEND. El resto ocupa 2 palabras
  (pasa por Op_Fetch).
- Observaciones:
  - una instrucción de tipo 3 ilegal la dejaría bloqueada en Execute (no ocurre con esta ROM);
  - tiene el interbloqueo con la DMA descrito arriba.
  - No se modifica.

### Programa: comandos y respuestas (para explicar y para la prueba en placa)

| Comando | Acción | Respuesta |
|---|---|---|
| `I` + interruptor (0–7) + valor (0/1) | escribe en 0x10+i | `OK` / `ER` |
| `A` + actuador (0–9) + valor (0–9) | escribe en 0x20+i | `OK` / `ER` |
| `T` + decenas (0–2) + unidades (0–9) | T_STAT = BCD (displays) | `OK` / `ER` |
| `SI` + i | lee el interruptor | `S` + valor ASCII |
| `SA` + i | lee el actuador | `A` + valor ASCII |
| `ST` + cualquiera | lee T_STAT | 2 dígitos ASCII |
| otro | — | `ER` |

---

## 2.2) Simulaciones y prueba en placa

### Testbenches (los requeridos por §8.7)
- **Problema general:** `Transmit` del profesor (`RS232_test.vhd`) envía **8N1** a
  8680.6 ns por bit, pero el RS232 de la P1 usa **8E1** y descarta los bytes con paridad
  incorrecta. Los TB usan su propio `SendByte` 8E1 con un bit de 173 ciclos (8.65 µs),
  igual que P1.
- **`tb_Terna`** (`P2_ALU_CPU.srcs/sim_1/new/tb_Terna.vhd`, sucesor de `tb_DMA_RX`):
  RS232top real + DMA + RAM, con la CPU modelada en el TB. Monitor de escrituras en RAM,
  decodificador 8E1 de `RS232_TX` y comprobación de los protocolos (`Data_read` de un
  ciclo, nada sin `DMA_ACK`, bus en Z sin dueño, `Valid_D`/`Ack`).
  - Casos 1–7 (los de `tb_DMA_RX`, superado el 24/10): reset, comandos con `DMA_ACK`
    rápido y retrasado (3 bytes acumulados en la FIFO), SEND con el transmisor ocupado y
    RX durante un SEND.
  - **Modelo de CPU más fiel que en `tb_DMA_RX`:** solo concede `DMA_ACK` estando libre,
    nunca con `Send_comm='1'` (Transmit) ni con `cpu_busy='1'` (ejecutando). El modelo
    anterior concedía en cualquier momento y por eso no destapaba el interbloqueo. Es una
    lección para la memoria: un TB que modela mal el entorno da falsos aprobados.
  - **Caso 8 (interbloqueo):** llega un byte con la CPU ocupada y la CPU lanza SEND sin
    mirar `DMA_RQ`, con `Send_comm` subiendo 0, 1 y 5 ciclos después de que caiga
    `RX_Empty` (8a: la DMA aún en Idle; 8b: la carrera real; 8c: varios ciclos en
    RxBusReq). Los tres bytes forman "SI4", así que se comprueba también que el byte
    pendiente se recibe después del SEND.
  - Falló antes del arreglo (8b y 8c) y pasó después: 8 casos, 0 errores (23/11).
- **`tb_ALU`** (`P2_ALU_CPU.srcs/sim_1/new/tb_ALU.vhd`), superado el 21/11:
  - **Temporización:** los estímulos cambian en el flanco de bajada y la ALU captura en el
    de subida, así que no hay carreras.
  - **ACC:** se lee por el bus con `op_oeacc`, como lo haría la CPU. A y B se comprueban
    indirectamente, sumándolos.
  - **Monitor de bus:** comprueba en cada ciclo que la ALU no conduce fuera de `op_oeacc`
    y que no hay contención.
  - **12 casos:** reset (inicial y a mitad de ciclo); cargas y movimientos; ADD y SUB con
    casos límite de C/N/Z (0xFF+0x01, 0x0F+0x01, 0x10+0x00, 0x00+0x10, 0x0F+0x11,
    0x03−0x05…); shifts sin flags; lógicas (solo Z); comparaciones verdadera/falsa sin
    signo y sin tocar ACC; conservación de flags; conversiones con sus límites ('/', ':',
    'I', 0x0A, 0x10); y las secuencias reales de `#SWITCH` y `#TEMP`.
  - **Validación del propio TB:** contra una copia de la ALU con el fallo del bit 4 en N
    detecta 4 errores. Es un buen argumento para la memoria: el TB no aprueba cualquier
    cosa.
- **`tb_PICtop`** (`P2_ALU_CPU.srcs/sim_1/new/tb_PICtop.vhd`, VHDL‑2008), superado el 23/11:
  - Sistema completo real (RS232top, DMA, RAM, CPU, ROM, ALU) ejecutando el programa de la
    ROM. El TB hace de PC: 8E1, 115 200 bps, y espera la respuesta de 2 bytes antes de
    enviar el siguiente comando (el protocolo del programa).
  - **Caja negra:** solo mira `RS232_TX`, `switches`, `Temp_H` y `Temp_L`. Las lecturas
    se comprueban con los comandos de consulta (`SI`, `SA`, `ST`).
  - **Monitores internos con nombres externos VHDL‑2008:** 'X'/'U' en `Databus` o en el
    bus de la RAM a mitad de ciclo (contención), y un watchdog que da error si `Send_comm`
    pasa de 400 µs activo (interbloqueo CPU↔DMA).
  - 29 comandos en 7 casos: reset (displays `24`, `ST?`→`24`); `I41`/`I71`/`I40` con los
    LEDs; `I81`, `I42`, `I4X`, `IX1`→ER sin cambios; `SI7`→`S1`, `SI4`→`S0`, `SI8`→ER;
    `A35`, `SA3`→`A5`, `A90`, `SA9`→`A0`, `A3X`/`AX5`/`SAX`→ER y el actuador sigue a 5;
    `T19` (displays `19`), `ST?`→`19`, `T29`, `T31`/`T2X`→ER sin cambios, `ST0`→`29`, `T00`;
    `X12`, `SX1`, `i41`→ER; los A/T no tocan los switches; recuento total de bytes.
  - Resultado: 0 errores de estímulo, de tramas, de bus y de watchdog.
  - Primera ejecución: destapó el fallo de índice de `gp_ram` (ver RAM).
- **Por qué el TB del profesor (`PICtop_tb`) no sirve como prueba:** usa `Transmit` 8N1
  (el receptor 8E1 rechaza las tramas por paridad), solo envía `I41` y corre 1000 ns por
  defecto. No llega a la RAM de propósito general ni comprueba nada.
- **Limitación conocida del diseño (no es un fallo):** hay un solo buffer de recepción y no
  hay control de flujo. Si el PC envía un comando sin esperar la respuesta del anterior,
  los bytes nuevos pueden sobrescribir 0x00–0x02 mientras la CPU aún los está leyendo. Por
  eso el TB respeta el protocolo de esperar la respuesta (posible mejora: doble buffer).

### Placa
- Ya hecho (2a, 24/10): `Nexys_PICtop2` con lazo JA1–JA2, lectura/escritura de RAM con
  los botones, switches 0x10–0x17 en los LEDs y T_STAT en los displays.
- **Top de placa 2b** (`sources_1/new/Nexys_PICtop.vhd` + `constrs_1/new/Nexys_PICtop.xdc`,
  escritos el 24/11 a partir de los del profesor):
  - USB‑UART en vez del lazo JA: `RS232_RX <= UART_TXD_IN` (C4), `UART_RXD_OUT <= RS232_TX`
    (D4). Los nombres son los del chip USB: `TXD_IN` es lo que el PC transmite y entra a
    la FPGA. Fallo cometido por el camino: asignarlas al revés deja `RS232_TX` con dos
    drivers (el PIC y el puerto) y `RS232_RX` sin ninguno.
  - `JA`, `UART_CTS` y `UART_RTS` fuera de la entidad y comentados en el XDC. Entidad y XDC
    deben ir a la par: un puerto sin pin hace fallar el bitstream (DRC), y una restricción
    de un puerto que no existe da *critical warning*.
  - **Reset:** `reset_p <= not SW(15)` va al `clk_wiz`; `reset <= locked` va al PIC y al
    contador. `locked` ya incluye el switch, porque un MMCM en reset pone `locked='0'`.
    **Bucle evitado:** la primera versión hacía `reset <= locked and SW(15)` y
    `reset_p <= not reset`. Con `locked='0'` al arrancar, el `clk_wiz` se queda en reset
    para siempre y el PIC no arranca nunca. Regla: el reset de un generador de reloj solo
    depende de entradas externas, nunca de su propio `locked`.
  - `LED(15) <= reset`: encendido = PIC funcionando; switch arriba y LED apagado = reloj
    sin enganchar.
  - Para el oral: `locked` no está sincronizado con los 20 MHz, así que la liberación del
    reset es asíncrona (posible mejora: sincronizador de reset de 2 FF, junto con un 2.º FF
    en la línea RX, que con el USB‑UART ya es asíncrona).
- **`tb_Nexys_PICtop_timing`** (`sim_1/new`, VHDL‑2008), superado en behavioral el 24/11:
  top completo con el modelo de la IP `clk_wiz`, solo por pines (sirve tal cual para
  post‑síntesis/post‑PAR). Casos: PIC en reset con `SW(15)=0`; arranque (sale de reset
  1,05 µs después de subir el switch, en el modelo); displays `4`/`2` multiplexados;
  `I41`→`OK` + LED4, `SI4`→`S1`; reset en marcha que borra los switches y reengancha,
  `SI4`→`S0`. 0 errores y 6/6 bytes. Validación: con el bucle de reset de la primera
  versión da 8 errores.
- **`tb_Nexys_PICtop_timing` ampliado y simulación con retardos (10/12, para el oral):**
  - Casos nuevos: 7, displays en °F con `SW(13)` (32, 41 y 84 tras una vuelta de `#MAIN`,
    < 200 µs; al bajar el switch vuelve a °C); 8, `I81` → `ER` sin tocar los LEDs; y en el
    6, `SW(14)` (factor ×2: con T00 el azul baja de 112 a 28). 8 casos, 20 bytes.
  - Para no esperar el multiplexado de los displays (3,3 ms por dígito, caro con
    retardos) se comprueba el dígito que esté encendido; solo para 84 se esperan los dos.
  - **El UUT se instancia con `component`, no con `entity work.`**: en la simulación con
    retardos el UUT es el netlist en **Verilog** (`write_verilog -mode timesim` + SDF;
    Vivado no genera timesim en VHDL) y desde VHDL un módulo Verilog solo se enlaza a
    través de un componente.
  - **Behavioral** (desde el proyecto): 0 errores, 20/20 bytes, 10,46 ms simulados, ~1 min.
    Prueba de mutación: esperar 85 °F en vez de 84 da `SIMULACION CON ERRORES`.
  - **Post‑implementación timing** (Run Simulation → Run Post‑Implementation Timing
    Simulation): SDF del corner lento retroanotado sobre `tb_Nexys_PICtop_timing/UUT`;
    0 errores, 20/20 bytes, todas las salidas iguales que en behavioral. Tarda ~23 min
    (elaboración 63 s). El PIC sale de reset 1,064 µs después de subir `SW(15)`
    (1,055 µs en behavioral).
  - **Avisos `$width` (para explicarlos en el oral):** 12 avisos, todos 10 ns después de
    bajar `SW(15)` con el sistema en marcha (caso 5, t ≈ 3319,246 µs): al entrar el MMCM
    en reset deja un último pulso de reloj de ~415 ps (mínimo 500 ps) en los FF de CPU,
    DMA, RS232 y FIFO. Es inofensivo porque `locked` cae a la vez y el PIC entra en reset
    (y sigue en reset ~1 ms hasta que el reloj vuelve a enganchar); todo lo de después
    sale bien. En el arranque inicial no aparece. Mejora posible: activar en el `clk_wiz`
    la salida con *safe clock startup* (BUFGCE habilitado por `locked`), que no deja
    pasar pulsos durante el reset ni el enganche.
  - **Ondas para el oral (11/12)**, generadas con XSim y comprobadas al volver a abrirlas:
    - `sim_1/new/tb_Nexys_PICtop_timing.wcfg` (behavioral, la que abre sim_1): 6 grupos.
      1, reloj y arranque (`clk`, `locked`). 2, USB‑UART y FIFO. 3, DMA y bus
      (`PresentState`, `DMA_RQ`/`DMA_ACK`, `address`, `databus`, `Send_comm`, `READY`).
      4, interrupción (`INT`, `INT_ACK`, `current_state` con `ISR_CALL`, `on_ISR`, PC y su
      sombra, `INS_reg`). 5, ALU y contexto (`alu_op`, A/B/ACC y sus `_backup`,
      flags). 6, °C/°F y salidas (0x31, 0x32, `Temp_Display`, displays y LED RGB).
    - `sim_1/new/tb_Nexys_PICtop_timing_time_impl.wcfg` (con retardos; abrirla a mano con
      File → Open Waveform Configuration): solo redes que existen en el netlist.
    - 7 marcadores en las dos: (1) `locked` 41,455 µs; (2) INT de `I41` 362,32 µs, con el
      PC en 0x057 dentro de `#MAIN`; (3) fin de la rutina 464,72 µs, el PC vuelve a
      0x059 = sombra (la instrucción en curso se termina antes de saltar); (4) reset en
      marcha 3319,22 µs; (5) INT de `T05` con `SW(13)` = 1, 6659,19 µs; (6) 0x32 pasa de
      32 a 41 en 6801,7 µs (142 µs después de la INT: la rutina y luego la vuelta de
      `#MAIN`); (7) INT de `I81` → `ER`, 10 245,29 µs.
  - **Diferencias behavioral ↔ netlist (para explicarlas en el oral):**
    - **Retardo:** `INT` sube 13 ns después que en behavioral (362,333 frente a 362,320 µs)
      y `DMA_RQ` 14 ns: es el tiempo de reloj→Q más el rutado.
    - **Glitches:** `DMA_RQ` tiene los mismos 3 flancos por comando y además pulsos de
      ≤ 0,25 ns (lógica combinacional). No hacen daño porque la CPU solo lo muestrea en
      el flanco de reloj, y el análisis estático garantiza que se ha estabilizado antes.
    - **`INT_ACK` desaparece:** es combinacional (vale 1 en `ISR_CALL`) y la síntesis lo
      mete dentro de la DMA, que lo deduce de `on_ISR` y del estado. En el netlist hay
      una red llamada `INT_ACK` en PICtop, pero es **otra señal** (cambia en cada
      instrucción): los nombres del netlist no siempre corresponden al VHDL.
    - **Bus triestado → multiplexor:** `databus` vale `ZZ` en behavioral cuando nadie
      lo conduce y `00` en el netlist: en una FPGA no hay triestados internos.
    - Los estados (`current_state`, `PresentState`) salen como bits codificados
      (`FSM_sequential`/`FSM_onehot`), y la RAM como biestables sueltos: por eso en
      la onda con retardos no se ven los nombres de estado ni 0x31/0x32.
- Pendiente: prueba con un terminal a **115200 8E1** (paridad Even) enviando los comandos
  de la tabla.

---

## 2.3) Resultados de síntesis (pendiente)
Tabla a sacar de Vivado: Slices, LUTs, FFs, DSP, BRAM, f_clk (20 MHz, WNS) y potencia.
Comprobar y comentar:
- que no se infiere ningún latch;
- que `gp_ram` sale como RAM distribuida (LUTRAM);
- que no hay DSP (la ALU es de 8 bits, solo LUTs y carry chain).

---

## 2.4) Mejoras
- Las del RS‑232 de la P1, entre ellas la paridad par (8E1).
- **2a. LED tricolor según la temperatura (29/11, simulada y funcionando en placa):**
  - **Dónde:** en el top de placa (`Nexys_PICtop`), no en el PIC: es un periférico de la
    placa. El PIC solo exporta el byte BCD de T_STAT (puerto nuevo `Temp_stat`, de `ep_ram`
    → `RAM` → `PICtop`, igual que `Temp_H`/`Temp_L`). No se toca la ROM: el color se
    cambia con el comando `T` que ya existía.
  - **`PWM.vhd`** (genérico `N`=8): sin contador propio, compara `cnt` con `duty`;
    `pwm_out = '1'` mientras `cnt < duty` (duty 0 = apagado; máx. 255/256). Salida
    registrada (sin glitches en el pin, latencia de 1 ciclo). Tres instancias comparten
    `contador(7 downto 0)`: f_PWM = 20 MHz/256 ≈ 78 kHz, ahorra FFs y deja los canales en
    fase. El contador vuelve a 0 en 100 000 000 (no es potencia de 2): cada 5 s un
    periodo dura un ciclo más, inapreciable.
  - **Fallo corregido:** la primera versión tenía reset **síncrono** (el `if Reset` dentro
    de `rising_edge`). Con `SW(15)=0` el `clk_wiz` está en reset y **no da flancos**, así
    que el LED se quedaría congelado en su último estado. Se pasó a asíncrono, como el resto.
  - **`duty` se usa al vuelo:** si cambia a mitad de periodo, ese periodo sale mixto (en
    `tb_PWM`: 64→192 a mitad da 156 ciclos en 2 pulsos). Inapreciable en un LED; la
    alternativa sería capturar `duty` cuando `cnt = 0`.
  - **Color:** BCD → binario con `d·10 = d·8 + d·2` (desplazamientos, sin multiplicador),
    ampliando a 8 bits antes de sumar. Rampas continuas de 8 por grado (`·8` = desplazar 3):
    0–14 °C azul→verde (`B=(14−t)·8`, `G=t·8`), 15–29 °C verde→rojo (`G=(29−t)·8`,
    `R=(t−15)·8`). Máximo 112/255 por canal (los RGB deslumbran a duty alto) y la suma de
    canales siempre 112 (brillo constante). Si T_STAT > 29 se satura (las restas no se
    desbordan). Proceso combinacional con valores por defecto: sin latches.
  - **XDC:** `LED16_R` N15, `LED16_G` M16, `LED16_B` R12 (LVCMOS33).
  - **Evidencia:** `tb_PWM` 0 errores (duty 0/1/64/128/200/254/255, latencia, pulso
    único, reset asíncrono; validado contra un PWM con `<=` que da 15 errores).
    `tb_Nexys_PICtop_timing` ampliado (caso 6, mide el duty en los pines integrando tiempo
    a '1' en 256 ciclos): reset (0,0,0); 24 °C (72,40,0); T05 (0,40,72); T15 (0,112,0);
    T29 (112,0,0); T00 (0,0,112); 14/14 bytes, 0 errores. `tb_PICtop` y `tb_Terna`
    siguen a 0 errores con el puerto nuevo.
  - **Prueba en placa: el brillo (01/12).** Al bajar el factor de las rampas de ×8 a ×2
    (máximo por canal de 112/256 a 28/256) el LED parecía igual, aunque el bitstream sí
    incluía el cambio. El motivo es la percepción: el brillo aparente crece más o menos
    como una potencia de exponente ~1/3 de la luz emitida, así que 4× menos luz se ve
    solo ~1,6× más tenue. Además, el tono no cambia (los tres canales se escalan igual),
    los RGB de la Nexys son muy intensos y se comparaba de memoria entre dos
    programaciones. Para verlo se añadió **`SW(14)`, que elige el factor en caliente**
    (abajo ×8, el diseño documentado; arriba ×2): `k` vale 3 o 1 y
    `shift_left(x, k)` se sintetiza como un multiplexor, no como un multiplicador.
    `SW` va en la lista de sensibilidad de `p_color`. Con el LED a 0 °C (solo azul),
    al conmutar el switch el cambio se ve claramente. La polaridad se eligió para
    que con el switch abajo `tb_Nexys_PICtop_timing` siga esperando la tabla de ×8.
    Idea para la memoria: un ciclo de trabajo no equivale a un brillo percibido, y
    un cambio de intensidad solo se aprecia comparándolo con una referencia al lado.
  - **Fallo encontrado de paso:** en la versión del commit a39c2b9, la rampa azul era
    `to_unsigned(10, 8) - t` en vez de `14 - t`. Para t = 11…14 la resta daba la vuelta
    (10 − 12 = 254) y el azul salía casi al máximo. Corregido a 14.
  - **Pendiente:** volver a lanzar `tb_Nexys_PICtop_timing` con el `SW(14)` nuevo;
    decidir si el switch se queda en el diseño final y, si se queda, actualizar los
    comentarios de la cabecera y de `p_color` (siguen diciendo solo "8 por grado").
- **Interrupción DMA → CPU en lugar de polling (en análisis, 03/12; sin implementar).**
  - **Qué es:** no es una mejora, es el reto "Sistema completo con interrupción" de la
    tabla. La diapositiva "Modificación: uso de interrupción" pide «modificar los
    ficheros entregados para que el sistema actúe por interrupción en lugar de hacer
    polling», con una línea nueva DMA → CPU. La mejora 1b del PDF ("interrupciones
    **adicionales**") son fuentes **además** de esta (watchdog, tiempo entre bytes,
    displays, prioridades), así que van después.
  - Pasos del profesor: INT → salvar contexto (ALU: A, B, ACC, Index, flags; CPU: PC,
    IR, tmp) → INT_Ack → vector → RETI como instrucción tipo 2 → (opcional) máscaras.
  - **Análisis con números (para explicar en la memoria qué aporta y qué no):**
    - Bucle de polling `#INIT` (`LD`, `LD`, `CMPL`, `JMPT`): 5 + 5 + 4 + 5 = **19 ciclos**
      = 0,95 µs a 20 MHz. `CMPL` no tiene operando y se salta `Op_Fetch`.
    - Peor caso: NINST cambia justo después de leerlo → 14 ciclos que le quedan a la
      vuelta en curso + 19 de una vuelta completa = **33 ciclos ≈ 1,65 µs**.
    - Un comando: 3 bytes × 11 bits (8E1: inicio + 8 + paridad + parada) / 115 200 bps
      ≈ 95,5 µs por byte, **≈ 286 µs** en total.
    - El polling supone un 0,3 % del tiempo de llegada de un comando (0,6 % en el peor
      caso). **Conclusión:** la ventaja de la interrupción no está en reaccionar más
      rápido, sino en **liberar a la CPU**. Solo compensa si el programa principal tiene
      trabajo propio. Si la CPU espera sin hacer nada (no hay NOP en el ISA: habría que
      usar un salto a sí misma o un estado de espera), no se gana nada y apenas queda
      contexto que guardar.
    - **Retraso con interrupción (calculado el 08/12 a partir del VHDL, caso de ejemplo).**
      Detalle importante: tras ceder el bus (`Receive`), la CPU va a **`Fetch`, no a
      `Idle`**, así que siempre ejecuta una instrucción entera antes de poder ver INT.
      Ejemplo con el tercer byte de un comando llegando mientras `#MAIN` va por el
      `SUB` de 0x02A (cifras contadas desde el ciclo en que INT ya vale 1):
      `Receive` → `Fetch` → `Decode` → `Execute` → `Idle` (ve INT: **4 ciclos**) →
      `ISR_CALL` → `Idle` → `Fetch`/`Decode`/`Op_Fetch`/`Execute` del `JMP #RUTINA` →
      `Idle` → `Fetch` de la primera instrucción de la rutina: **12 ciclos = 600 ns**.
      Un `SUB` no lleva operando: si la instrucción en curso lo lleva, se suma el ciclo
      de `Op_Fetch`. El peor caso lo marca la instrucción más larga de `#MAIN`; aun así
      sigue siendo despreciable frente a los ≈95,5 µs que tarda cada byte.
  - **Decidido o razonado hasta ahora:**
    - Fuente de INT: la **DMA**, que es quien sabe que han llegado los 3 bytes.
    - INT_Ack hace falta: si INT sigue activa tras RETI, la CPU la volvería a atender
      como si fuera un evento nuevo. Es el mismo handshake que `DMA_RQ`/`DMA_ACK`.
    - Si INT se mira en `Idle`, IR y tmp no hace falta guardarlos (la instrucción ya
      terminó). El **PC sí**, siempre: es la dirección de retorno.
    - El contexto de la ALU necesita operaciones nuevas en `alu_op` (guardar y
      recuperar). Con un solo juego de registros sombra solo se admite una interrupción
      a la vez.
    - La CPU **sí puede escribir en la RAM** sin la DMA (instrucción `WR`, rama `TYPE_3`
      de `Execute`). Pero de la ALU solo sale ACC al bus (`op_oeacc`), así que guardar
      A y B en RAM con el ISA actual no es directo.
    - **Vector (06/12): en la dirección del vector va un `JMP #RUTINA`**, no la rutina
      misma. La FSM carga en el PC una constante fija (el vector) y la ROM ejecuta ese
      salto por el camino normal (Idle → Fetch → Decode → Op_Fetch → Execute). Coste:
      2 palabras de ROM y 5 ciclos más de latencia. A cambio, la rutina puede estar en
      cualquier sitio y el ensamblador calcula su dirección. Es lo mismo que hacen los
      PIC de Microchip (vector en 0x0004 con un salto a la rutina).
    - **Mapa de la ROM (06/12):** en 0x000 un `JMP #MAIN` de arranque, y el vector justo
      detrás. Como un `JMP` ocupa **2 palabras** (código + dirección), el de arranque
      llena 0x000–0x001 y el vector queda en **0x002** (`JMP #RUTINA` en 0x002–0x003). El
      programa principal empieza en 0x004.
    - **INT_Ack (06/12):** la CPU responde a INT con INT_Ack y la DMA baja INT al verlo,
      igual que el par `DMA_RQ`/`DMA_ACK` que ya usa para pedir el bus. Lo que resuelve:
      que la CPU no vea dos veces la misma INT. Lo que no resuelve por sí solo: una INT
      **nueva** (el siguiente comando completo) mientras la rutina sigue en marcha.
    - **INT sale de un flag en la DMA, no de un estado nuevo (06/12).** El flag se pone a
      '1' cuando la DMA completa el comando (`RxWrite` con `cnt = 3`, el mismo ciclo en que
      escribe 0xFF en 0x03) y se borra con INT_Ack. Así la FSM de la DMA sigue libre para
      `RX_Empty` y `Send_comm` mientras la CPU tarda en atender.
    - **Interrupciones deshabilitadas durante la rutina (06/12).** La CPU tiene su propio
      flag: se activa al aceptar INT y se borra con RETI; mientras está activo, Idle no
      mira INT. Con el flag de la DMA, una INT que llegue durante la rutina **no se
      pierde**: queda pendiente y se atiende en el primer Idle después del RETI. Solo cabe
      una pendiente (el flag es de 1 bit).
    - **Rutina de atención (06/12):** es el decodificador (`LD .A, [RCBUF0]`…) más todo
      lo que cuelga de él: `#OUT`, `#SWITCH`, `#LEVER`, `#TEMP`, `#SND`, `#LEVSND`,
      `#SWSND`, `#TSND`, `#ERR`. Desaparecen las 4 líneas del polling de `#INIT`. La
      rutina tiene **5 salidas** (`JMP #INIT` en `#OUT`, `#LEVSND`, `#SWSND`, `#TSND` y
      `#ERR`): todas deben acabar en RETI, directamente o saltando a una salida común.
    - Aclarado con el profesor (06/12): en este sistema la CPU está casi libre, así que
      la interrupción tiene un fin **didáctico** (entender el flujo CPU–ROM–DMA), no de
      rendimiento.
    - Aclarado (06/12): esperar con una instrucción de espera en hardware **no** ahorra
      RETI ni cambios en el ensamblador; es todo lo de `JMP #MAIN` más un código y un
      estado nuevos. Una espera *sin* interrupción (tipo `WFE`: la CPU se para y sigue
      en la línea siguiente) sí sería más simple, pero no cumple los pasos del profesor
      (contexto, INT_Ack, vector, RETI).
    - Restricciones vistas: el programa ocupa **225 de 256 palabras** de ROM; todas las
      instrucciones `TYPE_2` pasan por `Op_Fetch`; la FIFO de RX del RS232 tiene **16
      posiciones** (ya es una cola en hardware).
  - **Opciones estudiadas para darle trabajo de fondo a la CPU:**
    - *Cola de comandos en RAM* llenada por la rutina: sin confirmar que el problema
      exista (falta comparar el tiempo de proceso de un comando largo + `Transmit` con
      los 95,5 µs por byte) y la FIFO de 16 posiciones ya hace de cola.
    - *Multiplexar los displays por software*: **descartada**. La multiplexación ya la
      hace el top de placa en hardware (`Nexys_PICtop.vhd`, `contador(16)` alterna
      segmentos y `AN`). Pasarla a la CPU mueve a software algo que ya funciona, sin
      ganar nada en el resultado.
    - *Watchdog*: el caso que resuelve (un comando incompleto deja la DMA a medias y
      desfasa los siguientes) se arregla con un temporizador **dentro de la DMA** que
      ponga `cnt` a 0. No necesita a la CPU, así que es una mejora de la DMA y no una
      interrupción. Solo sería una interrupción adicional si la CPU tuviera que
      intervenir (por ejemplo, responder `ER`).
    - **Programa principal (06/12): `#MAIN JMP #MAIN`.** No añade instrucciones ni
      estados; la CPU pasa por Idle cada 5 ciclos, así que ahí es donde ve INT.
    - **Entrada a la interrupción en un solo estado (06/12).** En el mismo ciclo: activar
      el flag «en rutina», guardar el PC en su sombra, `Alu_op` de guardar contexto,
      INT_Ack y cargar el vector en el PC. Ninguna acción depende del resultado de otra y
      todas se registran en el mismo flanco (como `Fetch`, que ya hace dos a la vez).
    - **RETI es una instrucción, no un estado (06/12).** Tipo 2 con un código nuevo; se
      ejecuta como un caso más de `Execute` (PC ← sombra, ALU recupera, flag «en rutina»
      a 0). `Decode` la manda **directa a `Execute`** sin pasar por `Op_Fetch` (como
      `LD … .ACC` en el tipo 3): no lleva palabra de relleno, ahorra 5 palabras de ROM y
      un ciclo por RETI.
    - **Sombras de la ALU en el proceso `Registers` (06/12)**, que es el que tiene reloj;
      necesitan valor de reset. Dos operaciones nuevas en `alu_op` (guardar y recuperar).
    - **Tras el estado de entrada, la CPU va a Idle (06/12)** y desde ahí ejecuta el
      `JMP #RUTINA` del vector por el camino normal. No sirve ir a `Op_Fetch`: con
      PC = 0x002 la ROM entrega el código del `JMP` (la dirección está en 0x003) e
      INS_reg aún tiene la última instrucción del programa principal. En ese Idle no se
      vuelve a aceptar INT: el flag «en rutina» ya está a 1 y el de la DMA a 0.
    - **RETI = tipo 2, código `"000010"` (06/12)**, el siguiente libre tras `JMP_UNCOND`
      y `JMP_COND`.
    - **Dirección de retorno (06/12):** en Idle `PC_reg` ya apunta a la siguiente
      instrucción. Con `#MAIN JMP #MAIN`, el `Execute` del `JMP` acaba de cargar
      PC = `#MAIN` (0x004), así que la sombra siempre guarda 0x004 y RETI vuelve al
      bucle. En general guardaría la instrucción que quedaba por ejecutar.
    - **Estilo de las sombras en la ALU (06/12):** mismo patrón que el resto, con señales
      `res_` propias y valores por defecto en `Operaciones`; `Registers` solo copia.
    - **`DMA_RQ` frente a INT (06/12), no se sustituyen.** `DMA_RQ`/`DMA_ACK` es
      **arbitraje del bus**: la DMA pide la RAM para escribir un byte (3 veces por
      comando) y la CPU solo se aparta, sin cambiar de programa. INT/INT_Ack es un
      **aviso de evento**: «hay un comando completo» (1 vez por comando) y la CPU cambia
      de programa. Sin `DMA_RQ`, DMA y CPU conducirían la RAM a la vez (la rutina la usa
      mucho). Equivalen a HOLD/HLDA e INTR/INTA del 8086. El tercer par es
      `Send_comm`/`READY` (la CPU ordena a la DMA transmitir).
    - **Análisis de la coincidencia `DMA_RQ` + INT en Idle (06/12).** Si coinciden, el
      `DMA_RQ` es el **primer byte del comando siguiente** (los 3 del actual ya se
      escribieron; `cnt` vuelve a 0, así que va a `RCBUF0`). `RCBUF0`–`RCBUF2` guardan
      en ese momento justo el comando que levantó INT, que es el correcto. El riesgo es
      el contrario: que el byte nuevo **sobrescriba `RCBUF0` antes de que la rutina lo
      lea** y se mezcle la letra del comando nuevo con los parámetros del anterior. La
      prioridad **no lo evita**: con `DMA_RQ` primero se sobrescribe ya; con INT primero,
      se sobrescribe en el Idle siguiente (el del `JMP` del vector), antes del
      `LD .A, [RCBUF0]`. El problema de fondo es que hay un **único buffer** de
      recepción. En la práctica no ocurre: los bytes llegan cada 95,5 µs, la CPU acepta
      INT en ≤ 5 ciclos desde `#MAIN` y lee los 3 buffers en pocos µs; haría falta una
      INT pendiente durante ~95 µs. El sistema no se bloquea gracias a la comprobación
      de `Send_comm` en `RxBusReq` (interbloqueo corregido el 23/11).
    - **Prioridad en Idle (06/12): primero `DMA_RQ`, luego INT.** Una transferencia de la
      DMA dura pocos ciclos y no cambia de programa; retrasar la rutina esos ciclos no
      cuesta nada, mientras que hacer esperar a la DMA toda la rutina sí. Además mantiene
      el orden que ya tenía `Idle` (INT se añade como una rama más después de `DMA_RQ`).
      Es el criterio habitual: la DMA va por delante de las interrupciones.
    - **NINST se elimina (06/12).** Con INT/INT_Ack nadie lee 0x03, y la función de «no
      atender dos veces el mismo comando» la cumplen INT_Ack (borra el flag de la DMA) y
      el flag «en rutina» de la CPU. Ahorro: el ciclo extra de `RxWrite` con `cnt = 3` en
      la DMA (ya no escribe 0xFF) y en la rutina `LD .ACC, X00` + `WR NINST` =
      **4 palabras de ROM** (cada una lleva operando) y 10 ciclos por comando. El flag de
      INT pasa a activarse al escribir el **tercer byte**; hay que revisar `cnt` (rango y
      vuelta a 0) porque hoy depende del valor 3.
    - **`cnt` y el flag sin NINST (07/12).** `cnt` cuenta 0–2. El flag se activa con
      `PresentState = RxWrite` **y** `cnt = 2` (solo `cnt = 2` no basta: vale 2 también
      entre el segundo y el tercer byte). `cnt` vuelve a 0 en el flanco que cierra ese
      `RxWrite`, no «siempre que valga 2» fuera de `RxWrite` (como hace hoy con el 3), o
      el tercer byte acabaría en `RCBUF0`. `RxWrite` pasa siempre a `RcvDone`.
  - **DMA con INT hecha y verificada (07/12).** `tb_DMA_RX` adaptado: sin `NEW_INST`,
    `attend` hace de CPU (comprueba INT, da `INT_ACK` un ciclo, lee los buffers), un
    monitor comprueba en cada ciclo que INT solo sube tras escribir `RCBUF2` y solo baja
    tras `INT_ACK`, y un caso 8 nuevo deja INT pendiente mientras la DMA transmite `ER` y
    recibe `SA1` (no hay segundo flanco: cabe una pendiente). Resultado: 8 casos,
    **0 errores**, 5 flancos de INT. Contraprueba: con el contador de la primera versión
    (vuelta a 0 fuera de `RxWrite`) el TB falla (tercer byte en 0x00, INT perdida).
  - **ALU con contexto hecha y verificada (07/12).** `op_alubackup` / `op_alurestore` en
    `alu_op`; 8 registros sombra (A, B, ACC, IDX, Z, C, N, E) en `Registers` con señales
    `res_…_backup` y valor por defecto = la propia sombra (sin él, 8 latches y sombras a
    'U' tras el primer flanco). `tb_ALU` CASO 12: restaurar sin guardar da 0, guardar no
    cambia nada, recuperar devuelve exactamente el contexto (A y B vía SUB/OR), un segundo
    guardado sustituye al primero. **0 errores**; contraprueba sin valores por defecto:
    falla (ZCNE = UUUU, contención en el bus).
  - **CPU con interrupción y sistema completo verificados (07/12).** Estado `ISR_CALL`
    (sombra del PC, PC ← 0x02, `op_alubackup`, `INT_ACK`, `on_ISR` ← 1, vuelta a Idle);
    `Idle` mira `DMA_RQ` y después INT con `on_ISR = '0'`; RETI directo a `Execute`
    (PC ← sombra, `op_alurestore`, `on_ISR` ← 0). `tb_PICtop` añade un monitor de INT con
    nombres internos: `INT_ACK` de un ciclo y nunca anidado, vector 0x02 y sombra 0x04
    tras `INT_ACK`, vuelta a 0x04 en RETI, PC ≤ 0x06 fuera de la rutina, nadie escribe
    en 0x03. **29 comandos, 0 errores.** Fallos encontrados por el camino (para el oral):
    `else if` en lugar de `elsif`; `on_ISR` con dos drivers (combinacional y con reloj)
    → 'U' y la CPU nunca entra en la rutina; `INT_ACK` sin valor por defecto → se queda
    a '1' tras la primera interrupción, borra el flag de la DMA al ciclo siguiente y solo
    se atiende el primer comando. Misma lección que en la ALU: toda señal asignada en un
    proceso combinacional necesita valor por defecto.
    - No cubierto: una INT **durante** la rutina. Por la línea no puede ocurrir (~286 µs
      por comando) y XSim no admite `force` de VHDL-2008; haría falta un TB de CPU donde
      el TB haga de DMA.
  - **Trabajo de fondo: conversión a Fahrenheit (decidido el 07/12; hecho y verificado
    el 08/12).** El
    programa principal deja de ser `#MAIN JMP #MAIN`: convierte sin parar T_STAT (°C,
    BCD) a °F y lo escribe en un **registro nuevo, 0x32**. Así la interrupción tiene
    sentido: INT corta la conversión a medias, y la sombra del PC y el contexto de la ALU
    guardan por fin un estado útil.
    - **Displays:** un switch de la placa (`SW(13)`, entrada `Disp_F`) elige 0x31 (°C) o
      0x32 (°F) antes de los decodificadores de `ep_ram`. T_STAT sigue en Celsius, así
      que `ST`, `T` y el LED tricolor no cambian. 0x32 arranca en 0x75 (24 °C).
    - **ROM:** el programa ocupaba 215 de 256 palabras y la conversión necesita unas 70.
      Se amplía el **PC a 9 bits** (ROM de 512 palabras): `PC_reg`, su sombra y
      `TMP_reg` (destino del salto); los datos siguen siendo de 8 bits.
      `pic_asm.py` admite ya 512 palabras y saltos hasta 0x1FF, y da error con datos
      de más de 0xFF. El PROGRAM actual sigue saliendo idéntico.
      **Hecho y verificado (07/12):** en `CPU.vhd`, `PC_reg`, `PC_reg_backup` y `TMP_reg`
      son de 9 bits; `Op_Fetch` guarda `ROM_Data(8 downto 0)` (si solo se rellenara con
      un `'0'`, compilaría pero ningún salto pasaría de 0x0FF); el vector es
      `"000000010"`; `ROM_Addr <= "000" & PC_reg`. La ROM ya decodificaba los 12 bits.
      `tb_PICtop` con el PROGRAM de siempre: 29 comandos, 0 errores, 29 rutinas.
      Lección: xvhdl no ve el desajuste 8 → 9 bits en una asignación; sale en xelab.
    - **Registro 0x32 y `Disp_F`: hecho y verificado (07/12).** `T_FAH := X"32"` en
      `PIC_pkg`; `ep_ram` pone 0x32 a 0x75 en el reset y elige la **dirección** que leen
      los decodificadores (`Temp_Display <= T_STAT when Disp_F = '0' else T_FAH`), en
      vez de multiplexar el byte: como solo hay dos valores, la síntesis lo reduce a un
      2:1. `Temp_stat` (LED) sigue leyendo 0x31. `Disp_F` baja por `RAM` → `PICtop` →
      `Nexys_PICtop` (`SW(13)`, pin U12, ya en el XDC). `tb_PICtop`: con `Disp_F = '1'`
      los displays muestran 75 tras el reset y el LED sigue en 0x24; 0 errores.
      `tb_DMA_RX`, `tb_ALU` y `tb_Nexys_PICtop_timing` a 0 errores.
      Pendiente aparte: `tb_Terna` se quedó en el protocolo NINST (espera `FF` en 0x03)
      desde que la DMA pasó a INT; hay que migrarlo como `tb_DMA_RX` (su caso propio es
      el 8, el interbloqueo CPU↔DMA).
    - **Algoritmo** (la ALU no multiplica ni divide, y 9·29 = 261 no cabe en 8 bits):
      BCD → binario sin bucle (C = T − 6h); F = 2C + 32 − ⌊(C+2)/5⌋ (1,8 = 2 − 1/5,
      redondeado, división por restas sucesivas); binario → BCD restando 10. Valores:
      0→32, 13→55, 24→75, 29→84.
    - **Variables propias en la RAM general** (no TMP = 0x41, que usa la rutina): la
      interrupción salva los registros de la ALU y el PC, **no la RAM**.
    - Carrera benigna: si `T` cambia T_STAT a mitad de vuelta, 0x32 tiene el valor
      viejo durante una vuelta y se corrige en la siguiente.
    - **`#MAIN` escrito (08/12), 0x004–0x070 (109 palabras; ROM 322 de 512).** Detalles
      para explicar:
      - **Copia de T_STAT al empezar la vuelta** (`TCOPIA`, 0x42) y todo el cálculo sale
        de ella. Si se leyera T_STAT dos veces, una `T` entre las dos lecturas mezclaría
        la decena de una temperatura con las unidades de otra. Con la copia, cada
        escritura en 0x32 es F de *una* temperatura: la nueva o la de antes.
      - **6h = 4h + 2h** con desplazamientos: `AND XF0` deja 16h; dos `SHIFTR` → 4h
        (guardado en `FACTOR`), uno más → 2h; se suman.
      - **División por restas sucesivas** (por 5 y luego por 10, mismo esquema):
        comparar **antes** de la primera resta (si no, con C+2 < 5 la resta da la vuelta:
        2 − 5 = 0xFD); `CMPL` + `JMPT #CONTx` + `JMP #DIVLOOPx`.
      - **No hay registro libre para el contador:** A y B los usa la resta, ACC lo
        machaca cada `SUB`, e INDEX solo se escribe (no se lee ni se incrementa). Resto y
        contador viven en la RAM general (`RESTO`, `COUNTER`) y se recargan cada vuelta.
        `COUNTER` se pone a 0 antes de cada división, y como vale 0 si no se resta nunca,
        la salida temprana salta directa a `#CONTx` sin caso especial.
      - Trampa probada y descartada: invertir el bucle (`CMPG` con 4 y saltar atrás)
        ahorra el `JMP`, pero deja B = 4 para la siguiente resta; recargar B cuesta lo
        mismo que el `JMP`, así que no se gana nada.
      - `#CONT2` en la salida temprana (F < 10) usaría un `RESTO` viejo, pero no puede
        ocurrir: F ≥ 32.
      - Mientras se escribía, un simulador de juguete en Python del bucle `#MAIN` sirvió
        para trazar los 30 valores sin pasar por XSim cada vez.
    - **Verificación en XSim (08/12), `tb_PICtop` ampliado:**
      - Monitor de interrupción adaptado: ahora `#MAIN` es largo, así que la sombra del
        PC tiene que caer dentro de `#MAIN` (0x004–0x070) y RETI tiene que devolver el
        PC exactamente a esa sombra (antes se comprobaba 0x004 fijo).
      - Monitor nuevo `p_fah_monitor`: cada escritura en 0x32 tiene que ser F(T_STAT) o
        F(T_STAT anterior), con una referencia **independiente** del algoritmo:
        round(1,8 C + 32) = ⌊(18C + 5)/10⌋ + 32.
      - Caso 7: con `Disp_F = '1'`, `T00`…`T29` y los displays tienen que llegar a °F.
      - Resultado: 59 comandos, 59 rutinas, 0 errores; 737 vueltas de `#MAIN`, 31 de
        ellas con la T anterior (la carrera benigna, una por `T` aprox.). Periodo máximo
        de la vuelta 151,8 µs (incluye una rutina con su `SEND`; sin interrupción la
        vuelta es mucho más corta).
      - Prueba de mutación: con `LD .B, X21` (+33 en vez de +32) el monitor da error en
        la primera escritura (0x76 en vez de 0x75). El TB sí detecta fallos.
      - Si cambia el `PROGRAM`, hay que actualizar `MAIN_START`/`MAIN_END` en el TB
        (salen de `pic_asm.py --list`).
    - **Probado en placa (08/12): funciona.** `SW(13)` cambia los displays entre °C y °F.
  - **Diseño cerrado (06/12); siguiente paso: escribir el VHDL** (`PIC_pkg`, `CPU`, `ALU`,
    `DMA`, lo hace el usuario) y, por parte de Claude, `RETI` en `pic_asm.py`, el
    `PROGRAM` nuevo (`JMP #MAIN` en 0x000, vector en 0x002, `#MAIN JMP #MAIN`, rutina con
    RETI) y un testbench del flujo completo.
- Pendientes de elegir (ver `MejorasPIC.pdf` y §11 del enunciado): paralelismo en la CPU,
  DMA con RX y TX simultáneas, otros formatos serie…

---

## Estado del proyecto Vivado (para no olvidarlo)
Limpieza del 23/11 (el `.xpr` solo contiene ya lo de la 2b):
- **sources_1** (top de síntesis `nexys_PICtop`): `PIC_pkg`, `ROM` y `PICtop` del repo
  (`LCSE_FPGA/PIC/`); ALU, CPU, DMA, RAM, `ep_ram` y `gp_ram` en `P2_ALU_CPU.srcs`; el
  RS232 de la P1 por referencia (`../../P1_RS232`, fuera del repo); `Nexys_PICtop.vhd`
  propio en `sources_1/new` (desde el 24/11). IPs `fifo` y `clk_wiz_0`, también de la P1.
- **constrs_1:** `Nexys_PICtop.xdc` propio en `constrs_1/new` (desde el 24/11).
- **sim_1** (top `tb_PICtop`, VHDL‑2008, `run -all`): `tb_PICtop`, `tb_Terna` y
  `tb_Nexys_PICtop_timing`. El `tb_nexys_PICtop` del profesor salió del proyecto el 24/11.
- Los originales del profesor (`Nexys_PICtop/`, `tb_Nexys_PICtop/`) se quedan intactos en
  el repo como referencia.
- Quitados del proyecto, aunque siguen en disco: los dos `RS232_test`, el TB del profesor
  (`PICtop_tb`), `tb_DMA_RX` (sustituido por `tb_Terna`), `tb_Nexys_PICtop2`, PICtop2,
  `Nexys_PICtop2` y el wcfg.
- Comprobado tras la limpieza: elaboración RTL de `nexys_PICtop` sin errores, y
  `tb_PICtop` superado con los scripts del proyecto.
- Ficheros del profesor para la placa (`Nexys_PICtop/`, `tb_Nexys_PICtop/`), a revisar
  en la próxima etapa:
  - `Nexys_PICtop.vhd` conecta el PIC al **lazo JA1–JA2** (TX→RX), no al USB‑UART. Con
    el lazo, el PIC recibe sus propias respuestas como comandos. Para hablar con el PC
    hay que usar `UART_TXD_IN` (C4) y `UART_RXD_OUT` (D4), y añadirlos al XDC.
  - `clk_wiz` con `locked => open`: el reset del PIC no espera a que enganche el reloj.
  - `tb_nexys_PICtop.vhd` **no compila tal cual**: usa `reset2` y `switches` sin
    declararlos, y `Transmit` sin `use work.RS232_test.all`. Además, ese `Transmit` es
    8N1. Para la simulación con retardos se adaptará `tb_PICtop` (con un genérico que
    desactive los nombres externos, que no existen en un netlist).

## Próxima sesión
1. ~~El usuario corrige el interbloqueo en `DMA.vhd`~~ y ~~Claude escribe `tb_Terna`~~
   (hecho el 23/11).
2. ~~Claude escribe `tb_PICtop`~~ (hecho el 23/11; destapó el fallo de `gp_ram`, ya
   corregido).
3. ~~Top de placa `Nexys_PICtop` y su XDC (los escribe el usuario)~~ (hecho el 24/11,
   con `tb_Nexys_PICtop_timing` superado).
4. Limpieza del proyecto (quitar `tb_DMA_RX`, los `tb_PICtop` antiguos, el `RS232_test`
   duplicado y lo de PICtop2), síntesis, implementación y bitstream.
5. ~~Simulación post‑PAR con `tb_Nexys_PICtop_timing`~~ (hecha el 10/12, 0 errores).
   Falta la prueba en placa completa con un terminal a 115200 8E1 (`PRUEBAS_PLACA.md`).
6. Interrupción DMA → CPU (análisis del 03/12 en 2.4). Seguir por el software: qué
   líneas de `PIC/PROGRAM` desaparecen, qué queda en el programa principal, dónde
   empieza y acaba la rutina, qué sustituye a `JMP #INIT` y si NINST sigue haciendo
   falta. Después, la secuencia de estados de la CPU desde INT hasta la rutina.
