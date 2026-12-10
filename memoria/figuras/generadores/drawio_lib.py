"""Mini-biblioteca para generar diagramas draw.io con coordenadas fijas."""
from xml.sax.saxutils import escape

FONT = "fontFamily=Arial;"
RED = "#C00000"
BLACK = "#000000"


def red(s):
    """Fragmento de texto HTML en rojo (para las mejoras)."""
    return f"<font color='{RED}'>{s}</font>"


class Diagram:
    def __init__(self, name="Pagina-1"):
        self.cells = []
        self.n = 2
        self.name = name

    def _id(self):
        self.n += 1
        return f"c{self.n}"

    def vertex(self, x, y, w, h, value="", style=""):
        cid = self._id()
        self.cells.append(
            f'<mxCell id="{cid}" value="{escape(value, {chr(34): "&quot;"})}" '
            f'style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return cid

    def box(self, x, y, w, h, value="", fill="#FFFFFF", color=BLACK, dashed=False, sw=2,
            size=18, extra=""):
        st = (f"rounded=0;whiteSpace=wrap;html=1;{FONT}fillColor={fill};"
              f"strokeColor={color};strokeWidth={sw};verticalAlign=top;fontSize={size};")
        if dashed:
            st += "dashed=1;dashPattern=6 3;"
        return self.vertex(x, y, w, h, value, st + extra)

    def state(self, x, y, w, h, value, color=BLACK, dashed=False, size=15, extra=""):
        """Estado de una FSM: rectángulo redondeado con nombre y acciones."""
        st = (f"rounded=1;arcSize=22;whiteSpace=wrap;html=1;{FONT}fillColor=#FFFFFF;"
              f"strokeColor={color};strokeWidth=2;fontSize={size};verticalAlign=middle;")
        if dashed:
            st += "dashed=1;dashPattern=6 3;"
        return self.vertex(x, y, w, h, value, st + extra)

    def text(self, x, y, w, h, value, size=16, align="center", valign="middle",
             bold=False, italic=False, color=BLACK, extra=""):
        fs = (1 if bold else 0) + (2 if italic else 0)
        return self.vertex(x, y, w, h, value,
                           f"text;html=1;{FONT}fontSize={size};align={align};"
                           f"verticalAlign={valign};fontStyle={fs};whiteSpace=wrap;"
                           f"fontColor={color};spacing=0;spacingLeft=0;spacingRight=0;{extra}")

    def dot(self, x, y, r=4, color=BLACK):
        return self.vertex(x - r, y - r, 2 * r, 2 * r, "",
                           f"ellipse;html=1;fillColor={color};strokeColor={color};")

    def mux(self, x, y, w, h, size=18, horizontal=False, color=BLACK, dashed=False):
        """Multiplexor. Vertical: entradas arriba, salida abajo.
        horizontal=True: entradas a la izquierda, salida a la derecha."""
        st = (f"shape=trapezoid;perimeter=trapezoidPerimeter;whiteSpace=wrap;html=1;"
              f"fixedSize=1;size={size};strokeWidth=2;fillColor=#FFFFFF;strokeColor={color};")
        st += "direction=south;" if horizontal else "flipV=1;"
        if dashed:
            st += "dashed=1;dashPattern=6 3;"
        return self.vertex(x, y, w, h, "", st)

    def wire(self, pts, end="block", start="none", bus=False, dashed=False, jump=False,
             color=BLACK, sw=None, extra=""):
        cid = self._id()
        sw = sw or (3 if bus else 1.5)
        st = (f"html=1;rounded=0;endArrow={end};endFill=1;startArrow={start};startFill=1;"
              f"strokeWidth={sw};strokeColor={color};endSize=7;startSize=7;")
        if dashed:
            st += "dashed=1;dashPattern=6 3;"
        if jump:
            st += "jumpStyle=arc;jumpSize=12;"
        st += extra
        (sx, sy), (tx, ty) = pts[0], pts[-1]
        mids = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts[1:-1])
        arr = f'<Array as="points">{mids}</Array>' if mids else ""
        self.cells.append(
            f'<mxCell id="{cid}" style="{st}" edge="1" parent="1">'
            f'<mxGeometry relative="1" as="geometry">'
            f'<mxPoint x="{sx}" y="{sy}" as="sourcePoint"/>'
            f'<mxPoint x="{tx}" y="{ty}" as="targetPoint"/>{arr}</mxGeometry></mxCell>')
        return cid

    def save(self, path, pw=1100, ph=850):
        body = "".join(self.cells)
        xml = (f'<mxfile host="drawio"><diagram name="{self.name}" id="d1">'
               f'<mxGraphModel dx="0" dy="0" grid="1" gridSize="5" guides="1" tooltips="1" '
               f'connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{pw}" '
               f'pageHeight="{ph}" math="0" shadow="0"><root><mxCell id="0"/>'
               f'<mxCell id="1" parent="0"/>{body}</root></mxGraphModel></diagram></mxfile>')
        with open(path, "w", encoding="utf-8") as f:
            f.write(xml)
