from OpenGL.GL import *
import math

RES = 100
PIXELS_PER_METER = 100
PIXEL_WIDTH, PIXEL_HEIGHT = 700, 700
WORLD_WIDTH = PIXEL_WIDTH / PIXELS_PER_METER
WORLD_HEIGHT = PIXEL_HEIGHT / PIXELS_PER_METER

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
        