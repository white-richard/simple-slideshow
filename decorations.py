"""Animated holiday decorations drawn over the photos."""

import math
import random
from dataclasses import dataclass

import pygame

from themes import RGB, Theme

SUPERSAMPLE = 4  # Draw large, then smooth down
SPIN_FRAMES = 24
BASE_HEIGHT = 1080  # Sizes and speeds assume this screen height


def _snow(surf: pygame.Surface, s: int, color: RGB):
    pygame.draw.circle(surf, color, (s / 2, s / 2), s * 0.22)


def _snowflake(surf: pygame.Surface, s: int, color: RGB):
    center = pygame.Vector2(s / 2, s / 2)
    width = max(s // 16, 1)
    for i in range(6):
        arm = pygame.Vector2(0, -s * 0.46).rotate(i * 60)
        pygame.draw.line(surf, color, center, center + arm, width)
        for angle in (-45, 45):
            joint = center + arm * 0.6
            pygame.draw.line(surf, color, joint, joint + arm.rotate(angle) * 0.35, width)


def _heart(surf: pygame.Surface, s: int, color: RGB):
    points = []
    for i in range(48):
        t = i / 48 * math.tau
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        points.append((s / 2 + x * s / 36, s / 2 - (y + 2.5) * s / 36))
    pygame.draw.polygon(surf, color, points)


def _shamrock(surf: pygame.Surface, s: int, color: RGB):
    leaf_size = int(s * 0.54)
    leaf = pygame.Surface((leaf_size, leaf_size), pygame.SRCALPHA)
    _heart(leaf, leaf_size, color)
    center = pygame.Vector2(s / 2, s * 0.5)
    stem = [(s * 0.48, s * 0.5), (s * 0.53, s * 0.5), (s * 0.63, s * 0.93), (s * 0.56, s * 0.95)]
    pygame.draw.polygon(surf, color, stem)
    for angle in (0, 120, 240):
        rotated = pygame.transform.rotate(leaf, -angle)
        offset = pygame.Vector2(0, -s * 0.22).rotate(angle)
        surf.blit(rotated, rotated.get_rect(center=center + offset))


def _confetti(surf: pygame.Surface, s: int, color: RGB):
    pygame.draw.rect(surf, color, (s * 0.36, s * 0.2, s * 0.28, s * 0.6))


def _petal(surf: pygame.Surface, s: int, color: RGB):
    pygame.draw.ellipse(surf, color, (s * 0.32, s * 0.15, s * 0.36, s * 0.7))


def _egg(surf: pygame.Surface, s: int, color: RGB):
    points = []
    for i in range(48):
        t = i / 48 * math.tau
        x = math.sin(t) * (1 + 0.18 * math.cos(t)) * s * 0.34
        points.append((s / 2 + x, s / 2 + math.cos(t) * s * 0.46))
    pygame.draw.polygon(surf, color, points)
    light = tuple(c + (255 - c) * 2 // 3 for c in color)
    for x, y in ((0.34, 0.5), (0.5, 0.42), (0.66, 0.5), (0.42, 0.68), (0.58, 0.68), (0.5, 0.22)):
        pygame.draw.circle(surf, light, (s * x, s * y), s * 0.055)


def _leaf(surf: pygame.Surface, s: int, color: RGB):
    points = [(0.5 + 0.27 * math.sin(math.pi * t), 0.05 + 0.75 * t) for t in _steps(16)]
    points += [(1 - x, y) for x, y in reversed(points)]
    pygame.draw.polygon(surf, color, [(x * s, y * s) for x, y in points])
    vein = tuple(c * 2 // 3 for c in color)
    width = max(s // 28, 1)
    pygame.draw.line(surf, vein, (s * 0.5, s * 0.15), (s * 0.5, s * 0.96), width)
    for y in (0.35, 0.5, 0.65):
        for side in (-1, 1):
            tip = (s * (0.5 + side * 0.16), s * (y - 0.1))
            pygame.draw.line(surf, vein, (s * 0.5, s * y), tip, width)


def _bat(surf: pygame.Surface, s: int, color: RGB):
    # Right half; mirrored below
    half = [
        (0, 0.40), (0.03, 0.40), (0.06, 0.31), (0.09, 0.44), (0.17, 0.46), (0.28, 0.32),
        (0.49, 0.36), (0.43, 0.47), (0.41, 0.58), (0.31, 0.53), (0.23, 0.62), (0.13, 0.57),
        (0, 0.72),
    ]  # fmt: skip
    outline = half + [(-x, y) for x, y in reversed(half)]
    pygame.draw.polygon(surf, color, [((0.5 + x) * s, y * s) for x, y in outline])


def _polar(s: int, radius: float, degrees: float) -> pygame.Vector2:
    """Point at radius (a fraction of s) from the center, clockwise from the top."""
    return pygame.Vector2(s / 2, s / 2) + pygame.Vector2(0, -s * radius).rotate(degrees)


def _star(surf: pygame.Surface, s: int, color: RGB):
    points = [_polar(s, 0.19 if i % 2 else 0.48, i * 36) for i in range(10)]
    pygame.draw.polygon(surf, color, points)


def _star_of_david(surf: pygame.Surface, s: int, color: RGB):
    for start in (0, 60):
        points = [_polar(s, 0.42, start + i * 120) for i in range(3)]
        pygame.draw.polygon(surf, color, points, max(s // 14, 1))


def _flower(surf: pygame.Surface, s: int, color: RGB):
    for i in range(5):
        pygame.draw.circle(surf, color, _polar(s, 0.26, i * 72), s * 0.19)
    pygame.draw.circle(surf, (255, 215, 110), (s / 2, s / 2), s * 0.13)


def _tie(surf: pygame.Surface, s: int, color: RGB):
    knot = [(0.42, 0.04), (0.58, 0.04), (0.55, 0.18), (0.45, 0.18)]
    blade = [(0.45, 0.2), (0.55, 0.2), (0.64, 0.8), (0.5, 0.96), (0.36, 0.8)]
    for part in (knot, blade):
        pygame.draw.polygon(surf, color, [(x * s, y * s) for x, y in part])


def _lantern(surf: pygame.Surface, s: int, color: RGB):
    gold = (255, 205, 90)
    pygame.draw.line(surf, gold, (s * 0.5, s * 0.02), (s * 0.5, s * 0.98), max(s // 28, 1))
    pygame.draw.ellipse(surf, color, (s * 0.16, s * 0.18, s * 0.68, s * 0.54))
    rib = tuple(c * 3 // 4 for c in color)
    pygame.draw.ellipse(surf, rib, (s * 0.36, s * 0.18, s * 0.28, s * 0.54), max(s // 40, 1))
    for y in (0.14, 0.7):
        pygame.draw.rect(surf, gold, (s * 0.34, s * y, s * 0.32, s * 0.06))


def _diya(surf: pygame.Surface, s: int, color: RGB):
    flame = [(0.5, 0.08), (0.59, 0.32), (0.5, 0.5), (0.41, 0.32)]
    pygame.draw.polygon(surf, (255, 200, 70), [(x * s, y * s) for x, y in flame])
    bowl = [_polar(s, 0.42, angle) for angle in range(90, 271, 10)]
    pygame.draw.polygon(surf, color, [(x, s * 0.5 + (y - s * 0.5) * 0.75) for x, y in bowl])
    pygame.draw.rect(surf, (255, 205, 90), (s * 0.08, s * 0.48, s * 0.84, s * 0.06))


def _steps(count: int) -> list[float]:
    return [i / count for i in range(count + 1)]


# name: (draw function, min size, max size)
SHAPES = {
    "snow": (_snow, 10, 30),
    "snowflake": (_snowflake, 18, 36),
    "heart": (_heart, 18, 46),
    "shamrock": (_shamrock, 26, 52),
    "confetti": (_confetti, 14, 28),
    "petal": (_petal, 16, 30),
    "egg": (_egg, 26, 40),
    "leaf": (_leaf, 30, 60),
    "bat": (_bat, 40, 100),
    "star": (_star, 16, 38),
    "star-of-david": (_star_of_david, 22, 46),
    "flower": (_flower, 24, 50),
    "tie": (_tie, 34, 64),
    "lantern": (_lantern, 44, 90),
    "diya": (_diya, 34, 64),
}


def render_shape(name: str, size: int, color: RGB) -> pygame.Surface:
    big = size * SUPERSAMPLE
    surf = pygame.Surface((big, big), pygame.SRCALPHA)
    surf.fill((*color, 0))  # Avoids dark edges when smoothed
    SHAPES[name][0](surf, big, color)
    return pygame.transform.smoothscale(surf, (size, size))


def render_glow(radius: int, color: RGB) -> pygame.Surface:
    """A soft dot of light with a pale center."""
    size = radius * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    for y in range(size):
        for x in range(size):
            distance = math.hypot(x + 0.5 - radius, y + 0.5 - radius) / radius
            strength = max(1 - distance, 0) ** 2
            core = max(1 - distance * 3, 0)
            pixel = [int(c + (255 - c) * core) for c in color]
            surf.set_at((x, y), (*pixel, int(255 * strength)))
    return surf


class DriftingShapes:
    """Shapes that float across the screen and wrap around its edges."""

    COUNT = 55  # At 16:9

    @dataclass
    class Particle:
        frames: list[pygame.Surface]
        x: float
        y: float
        speed: float
        phase: float
        spin_rate: float

    def __init__(self, theme: Theme, width: int, height: int):
        self.width, self.height = width, height
        self.drift = theme.drift
        self.scale = height / BASE_HEIGHT
        self.time = 0.0
        self.margin = int(100 * self.scale) + 1
        sprites = [
            self._make_sprite(theme, i, name, color)
            for i, (name, color) in enumerate(
                (name, color) for name in theme.shapes for color in theme.shape_colors for _ in "ab"
            )
        ]
        count = max(round(self.COUNT * (width / height) / (16 / 9)), 10)
        count = round(count * theme.density)
        self.particles = [self._make_particle(*random.choice(sprites)) for _ in range(count)]

    def _make_sprite(self, theme: Theme, index: int, name: str, color: RGB):
        """Return (frames, depth); depth runs from 0 (small, faint) to 1."""
        _, smallest, largest = SHAPES[name]
        depth = (index * 0.37 + random.random() * 0.3) % 1
        size = max(int((smallest + (largest - smallest) * depth) * self.scale), 4)
        image = render_shape(name, size, color)
        image.set_alpha(int(150 + 80 * depth))
        if not theme.spin:
            return [image], depth
        step = 360 / SPIN_FRAMES
        return [pygame.transform.rotozoom(image, i * step, 1) for i in range(SPIN_FRAMES)], depth

    def _make_particle(self, frames: list[pygame.Surface], depth: float) -> Particle:
        return self.Particle(
            frames=frames,
            x=random.uniform(-self.margin, self.width + self.margin),
            y=random.uniform(-self.margin, self.height + self.margin),
            speed=(35 + 65 * depth) * random.uniform(0.8, 1.2) * self.scale,
            phase=random.uniform(0, math.tau),
            spin_rate=random.choice((-1, 1)) * random.uniform(3, 9),  # Frames per second
        )

    def update(self, dt: float):
        self.time += dt
        span_x, span_y = self.width + 2 * self.margin, self.height + 2 * self.margin
        for p in self.particles:
            p.x = (p.x + self.drift[0] * p.speed * dt + self.margin) % span_x - self.margin
            p.y = (p.y + self.drift[1] * p.speed * dt + self.margin) % span_y - self.margin

    def draw(self, screen: pygame.Surface):
        for p in self.particles:
            frame = p.frames[int(self.time * p.spin_rate) % len(p.frames)]
            sway = math.sin(self.time * 0.9 + p.phase) * 18 * self.scale
            sideways = abs(self.drift[0]) > abs(self.drift[1])
            center = (p.x, p.y + sway) if sideways else (p.x + sway, p.y)
            screen.blit(frame, frame.get_rect(center=center))


class StringLights:
    """Twinkling bulbs on a wire along the top of the screen."""

    def __init__(self, theme: Theme, width: int, height: int):
        scale = height / BASE_HEIGHT
        self.time = 0.0
        swags = max(round(width / (380 * scale)), 1)
        bulbs_per_swag = 7
        sag = 42 * scale
        glow = max(int(30 * scale), 4)
        colors = [render_glow(glow, color) for color in theme.lights]

        def wire(t: float) -> tuple[float, float]:
            """Point on the wire, t swags from the left."""
            within = t % 1
            return t * width / swags, 4 * scale + sag * 4 * within * (1 - within)

        self.wire = pygame.Surface((width, int(sag + 14 * scale)), pygame.SRCALPHA)
        points = [wire(i / 24) for i in range(swags * 24 + 1)]
        pygame.draw.lines(self.wire, (20, 30, 24, 230), False, points, max(round(3 * scale), 1))

        self.bulbs = []
        for i in range(swags * bulbs_per_swag):
            x, y = wire((i + 0.5) / bulbs_per_swag)
            image = colors[i % len(colors)].copy()
            rect = image.get_rect(center=(x, y + 9 * scale))
            self.bulbs.append((image, rect, random.uniform(0, math.tau), random.uniform(1.2, 2.4)))

    def update(self, dt: float):
        self.time += dt

    def draw(self, screen: pygame.Surface):
        screen.blit(self.wire, (0, 0))
        for image, rect, phase, rate in self.bulbs:
            image.set_alpha(int(190 + 65 * math.sin(self.time * rate + phase)))
            screen.blit(image, rect)


class Fireworks:
    """Occasional bursts in the upper part of the screen."""

    LIFETIME = 1.9
    SPARKS = 54

    @dataclass
    class Burst:
        image: pygame.Surface
        x: float
        y: float
        velocities: list[pygame.Vector2]
        age: float = 0.0

    def __init__(self, theme: Theme, width: int, height: int):
        self.width, self.height = width, height
        self.scale = height / BASE_HEIGHT
        self.images = [render_glow(max(int(9 * self.scale), 3), c) for c in theme.fireworks]
        self.bursts: list[Fireworks.Burst] = []
        self.next_burst = 0.5

    def update(self, dt: float):
        for burst in self.bursts:
            burst.age += dt
        self.bursts = [b for b in self.bursts if b.age < self.LIFETIME]
        self.next_burst -= dt
        if self.next_burst <= 0:
            self.bursts.append(self._make_burst())
            self.next_burst = random.uniform(0.7, 2.2)

    def _make_burst(self) -> Burst:
        radius = random.uniform(130, 250) * self.scale
        velocities = [
            pygame.Vector2(radius * random.uniform(0.55, 1), 0).rotate(i * 360 / self.SPARKS)
            for i in range(self.SPARKS)
        ]
        return self.Burst(
            image=random.choice(self.images).copy(),
            x=random.uniform(0.1, 0.9) * self.width,
            y=random.uniform(0.12, 0.42) * self.height,
            velocities=velocities,
        )

    def draw(self, screen: pygame.Surface):
        for burst in self.bursts:
            # Trail, faintest first
            for lag, strength in ((0.16, 0.25), (0.08, 0.5), (0, 1)):
                age = burst.age - lag
                if age <= 0:
                    continue
                progress = age / self.LIFETIME
                reach = 1 - (1 - progress) ** 3
                fall = 60 * self.scale * progress**2
                burst.image.set_alpha(int(255 * strength * (1 - progress**2)))
                for v in burst.velocities:
                    center = (burst.x + v.x * reach, burst.y + v.y * reach + fall)
                    screen.blit(burst.image, burst.image.get_rect(center=center))


class Decorations:
    """All of one theme's decorations."""

    def __init__(self, theme: Theme, width: int, height: int):
        self.layers = []
        if theme.fireworks:
            self.layers.append(Fireworks(theme, width, height))
        if theme.shapes:
            self.layers.append(DriftingShapes(theme, width, height))
        if theme.lights:
            self.layers.append(StringLights(theme, width, height))

    def update(self, dt: float):
        for layer in self.layers:
            layer.update(dt)

    def draw(self, screen: pygame.Surface):
        for layer in self.layers:
            layer.draw(screen)
