from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import numpy as np
import math
import random
import sys
import time
from collections import deque
from PyQt6.QtWidgets import (QFrame, QMainWindow, QWidget, QApplication, 
                             QLabel, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLineEdit, QMessageBox)
from PyQt6.QtOpenGLWidgets import QOpenGLWidget
from PyQt6.QtGui import QFont, QPainter, QColor
from PyQt6.QtCore import Qt, QTimer

# simulate bouncing circles in Python using PyOpenGL

# global variables
RES = 100
DT = 1 / 60
POS_X_MAX, POS_X_MIN = 6, 1
POS_Y_MAX, POS_Y_MIN = 6, 1
VEL_X_MAX, VEL_X_MIN = 3, -3
VEL_Y_MAX, VEL_Y_MIN = 3, -3
PIXELS_PER_METER = 100
PIXEL_WIDTH, PIXEL_HEIGHT = 700, 700
WORLD_WIDTH = PIXEL_WIDTH / PIXELS_PER_METER
WORLD_HEIGHT = PIXEL_HEIGHT / PIXELS_PER_METER
PE_COLOR, KE_COLOR = "#007acc", "#ff8800"

class Ball:
    def __init__(self, position, velocity, mass = 5, radius = 0.15, color = [0.5, 0.5, 0.5]):
        self.position = position
        self.velocity = velocity
        self.mass = mass
        self.radius = radius
        self.color = color
        self.wall_force = 0.0

    # updates velocity
    def accelerate(self, vx, vy, dt):
        self.velocity[0] += vx * dt
        self.velocity[1] += vy * dt

    # handles balls hitting the wall
    def wall_hit(self, axis, dt):
        old_v = self.velocity[axis]
        self.velocity[axis] *= -0.95
        impulse = self.mass * (self.velocity[axis] - old_v)
        self.wall_force = abs(impulse / dt)

    def updatePos(self, dt):
        self.position[0] += self.velocity[0] * dt
        self.position[1] += self.velocity[1] * dt

        self.wall_force = 0.0

        # makes a bouncy ball
        if self.position[0] - self.radius < 0:
            self.position[0] = self.radius
            self.wall_hit(0, dt)

        if self.position[0] + self.radius > WORLD_WIDTH:
            self.position[0] = WORLD_WIDTH - self.radius
            self.wall_hit(0, dt)

        if self.position[1] - self.radius < 0:
            self.position[1] = self.radius
            self.wall_hit(1, dt)

        if self.position[1] + self.radius > WORLD_HEIGHT:
            self.position[1] = WORLD_HEIGHT - self.radius
            self.wall_hit(1, dt)

    # applies damping to balls' velocity
    def apply_damping(self, damping, dt):
        factor = math.exp(-damping * dt)
        self.velocity[0] *= factor
        self.velocity[1] *= factor

    # draws a ball
    def draw_ball(self):
        glColor3f(self.color[0], self.color[1], self.color[2])

        x = self.position[0] * PIXELS_PER_METER
        y= self.position[1] * PIXELS_PER_METER
        r = self.radius * PIXELS_PER_METER

        glBegin(GL_TRIANGLE_FAN)
        glVertex2d(x, y)

        for i in range(RES + 1):
            angle = 2.0 * math.pi *  i / RES 
            screen_x = x + math.cos(angle) * r
            screen_y = y + math.sin(angle) * r
            glVertex2d(screen_x, screen_y)

        glEnd()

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

class OpenGLWidget(QOpenGLWidget):
    def __init__(self, timer, pause_button):
        super().__init__()

        self.balls = [
            Ball([2.0, 5.0], [2.0, 0.0], radius=0.25, color=[0, 1, 1]),
            Ball([5.0, 6.0], [-1.5, 0.0], radius=0.25, color=[1, 1, 0]),
            Ball([3.0, 3.0], [0.0, 0.0], radius=0.25, color=[1, 0, 1]),
            Ball([4.0, 4.0], [2.0, 0.0], radius=0.25, color=[0, 0.5, 0.5]),
            Ball([6.0, 6.0], [-1.5, 0.0], radius=0.25, color=[0.5, 0.5, 0]),
            Ball([1.0, 1.0], [0.0, 0.0], radius=0.25, color=[0.5, 0, 0.5])
        ]

        self.gravity = -9.81
        self.elasticity = 0.950
        self.damping = 0.100
        self.pe = 0
        self.ke = 0
        self.timer = timer
        self.pause_button = pause_button

        self.potential_e_label = QLabel("0.000", self)
        self.kinetic_e_label = QLabel("0.000", self)

        self.dragged_ball = None
        self.drag_offset = [0.0, 0.0]
        self.mouse_history = deque(maxlen=5) # (x, y, timestamp)
        self.setMouseTracking(False)
        
        self.timer.timeout.connect(self.update_sim)
        self.timer.start(16)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def initializeGL(self):

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()

        gluOrtho2D(0, PIXEL_WIDTH, 0, PIXEL_HEIGHT)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        glClearColor(0, 0, 0, 1)

    # draws the balls
    def paintGL(self):
        glClear(GL_COLOR_BUFFER_BIT)
        for c in self.balls:
            c.draw_ball()

    def get_total_potential_e(self):
        total = 0
        for c in self.balls:
            total += c.mass * self.gravity * c.position[1]
        return abs(total)

    def get_total_kinetic_e(self):
        total = 0
        for c in self.balls:
            total += 0.5 * c.mass * (c.velocity[0]**2 + c.velocity[1]**2)
        return total

    # checks if two balls are colliding
    def is_colliding(self, b1, b2):
        dx = b2.position[0] - b1.position[0]
        dy = b2.position[1] - b1.position[1]

        distance_sq = dx * dx + dy * dy
        radius = b1.radius + b2.radius

        return distance_sq <= radius * radius

    # separates two balls that are intersecting with each other
    def separate(self, b1, b2):
        dx = b2.position[0] - b1.position[0]
        dy = b2.position[1] - b1.position[1]

        distance =  math.sqrt(dx * dx + dy * dy)

        # avoid a division by zero error
        if distance == 0:
            return
        
        # if radiuses are larger than distance, then there is overlap
        overlap = b1.radius + b2.radius - distance
        
        # direction to push the circles
        nx = dx / distance
        ny = dy / distance

        inv_mass_c1 = 1 / b1.mass
        inv_mass_c2 = 1 / b2.mass
        total_inverse_mass = inv_mass_c1 + inv_mass_c2

        # c1 will move backwards along collision normal
        b1.position[0] -= nx * overlap * (inv_mass_c1 / total_inverse_mass)
        b1.position[1] -= ny * overlap * (inv_mass_c1 / total_inverse_mass)

        # c2 will move forwards
        b2.position[0] += nx * overlap / (inv_mass_c2 / total_inverse_mass)
        b2.position[1] += ny * overlap / (inv_mass_c2 / total_inverse_mass)

    # handles two balls colliding
    def resolve_collision(self, b1, b2):
        # unit normal
        normal = np.subtract(b2.position, b1.position)
        distance = np.linalg.norm(normal)
        
        # inside each other
        if distance == 0:
            return
        
        normal /= distance
        
        rel_vel = np.subtract(b2.velocity, b1.velocity)
        
        vel_along_normal = np.dot(rel_vel, normal)

        # if already moving apart
        if vel_along_normal > 0:
            return

        # impulse magnitude
        impulse = -(self.elasticity + 1) * vel_along_normal
        impulse /= (1 / b1.mass) + (1 / b2.mass)

        impulse_vec = impulse * normal
        
        b1.velocity -= np.divide(impulse_vec, b1.mass)
        b2.velocity += np.divide(impulse_vec, b2.mass)

    # only for mousePressEvent
    def screen_init(self, pos):
        x_world = pos.x() / PIXELS_PER_METER
        y_world = (self.height() - pos.y()) / PIXELS_PER_METER
        return x_world, y_world

    # makes sure circle does not go past border  
    def screen_to_world(self, pos, b):
        x_world = pos.x() / PIXELS_PER_METER
        y_world = (self.height() - pos.y()) / PIXELS_PER_METER
        if x_world - b.radius >= WORLD_WIDTH:
            x_world = WORLD_WIDTH
        if x_world - b.radius < 0:
            x_world = 0
        if y_world - b.radius >= WORLD_HEIGHT:
            y_world = WORLD_HEIGHT
        if y_world - b.radius < 0:
            y_world = 0
        return x_world, y_world

    # balls can be clicked on and moved around
    def mousePressEvent(self, event):
        x, y = self.screen_init(event.position())

        for b in reversed(self.balls):
            dx = x - b.position[0]
            dy = y - b.position[1]

            if dx**2 + dy**2 <= b.radius**2:
                self.dragged_ball = b
                self.drag_offset = [b.position[0] - x, b.position[1] - y]
                self.mouse_history.clear()
                self.mouse_history.append((x, y, time.perf_counter()))
                b.velocity[0] = 0.0
                b.velocity[1] = 0.0
                break

    def mouseMoveEvent(self, event):
        if self.dragged_ball is None:
            return

        x, y = self.screen_to_world(event.position(), self.dragged_ball)
        self.dragged_ball.position[0] = x + self.drag_offset[0]
        self.dragged_ball.position[1] = y + self.drag_offset[1]
        self.mouse_history.append((x, y, time.perf_counter()))

    def mouseReleaseEvent(self, event):
        if self.dragged_ball is None:
            return

        x, y = self.screen_to_world(event.position(), self.dragged_ball)
        self.mouse_history.append((x, y, time.perf_counter()))

        if len(self.mouse_history) >= 2:
            x0, y0, t0 = self.mouse_history[0]
            x1, y1, t1 = self.mouse_history[-1]
            dt = t1 - t0
            if dt > 1e-4:
                vx = (x1 - x0) / dt
                vy = (y1 - y0) / dt
                self.dragged_ball.velocity[0] = vx
                self.dragged_ball.velocity[1] = vy

        self.dragged_ball = None
        self.mouse_history.clear()
    
    # updates the balls' positions, velocities, and checks if they are colliding
    def update_sim(self):
        for b in self.balls:
            if b is self.dragged_ball:
                continue
            b.accelerate(0.0, self.gravity, DT)
            b.apply_damping(self.damping, DT)
            b.updatePos(DT)

        self.potential_e_label.setText(f"{self.get_total_potential_e():.3f}")
        self.kinetic_e_label.setText(f"{self.get_total_kinetic_e():.3f}")

        for i in range(len(self.balls)):
            for j in range(i + 1, len(self.balls)):
                b1 = self.balls[i]
                b2 = self.balls[j]
                if self.is_colliding(b1, b2):
                    self.separate(b1, b2)
                    self.resolve_collision(b1, b2)

        self.update()

    # adds another ball
    def add_ball(self):
        self.balls.append(Ball(
            position=[random.uniform(POS_X_MIN, POS_X_MAX), random.uniform(POS_Y_MIN, POS_Y_MAX)],
            velocity=[random.uniform(VEL_X_MIN, VEL_X_MAX), random.uniform(VEL_Y_MIN, VEL_Y_MAX)], 
            radius=random.uniform(0.1, 0.5),
            mass=random.uniform(0.1, 10),
            color=[random.uniform(0, 1), random.uniform(0, 1), random.uniform(0, 1)]))

    # removes the most recently added ball
    def remove_ball(self):
        if len(self.balls) > 1:
            self.balls.pop(len(self.balls) - 1)
        else:
            msg = QMessageBox(self)
            msg.setText(f"Simulation needs at least one ball")
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg.setStyleSheet("""
                QMessageBox {
                    border: None;
                    background-color: #2b2b2b;
                }
                QLabel {
                    border: None;
                    color: #ffffff;
                    font-size: 14px;
                    font-family: Arial;
                }
                QPushButton {
                    border: 5px solid #007acc;       
                    background-color: #007acc;
                    color: white;
                    border-radius: 4px;
                    padding: 6px 15px;
                    font-size: 13px;
                }
                QPushButton:hover {
                    background-color: #0098ff;
                }
            """)
            msg.exec()

    # if the pause button is clicked, stop the simulation
    def toggle_pause(self):
        
        if self.pause_button.isChecked():
            self.timer.stop()
            self.is_paused = self.pause_button.isChecked()
            self.pause_button.setText("Resume")
        else:
            self.timer.start(16)
            self.pause_button.setText("Pause")

    # resets all the balls' positions and velocities
    def reset(self):
        for c in self.balls:
            c.position = [random.uniform(POS_X_MIN, POS_X_MAX), random.uniform(POS_Y_MIN, POS_Y_MAX)]
            c.velocity = [random.uniform(VEL_X_MIN, VEL_X_MAX), random.uniform(VEL_Y_MIN, VEL_Y_MAX)]
            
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
                self.gravity_text.setText("1.000")
                return
            self.opengl.gravity = -value
        except ValueError:
            msg = QMessageBox(self)
            msg.setText(f"Not a number: {self.gravity_text.text()}")
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg.exec()
            self.gravity_text.setText("1.000")

    # changes displayed elasticity text
    def change_elasticity(self):
        try:
            value = float(self.elasticity_text.text())
            if value < 0 or value > 1:
                msg = QMessageBox(self)
                msg.setText(f"Elasticity can only be between 0 and 1")
                msg.setStandardButtons(QMessageBox.StandardButton.Ok)
                msg.exec()
                self.elasticity_text.setText("1.000")
                return
            self.opengl.elasticity = value
        except ValueError:
            msg = QMessageBox(self)
            msg.setText(f"Not a number: {self.elasticity_text.text()}")
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg.exec()
            self.elasticity_text.setText("1.000")

    # changes displayed damping text
    def change_damping(self):
        try:
            value = float(self.damping_text.text())
            if value < 0 or value > 1:
                msg = QMessageBox(self)
                msg.setText(f"Damping can only be between 0 and 1")
                msg.setStandardButtons(QMessageBox.StandardButton.Ok)
                msg.exec()
                self.damping_text.setText("1.000")
                return
            self.opengl.damping = value
        except ValueError:
            msg = QMessageBox(self)
            msg.setText(f"Not a number: {self.damping_text.text()}")
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg.exec()
            self.damping_text.setText("1.000")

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
