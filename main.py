from sim import OpenGLWidget
from energy_bar import EnergyBar
import sys
from PyQt6.QtWidgets import (QFrame, QMainWindow, QWidget, QApplication, 
                             QLabel, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLineEdit, QMessageBox)
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt, QTimer

# simulates bouncing circles in Python using PyOpenGL

PIXELS_PER_METER = 100
PIXEL_WIDTH, PIXEL_HEIGHT = 700, 700
PE_COLOR, KE_COLOR = "#007acc", "#ff8800"
           
class MainWindow(QMainWindow):
    # all the widgets and UI tools are named here
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Bouncing Balls")

        self.central = QWidget()
        self.setCentralWidget(self.central)

        self.timer = QTimer()

        self.title = QLabel("Bouncing Balls", self)
        palette = self.title.palette()
        self.text_color = palette.color(palette.ColorRole.WindowText).name()

        self.reset_button = QPushButton("Reset", self)
        self.pause_button = QPushButton("Pause", self)
        self.pause_button.setCheckable(True)
        self.add_ball_button = QPushButton("Add Ball", self)
        self.remove_ball_button = QPushButton("Remove Ball", self)

        self.gravity_label = QLabel("Gravity (m/s²): ", self)
        self.gravity_text = QLineEdit(self)
        self.gravity_text.setText("9.810")

        self.elasticity_label = QLabel("Elasticity (N/m²): ", self)
        self.elasticity_text = QLineEdit(self)
        self.elasticity_text.setText("0.950")

        self.damping_label = QLabel("Damping (per second): ", self)
        self.damping_text = QLineEdit(self)
        self.damping_text.setText("0.100")

        self.pe_label = QLabel("Potential Energy (N*m): ", self)
        self.ke_label = QLabel("Kinetic Energy (N*m): ", self)

        self.pe_color = QLabel()
        self.pe_color.setStyleSheet(f"""
            background-color: {PE_COLOR};
            border: 2px solid {self.text_color};
            max-width: 20;
            max-height: 20;
        """)

        self.ke_color = QLabel()
        self.ke_color.setStyleSheet(f"""
            background-color: {KE_COLOR};
            border: 2px solid {self.text_color};
            max-width: 20;
            max-height: 20;
        """)

        self.energy_bar = EnergyBar(self.text_color)

        self.opengl = OpenGLWidget(self.timer, self.pause_button)
        self.frame = QFrame()

        self.UIinit()

    # changes displayed gravity text
    def change_gravity(self):
        try:
            value = float(self.gravity_text.text())
            if value < 0:
                msg = QMessageBox(self)
                msg.setText(f"Gravity cannot be less than 0")
                msg.setStandardButtons(QMessageBox.StandardButton.Ok)
                msg.exec()
                self.gravity_text.setText("9.810")
                return
            self.opengl.gravity = -value
        except ValueError:
            msg = QMessageBox(self)
            msg.setText(f"Not a number: {self.gravity_text.text()}")
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg.exec()
            self.gravity_text.setText("9.810")

    # changes displayed elasticity text
    def change_elasticity(self):
        try:
            value = float(self.elasticity_text.text())
            if value < 0 or value > 1:
                msg = QMessageBox(self)
                msg.setText(f"Elasticity can only be between 0 and 1")
                msg.setStandardButtons(QMessageBox.StandardButton.Ok)
                msg.exec()
                self.elasticity_text.setText("0.950")
                return
            self.opengl.elasticity = value
        except ValueError:
            msg = QMessageBox(self)
            msg.setText(f"Not a number: {self.elasticity_text.text()}")
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg.exec()
            self.elasticity_text.setText("0.950")

    # changes displayed damping text
    def change_damping(self):
        try:
            value = float(self.damping_text.text())
            if value < 0 or value > 1:
                msg = QMessageBox(self)
                msg.setText(f"Damping can only be between 0 and 1")
                msg.setStandardButtons(QMessageBox.StandardButton.Ok)
                msg.exec()
                self.damping_text.setText("0.100")
                return
            self.opengl.damping = value
        except ValueError:
            msg = QMessageBox(self)
            msg.setText(f"Not a number: {self.damping_text.text()}")
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg.exec()
            self.damping_text.setText("0.100")

    # updates pe and ke text
    def update_energy_display(self):
        pe = self.opengl.get_total_potential_e()
        ke = self.opengl.get_total_kinetic_e()
        self.energy_bar.set_energy(pe, ke)

    # functions for every UI tool is defined here
    def UIinit(self):
        
        self.frame.setFrameShape(QFrame.Shape.Box)
        self.frame.setFixedSize(PIXEL_WIDTH, PIXEL_HEIGHT)
        self.frame_layout = QVBoxLayout(self.frame)
        self.frame_layout.setContentsMargins(0, 0, 0, 0)
        self.frame_layout.addWidget(self.opengl)
       
        self.title.setFont(QFont("Arial", 40))
        self.title.setWordWrap(True)
        
        self.reset_button.clicked.connect(self.opengl.reset)
        self.pause_button.clicked.connect(self.opengl.toggle_pause)
        self.add_ball_button.clicked.connect(self.opengl.add_ball)
        self.remove_ball_button.clicked.connect(self.opengl.remove_ball)

        self.gravity_text.editingFinished.connect(self.change_gravity)
        self.elasticity_text.editingFinished.connect(self.change_elasticity)
        self.damping_text.editingFinished.connect(self.change_damping)

        self.title.setStyleSheet(f"""color: {self.text_color};
                            font-style: italic;""")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.frame.setStyleSheet(f"""
            border: 5px solid {self.text_color};
            border-radius: 8px;
        """)

        vbox = QVBoxLayout()
        hbox = QHBoxLayout()
        vbox_buttons = QVBoxLayout()
       
        pair_g = QHBoxLayout()
        pair_g.addWidget(self.gravity_label)
        pair_g.addWidget(self.gravity_text)

        pair_e = QHBoxLayout()
        pair_e.addWidget(self.elasticity_label)
        pair_e.addWidget(self.elasticity_text)

        pair_d = QHBoxLayout()
        pair_d.addWidget(self.damping_label)
        pair_d.addWidget(self.damping_text)

        pair_pe = QHBoxLayout()
        pair_pe.addWidget(self.pe_color)
        pair_pe.addWidget(self.pe_label)
        pair_pe.addWidget(self.opengl.potential_e_label)

        pair_ke = QHBoxLayout()
        pair_ke.addWidget(self.ke_color)
        pair_ke.addWidget(self.ke_label)
        pair_ke.addWidget(self.opengl.kinetic_e_label)

        vbox_buttons.addWidget(self.reset_button)
        vbox_buttons.addWidget(self.pause_button)
        vbox_buttons.addWidget(self.add_ball_button)
        vbox_buttons.addWidget(self.remove_ball_button)
        vbox_buttons.addLayout(pair_g)
        vbox_buttons.addLayout(pair_e)
        vbox_buttons.addLayout(pair_d)

        vbox_buttons.addWidget(self.energy_bar)
        self.timer.timeout.connect(self.update_energy_display)
        
        vbox_buttons.addLayout(pair_pe)
        vbox_buttons.addLayout(pair_ke)

        hbox.addWidget(self.frame)
        hbox.addLayout(vbox_buttons)
        
        # vbox.setAlignment(Qt.AlignmentFlag.AlignCenter)

        vbox.addWidget(self.title)
        vbox.addLayout(hbox)
        
        self.central.setLayout(vbox)

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
