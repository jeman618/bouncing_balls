from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QColor

PE_COLOR, KE_COLOR = "#007acc", "#ff8800"

# a custom bar comparing ke and pe
class EnergyBar(QWidget):
    def __init__(self, color):
        super().__init__()
        self.setFixedHeight(30)
        self.pe = 0.0
        self.ke = 0.0
        self.color = color

    def set_energy(self, pe, ke):
        self.pe = max(pe, 0.0)
        self.ke = max(ke, 0.0)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        total = self.pe + self.ke
        width = self.width()
        height = self.height()

        painter.fillRect(0, 0, width, height, QColor(self.color))

        if total > 0:
            pe_width = int(width * (self.pe / total))
            ke_width = width - pe_width

            # potential energy
            painter.fillRect(0, 0, pe_width, height, QColor(PE_COLOR))
            # kinetic energy
            painter.fillRect(pe_width, 0, ke_width, height, QColor(KE_COLOR))

        painter.setPen(QColor("#ffffff"))
        painter.drawRect(0, 0, width - 1, height - 1)
