from balls import Ball
from OpenGL.GL import *
from OpenGL.GLU import *
import numpy as np
import math
import random
import time
from collections import deque
from PyQt6.QtWidgets import QLabel, QMessageBox
from PyQt6.QtOpenGLWidgets import QOpenGLWidget
from PyQt6.QtCore import Qt

DT = 1 / 60
POS_X_MAX, POS_X_MIN = 6, 1
POS_Y_MAX, POS_Y_MIN = 6, 1
VEL_X_MAX, VEL_X_MIN = 3, -3
VEL_Y_MAX, VEL_Y_MIN = 3, -3
PIXELS_PER_METER = 100
PIXEL_WIDTH, PIXEL_HEIGHT = 700, 700
WORLD_WIDTH = PIXEL_WIDTH / PIXELS_PER_METER
WORLD_HEIGHT = PIXEL_HEIGHT / PIXELS_PER_METER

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
    def screen_to_world_clamped(self, pos, b):
        x_world = pos.x() / PIXELS_PER_METER
        y_world = (self.height() - pos.y()) / PIXELS_PER_METER

        target_x = x_world + self.drag_offset[0]
        target_y = y_world + self.drag_offset[1]

        # clamp so that the ball's edge stays inside the sim bounds
        target_x = max(b.radius, min(WORLD_WIDTH - b.radius, target_x))
        target_y = max(b.radius, min(WORLD_HEIGHT - b.radius, target_y))

        return target_x, target_y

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

        x, y = self.screen_to_world_clamped(event.position(), self.dragged_ball)
        self.dragged_ball.position[0] = x
        self.dragged_ball.position[1] = y
        self.mouse_history.append((x, y, time.perf_counter()))

    def mouseReleaseEvent(self, event):
        if self.dragged_ball is None:
            return

        x, y = self.screen_to_world_clamped(event.position(), self.dragged_ball)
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
