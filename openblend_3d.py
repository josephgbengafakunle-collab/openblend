#!/usr/bin/env python3
# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""OpenBlend 3D - lightweight OpenGL viewport, the foundation of a 3D app."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pygame
from OpenGL.GL import (
    GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST, GL_LINES, GL_QUADS,
    GL_RGB, GL_UNSIGNED_BYTE, glBegin, glClear, glClearColor, glColor3f, glEnable,
    glEnd, glLoadIdentity, glMatrixMode, glPopMatrix, glPushMatrix, glReadPixels,
    glRotatef, glScalef, glTranslatef, glVertex3f, GL_PROJECTION, GL_MODELVIEW,
)
from OpenGL.GLU import gluLookAt, gluPerspective, gluProject

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
ICON = ROOT / "assets" / "openblend_icon.png"
RENDER_DIR = ROOT / "output" / "render"
SCENE_FILE = ROOT / "output" / "scene.json"

BACKGROUND = (0.05, 0.06, 0.08)
GRID = (0.18, 0.20, 0.24)
AXIS_X = (0.75, 0.22, 0.22)
AXIS_Y = (0.25, 0.65, 0.30)
AXIS_Z = (0.25, 0.40, 0.80)
ACCENT = (1.0, 0.48, 0.09)
FACE = (0.42, 0.46, 0.52)

VERTEX = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
          (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
FACES = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4),
         (2, 3, 7, 6), (0, 3, 7, 4), (1, 2, 6, 5)]
EDGES = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6),
         (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]


class Camera:
    def __init__(self) -> None:
        self.azimuth = 35.0
        self.elevation = 25.0
        self.distance = 9.0
        self.target = [0.0, 0.5, 0.0]

    def apply(self, width: int, height: int) -> tuple[float, float, float]:
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(55, max(1, width) / max(1, height), 0.1, 500)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        azimuth = math.radians(self.azimuth)
        elevation = math.radians(self.elevation)
        eye = (
            self.target[0] + self.distance * math.cos(elevation) * math.sin(azimuth),
            self.target[1] + self.distance * math.sin(elevation),
            self.target[2] + self.distance * math.cos(elevation) * math.cos(azimuth),
        )
        gluLookAt(*eye, *self.target, 0, 1, 0)
        return eye

    def orbit(self, dx: float, dy: float) -> None:
        self.azimuth -= dx * 0.35
        self.elevation = max(-85.0, min(85.0, self.elevation + dy * 0.35))

    def pan(self, dx: float, dy: float) -> None:
        azimuth = math.radians(self.azimuth)
        self.target[0] -= dx * 0.012 * math.cos(azimuth)
        self.target[2] += dx * 0.012 * math.sin(azimuth)
        self.target[1] += dy * 0.012

    def zoom(self, amount: int) -> None:
        self.distance = max(2.0, min(80.0, self.distance * (0.9 if amount > 0 else 1.1)))


class OpenBlend3D:
    def __init__(self) -> None:
        pygame.init()
        self.flags = pygame.DOUBLEBUF | pygame.OPENGL | pygame.RESIZABLE
        self.screen = pygame.display.set_mode((1280, 800), self.flags)
        pygame.display.set_caption("OpenBlend 3D")
        if ICON.is_file():
            try:
                pygame.display.set_icon(pygame.image.load(str(ICON)))
            except pygame.error:
                pass
        self.font = pygame.font.SysFont("Segoe UI", 15)
        self.big_font = pygame.font.SysFont("Segoe UI", 22, bold=True)
        self.camera = Camera()
        self.objects: list[dict] = [
            {"x": 0.0, "y": 0.5, "z": 0.0, "size": 1.0, "spin": 0.0},
            {"x": 2.5, "y": 0.5, "z": -1.0, "size": 0.7, "spin": 0.0},
        ]
        self.selected = 0
        self.solid = True
        self.show_grid = True
        self.screen_points: list[tuple[float, float]] = []
        self.status = "Ready - left drag orbit, right drag pan, wheel zoom"
        self.clock = pygame.time.Clock()
        self.running = True
        glClearColor(*BACKGROUND, 1.0)
        glEnable(GL_DEPTH_TEST)

    def draw_grid(self) -> None:
        glColor3f(*GRID)
        glBegin(GL_LINES)
        for i in range(-12, 13):
            glVertex3f(i, 0, -12); glVertex3f(i, 0, 12)
            glVertex3f(-12, 0, i); glVertex3f(12, 0, i)
        glEnd()
        glBegin(GL_LINES)
        glColor3f(*AXIS_X)
        glVertex3f(-12, 0.002, 0); glVertex3f(12, 0.002, 0)
        glColor3f(*AXIS_Y)
        glVertex3f(0, -12, 0); glVertex3f(0, 12, 0)
        glColor3f(*AXIS_Z)
        glVertex3f(0, 0.002, -12); glVertex3f(0, 0.002, 12)
        glEnd()

    def draw_cube(self, obj: dict, index: int) -> None:
        size = obj["size"]
        glPushMatrix()
        glTranslatef(obj["x"], obj["y"], obj["z"])
        glRotatef(obj["spin"], 0, 1, 0)
        glScalef(size, size, size)

        if self.solid:
            shade = 0.90 if index == self.selected else 1.0
            glBegin(GL_QUADS)
            for face in FACES:
                glColor3f(FACE[0] * shade, FACE[1] * shade, FACE[2] * shade)
                for vertex in face:
                    glVertex3f(*VERTEX[vertex])
            glEnd()

        glColor3f(*(ACCENT if index == self.selected else (0.75, 0.78, 0.82)))
        glBegin(GL_LINES)
        for start, end in EDGES:
            glVertex3f(*VERTEX[start])
            glVertex3f(*VERTEX[end])
        glEnd()
        glPopMatrix()

    def project_objects(self, width: int, height: int) -> None:
        self.screen_points = []
        model = [0.0] * 16
        for obj in self.objects:
            from OpenGL.GL import (
                GL_MODELVIEW_MATRIX, GL_PROJECTION_MATRIX, GL_VIEWPORT, glGetIntegerv,
            )

            try:
                x, y, _, _ = gluProject(
                    obj["x"], obj["y"], obj["z"],
                    self._matrix(GL_PROJECTION_MATRIX),
                    self._matrix(GL_MODELVIEW_MATRIX),
                    glGetIntegerv(GL_VIEWPORT),
                )
                self.screen_points.append((x, y))
            except ValueError:
                self.screen_points.append((-9999.0, -9999.0))

    @staticmethod
    def _matrix(mode: int):
        from OpenGL.GL import glGetDoublev
        return glGetDoublev(mode)

    def on_render(self) -> None:
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        width, height = self.screen.get_size()
        self.camera.apply(width, height)
        if self.show_grid:
            self.draw_grid()
        for index, obj in enumerate(self.objects):
            self.draw_cube(obj, index)
        self.project_objects(width, height)

        overlay = [
            ("OpenBlend 3D", self.big_font, ACCENT),
            ("LMB orbit | RMB pan | wheel zoom | Tab select | arrows move", self.font, (0.60, 0.64, 0.70)),
            ("A add cube | X delete | W solid/wire | G grid | F12 lite render | S save | L load", self.font, (0.60, 0.64, 0.70)),
            (self.status, self.font, ACCENT),
        ]
        y = 16
        for text, font, colour in overlay:
            surface = font.render(text, True, tuple(int(c * 255) for c in colour))
            self._blit(surface, 18, y)
            y += surface.get_height() + 6
        pygame.display.flip()

    @staticmethod
    def _blit(surface: pygame.Surface, x: int, y: int) -> None:
        from OpenGL.GL import (
            GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR, GL_RGBA,
            glBindTexture, glBegin, glEnd, glGenTextures, glTexCoord2f,
            glTexImage2D, glTexParameterf, glVertex2f, GL_QUADS, glEnable, glDisable,
            glPixelStorei, GL_UNPACK_ALIGNMENT,
        )
        data = pygame.image.tostring(surface, "RGBA", True)
        texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, surface.get_width(), surface.get_height(),
                     0, GL_RGBA, GL_UNSIGNED_BYTE, data)
        glTexParameterf(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glEnable(GL_TEXTURE_2D)
        glBegin(GL_QUADS)
        glTexCoord2f(0, 1); glVertex2f(x, y)
        glTexCoord2f(1, 1); glVertex2f(x + surface.get_width(), y)
        glTexCoord2f(1, 0); glVertex2f(x + surface.get_width(), y + surface.get_height())
        glTexCoord2f(0, 0); glVertex2f(x, y + surface.get_height())
        glEnd()
        glDisable(GL_TEXTURE_2D)

    def lite_render(self) -> None:
        RENDER_DIR.mkdir(parents=True, exist_ok=True)
        width, height = self.screen.get_size()
        data = glReadPixels(0, 0, width, height, GL_RGB, GL_UNSIGNED_BYTE)
        image = pygame.image.frombuffer(data, (width, height), "RGB")
        image = pygame.transform.flip(image, False, True)
        path = RENDER_DIR / "lite_render.png"
        pygame.image.save(image, str(path))
        self.status = f"Lite render saved: {path.name}"

    def save_scene(self) -> None:
        SCENE_FILE.parent.mkdir(parents=True, exist_ok=True)
        SCENE_FILE.write_text(json.dumps(self.objects, indent=2), encoding="utf-8")
        self.status = f"Scene saved: {SCENE_FILE.name}"

    def load_scene(self) -> None:
        if SCENE_FILE.is_file():
            self.objects = json.loads(SCENE_FILE.read_text(encoding="utf-8"))
            self.selected = 0
            self.status = "Scene loaded"

    def run(self) -> None:
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        self._pick(event.pos)
                    elif event.button == 4:
                        self.camera.zoom(1)
                    elif event.button == 5:
                        self.camera.zoom(-1)
                elif event.type == pygame.KEYDOWN:
                    self._key(event.key)
            buttons = pygame.mouse.get_pressed()
            dx, dy = pygame.mouse.get_rel()
            if buttons[0] and not buttons[2]:
                self.camera.orbit(dx, dy)
            elif buttons[2]:
                self.camera.pan(dx, dy)
            self.on_render()
            self.clock.tick(60)
        pygame.quit()

    def _pick(self, position: tuple[int, int]) -> None:
        width, height = self.screen.get_size()
        best = None
        best_distance = 80.0
        for index, (x, y) in enumerate(self.screen_points):
            screen_x = (x + 1) * width / 2
            screen_y = (1 - y) * height / 2
            distance = math.hypot(screen_x - position[0], screen_y - position[1])
            if distance < best_distance:
                best, best_distance = index, distance
        if best is not None:
            self.selected = best
            self.status = f"Selected object {best + 1}"

    def _key(self, key: int) -> None:
        obj = self.objects[self.selected]
        if key == pygame.K_TAB:
            self.selected = (self.selected + 1) % len(self.objects)
        elif key == pygame.K_a:
            self.objects.append({"x": 0.0, "y": 0.5, "z": 2.5, "size": 1.0, "spin": 0.0})
            self.selected = len(self.objects) - 1
            self.status = "Added cube"
        elif key == pygame.K_x and len(self.objects) > 1:
            self.objects.pop(self.selected)
            self.selected = 0
            self.status = "Deleted cube"
        elif key == pygame.K_w:
            self.solid = not self.solid
            self.status = "Solid" if self.solid else "Wireframe"
        elif key == pygame.K_g:
            self.show_grid = not self.show_grid
        elif key == pygame.K_LEFT:
            obj["x"] -= 0.2
        elif key == pygame.K_RIGHT:
            obj["x"] += 0.2
        elif key == pygame.K_UP:
            obj["z"] -= 0.2
        elif key == pygame.K_DOWN:
            obj["z"] += 0.2
        elif key == pygame.K_PAGEUP:
            obj["y"] += 0.2
        elif key == pygame.K_PAGEDOWN:
            obj["y"] = max(0.2, obj["y"] - 0.2)
        elif key in (pygame.K_PLUS, pygame.K_EQUALS):
            obj["size"] = min(5.0, obj["size"] + 0.1)
        elif key == pygame.K_MINUS:
            obj["size"] = max(0.2, obj["size"] - 0.1)
        elif key == pygame.K_r:
            obj["spin"] = (obj["spin"] + 15) % 360
        elif key == pygame.K_F12:
            self.lite_render()
        elif key == pygame.K_s:
            self.save_scene()
        elif key == pygame.K_l:
            self.load_scene()


def main() -> None:
    OpenBlend3D().run()


if __name__ == "__main__":
    main()
