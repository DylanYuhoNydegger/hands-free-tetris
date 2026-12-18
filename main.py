import math
import random
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
import pygame

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice"))
from live import VoiceController

VOICE_KEYS = {
    "left":   pygame.K_LEFT,
    "right":  pygame.K_RIGHT,
    "rotate": pygame.K_UP,
    "down":   pygame.K_DOWN,
    "drop":   pygame.K_SPACE,
    "swap":   pygame.K_c,          # c = hold
}


WIDTH, HEIGHT = 832, 680
COLS, ROWS, CELL = 10, 20, 28
BOARD = pygame.Rect(276, 72, COLS * CELL, ROWS * CELL)
LEVELS, LINES_PER_LEVEL = 10, 10

BG = "#101322"
PANEL = "#1a2034"
BORDER = "#3a4c67"
WHITE = "#ebf5f8"
MUTED = "#a1b5cf"
MINT = "#6ef5bf"
RED = "#e94459"

SHAPES = {
    "I": ("....", "IIII", "....", "...."),
    "J": ("J..", "JJJ", "..."),
    "L": ("..L", "LLL", "..."),
    "O": ("OO", "OO"),
    "S": (".SS", "SS.", "..."),
    "T": (".T.", "TTT", "..."),
    "Z": ("ZZ.", ".ZZ", "..."),
}

COLORS = {
    "I": "#53d9ed",
    "J": "#698bf5",
    "L": "#ffac66",
    "O": "#ffd967",
    "S": "#72e5a0",
    "T": "#bc8dff",
    "Z": "#ff6f86",
    "G": "#ad4355",
}


@lru_cache(maxsize=None)
def font(size):
    return pygame.font.Font(None, size)


def text(surface, message, size, position, color=WHITE, centered=False):
    image = font(size).render(message, False, color)
    rect = image.get_rect()
    if centered:
        rect.center = position
    else:
        rect.topleft = position
    surface.blit(image, rect)


def tile(surface, rect, color):
    color = pygame.Color(color)
    pygame.draw.rect(surface, color.lerp("black", 0.37), rect)
    face = rect.inflate(-4, -4)
    pygame.draw.rect(surface, color, face)
    pygame.draw.line(
        surface, color.lerp("white", 0.55), face.topleft, face.topright, 2
    )
    pygame.draw.line(
        surface, color.lerp("white", 0.40), face.topleft, face.bottomleft, 2
    )


def board_rect(col, row):
    return pygame.Rect(BOARD.x + col * CELL, BOARD.y + row * CELL, CELL, CELL)



LETTERS = {
    "Y": (((0, 0), (2, 3), (4, 0)), ((2, 3), (2, 6))),
    "O": (((1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6),
           (0, 5), (0, 1), (1, 0)),),
    "U": (((0, 0), (0, 5), (1, 6), (3, 6), (4, 5), (4, 0)),),
    "L": (((0, 0), (0, 6), (4, 6)),),
    "S": (((4, 0), (1, 0), (0, 1), (0, 2), (1, 3), (3, 3),
           (4, 4), (4, 5), (3, 6), (0, 6)),),
    "E": (((4, 0), (0, 0), (0, 6), (4, 6)), ((0, 3), (3, 3))),
}


def sample_path(points, spacing):
    path = [points[0]]
    for (x, y), (end_x, end_y) in zip(points, points[1:]):
        steps = max(1, math.ceil(math.hypot(end_x - x, end_y - y) / spacing))
        for step in range(1, steps + 1):
            path.append((
                round(x + (end_x - x) * step / steps),
                round(y + (end_y - y) * step / steps),
            ))
    return path


def loss_letter_path():
    path = []
    x, y = (WIDTH - 576) // 2, HEIGHT // 2 - 48
    for letter in "YOU LOSE":
        if letter == " ":
            x += 32
            continue
        for stroke in LETTERS[letter]:
            points = [(x + col * 16, y + row * 16) for col, row in stroke]
            if path:
                travel = sample_path([path[-1][0], points[0]], 10)
                path.extend((point, False) for point in travel[1:])
            path.extend((point, True) for point in sample_path(points, 4))
        x += 80
    return path


class DefeatAnimation:
    EMERGE_TIME = 1.55

    def __init__(self):
        self.elapsed = 0.0
        self.letter_path = loss_letter_path()
        self.pixel_path = sample_path([
            (BOARD.centerx, BOARD.centery),
            (BOARD.centerx + 3 * CELL, BOARD.centery),
            (BOARD.centerx + 3 * CELL, BOARD.y + 4 * CELL),
            (BOARD.centerx - 3 * CELL, BOARD.y + 4 * CELL),
            (BOARD.centerx - 3 * CELL, BOARD.y - CELL),
            (BOARD.centerx + 2 * CELL, BOARD.y - CELL),
        ], CELL)

    @property
    def emerging(self):
        return self.elapsed < self.EMERGE_TIME

    @property
    def cursor(self):
        return int(max(0, self.elapsed - self.EMERGE_TIME) * 110)

    @property
    def finished(self):
        return self.cursor >= len(self.letter_path) + 12

    def update(self, dt):
        self.elapsed += dt

    def draw(self, surface):
        if self.emerging:
            head = min(int(self.elapsed * 17), len(self.pixel_path) - 1)
            for point in self.pixel_path[max(0, head - 7):head + 1]:
                rect = pygame.Rect(0, 0, CELL, CELL)
                rect.center = point
                tile(surface, rect, RED)
            x, y = self.pixel_path[head]
            for offset in (-6, 6):
                pygame.draw.rect(surface, "white", (x + offset - 2, y - 6, 5, 5))
            return

        surface.fill("black")
        end = min(self.cursor + 1, len(self.letter_path))
        for point, leaves_ink in self.letter_path[:end]:
            if leaves_ink:
                pygame.draw.circle(surface, "#cf1b34", point, 6)

        body = self.letter_path[max(0, self.cursor - 11):end]
        for point, _ in body:
            pygame.draw.circle(surface, "#ff4553", point, 7)
        if body:
            x, y = body[-1][0]
            for offset in (-3, 3):
                pygame.draw.circle(surface, "white", (x + offset, y - 2), 1)

        if self.finished:
            text(surface, "R  Retry     Enter  Menu", 24,
                 (WIDTH // 2, HEIGHT - 80), MUTED, centered=True)


@dataclass
class Piece:
    kind: str
    matrix: tuple
    x: int
    y: int = 0

    def cells(self, dx=0, dy=0, matrix=None):
        if matrix is None:
            matrix = self.matrix
        for row, line in enumerate(matrix):
            for col, value in enumerate(line):
                if value != ".":
                    yield self.x + col + dx, self.y + row + dy


WIN_LETTERS = {
    "Y": ("#...#", ".#.#.", "..#..", "..#..", "..#.."),
    "O": (".###.", "#...#", "#...#", "#...#", ".###."),
    "U": ("#...#", "#...#", "#...#", "#...#", ".###."),
    "W": ("#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
    "I": ("#####", "..#..", "..#..", "..#..", "#####"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#"),
}


class WinAnimation:
    flash_time = 0.3
    build_time = 2.8
    tile_size = 12
    gold = "#cf891b"
    gold_confetti = ("#a96712", "#cf891b", "#e6ac35", "#ffce62")

    letters = {
        "Y": ("#...#", ".#.#.", "..#..", "..#..", "..#.."),
        "O": (".###.", "#...#", "#...#", "#...#", ".###."),
        "U": ("#...#", "#...#", "#...#", "#...#", ".###."),
        "W": ("#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
        "I": ("#####", "..#..", "..#..", "..#..", "#####"),
        "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#"),
    }

    def __init__(self, cleared_rows):
        self.elapsed = 0.0
        self.cleared_rows = cleared_rows

        phrase = "YOU WIN"
        size = self.tile_size
        left = (WIDTH - (len(phrase) * 6 - 1) * size) // 2
        top = HEIGHT // 2 - 30
        self.path = [(left - 85, top)]
        self.stamps = []

        for index, char in enumerate(phrase):
            if char == " ":
                continue

            for row, pattern in enumerate(self.letters[char]):
                columns = range(5) if row % 2 == 0 else range(4, -1, -1)
                for col in columns:
                    if pattern[col] == "#":
                        point = (
                            left + (index * 6 + col) * size,
                            top + row * size,
                        )
                        self.extend_path(point)
                        self.stamps.append((len(self.path) - 1, point))

        x, y = self.path[-1]
        for point in (
            (x + 45, y),
            (x + 45, y + 32),
            (x + 76, y + 32),
            (x + 76, y + 10),
            (x + 60, y + 10),
            (x + 60, y + 21),
        ):
            self.extend_path(point)

        rng = random.Random(7)
        self.confetti = [
            (
                side,
                rng.uniform(45, 275),
                rng.uniform(-285, -90),
                rng.choice(self.gold_confetti),
                rng.randint(3, 6),
            )
            for side in (-1, 1)
            for _ in range(24)
        ]

    def extend_path(self, point):
        self.path.extend(sample_path((self.path[-1], point), 4)[1:])

    def update(self, dt):
        self.elapsed += dt

    @property
    def finished(self):
        return self.elapsed >= self.flash_time + self.build_time

    def draw(self, surface, draw_board):
        if self.elapsed < self.flash_time:
            draw_board(surface)
            alpha = round(230 * (1 - self.elapsed / self.flash_time))
            flash = pygame.Surface((BOARD.width, CELL), pygame.SRCALPHA)
            flash.fill((255, 245, 207, alpha))
            for row in self.cleared_rows:
                surface.blit(flash, (BOARD.x, BOARD.y + row * CELL))
            return

        surface.fill("white")
        build_elapsed = self.elapsed - self.flash_time
        progress = min(1.0, build_elapsed / self.build_time)
        cursor = int(progress * (len(self.path) - 1))
        burst_time = build_elapsed - self.build_time

        if 0 <= burst_time < 2:
            self.draw_confetti(surface, burst_time)

        size = self.tile_size - 1
        for arrival, (x, y) in self.stamps:
            if arrival <= cursor:
                pygame.draw.rect(surface, self.gold, (x, y, size, size))

        tail = self.path[max(0, cursor - 14):cursor + 1:2]
        for x, y in tail:
            pygame.draw.rect(surface, "#36ad83", (x - 5, y - 5, 11, 11))

        x, y = self.path[cursor]
        pygame.draw.rect(surface, "#167658", (x - 6, y - 6, 13, 13))
        for offset in (-3, 2):
            pygame.draw.rect(surface, "white", (x + offset, y - 3, 2, 2))

        if self.finished:
            text(
                surface,
                "R  Retry     Enter  Menu",
                24,
                (WIDTH // 2, HEIGHT - 75),
                "#383326",
                centered=True,
            )

    def draw_confetti(self, surface, time):
        for side, vx, vy, color, size in self.confetti:
            x = WIDTH // 2 + side * (170 + vx * time)
            y = HEIGHT // 2 + vy * time + 235 * time ** 2
            pygame.draw.rect(
                surface, color, (round(x), round(y), size, size + 2)
            )


class ClassicMode:
    title = "CLASSIC"
    route = "classic"
    level_count = LEVELS
    lines_per_level = LINES_PER_LEVEL
    shapes = SHAPES
    colors = COLORS

    def __init__(self):
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.queue = deque()
        self.held = None
        self.can_hold = True
        self.lines = 0
        self.score = 0
        self.fall_time = 0.0
        self.paused = False
        self.won = False
        self.victory = None
        self.defeat = None
        self.repeat_key = None
        self.repeat_time = 0.0
        self.spawn()

    @property
    def level(self):
        return min(self.level_count, 1 + self.lines // self.lines_per_level)

    @property
    def line_goal(self):
        return self.level_count * self.lines_per_level

    @property
    def fall_interval(self):
        return 0.85 * 0.86 ** (self.level - 1)

    def new_bag(self):
        bag = list(SHAPES)
        random.shuffle(bag)
        return bag

    def spawn(self, kind=None):
        if kind is None:
            if len(self.queue) < 2:
                self.queue.extend(self.new_bag())
            kind = self.queue.popleft()

        matrix = self.shapes[kind]
        self.piece = Piece(kind, matrix, (COLS - len(matrix)) // 2)
        self.fall_time = 0.0
        if not self.fits():
            self.defeat = DefeatAnimation()

    def fits(self, dx=0, dy=0, matrix=None):
        return all(
            0 <= x < COLS and 0 <= y < ROWS and self.board[y][x] is None
            for x, y in self.piece.cells(dx, dy, matrix)
        )

    def move(self, dx, dy):
        if not self.fits(dx, dy):
            return False
        self.piece.x += dx
        self.piece.y += dy
        return True

    def rotate(self, clockwise):
        matrix = self.piece.matrix
        if clockwise:
            rotated = tuple(zip(*matrix[::-1]))
        else:
            rotated = tuple(zip(*matrix))[::-1]

        for dx, dy in ((0, 0), (-1, 0), (1, 0), (-2, 0), (2, 0), (0, -1), (0, -2)):
            if self.fits(dx, dy, rotated):
                self.piece.matrix = rotated
                self.piece.x += dx
                self.piece.y += dy
                return

    def hold(self):
        if self.can_hold:
            previous = self.held
            self.held = self.piece.kind
            self.can_hold = False
            self.spawn(previous)

    def place_piece(self):
        for x, y in self.piece.cells():
            self.board[y][x] = self.piece.kind

    def lock(self):
        self.place_piece()

        cleared_rows = [
            index for index, row in enumerate(self.board)
            if None not in row
        ]

        remaining = [row for row in self.board if None in row]
        cleared = ROWS - len(remaining)
        self.board = [[None] * COLS for _ in range(cleared)] + remaining
        self.score += (0, 100, 300, 500, 800)[cleared] * self.level
        self.lines += cleared
        self.won = self.lines >= self.line_goal
        if self.won:
            self.victory = WinAnimation(cleared_rows)

        if not self.won:
            self.after_lock(cleared)
            if not self.defeat:
                self.can_hold = True
                self.spawn()

    def after_lock(self, cleared):
        pass

    def draw_extra(self, surface):
        pass

    def draw_cell(self, surface, rect, kind):
        tile(surface, rect, self.colors[kind])

    def stats(self):
        return (
            ("SCORE", f"{self.score:,}"),
            ("LEVEL", f"{self.level:02} / {self.level_count}"),
            ("LINES", f"{self.lines} / {self.line_goal}"),
        )

    def step(self, key):
        if key == pygame.K_DOWN:
            if self.move(0, 1):
                self.score += 1
            else:
                self.lock()
            self.fall_time = 0.0
        else:
            self.move(-1 if key == pygame.K_LEFT else 1, 0)

    def handle_event(self, event):
        if event.type == pygame.WINDOWFOCUSLOST:
            self.repeat_key = None
            if not (self.won or self.defeat):
                self.paused = True

        if event.type == pygame.KEYUP and event.key == self.repeat_key:
            self.repeat_key = None

        if event.type != pygame.KEYDOWN:
            return

        key = event.key
        if key == pygame.K_ESCAPE:
            return "menu"

        if self.won or self.defeat:
            if self.won or self.defeat.finished:
                if key == pygame.K_RETURN:
                    return "menu"
                if key == pygame.K_r:
                    return self.route
            return

        if key == pygame.K_p:
            self.paused = not self.paused
            self.repeat_key = None
        if self.paused:
            return

        if key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_DOWN):
            self.repeat_key = key
            self.repeat_time = 0.15
            self.step(key)
        elif key in (pygame.K_UP, pygame.K_x, pygame.K_z):
            self.rotate(clockwise=key != pygame.K_z)
        elif key == pygame.K_c:
            self.hold()
        elif key == pygame.K_SPACE:
            while self.move(0, 1):
                self.score += 2
            self.lock()

    def update(self, dt):
        if self.won:
            self.victory.update(dt)
            return
        if self.defeat:
            self.defeat.update(dt)
            return
        if self.won or self.paused:
            return

        if self.repeat_key is not None:
            self.repeat_time -= dt
            if self.repeat_time <= 0:
                self.step(self.repeat_key)
                self.repeat_time += 0.045
                if self.won or self.defeat:
                    return

        self.fall_time += dt
        if self.fall_time >= self.fall_interval:
            self.fall_time -= self.fall_interval
            if not self.move(0, 1):
                self.lock()

    def draw_preview(self, surface, title, kind, x):
        y = BOARD.y
        rect = pygame.Rect(x, y, 176, 126)
        pygame.draw.rect(surface, PANEL, rect)
        pygame.draw.rect(surface, BORDER, rect, 2)
        text(surface, title, 24, (x + 14, y + 13), MINT)

        if kind is None:
            text(surface, "EMPTY", 20, (rect.centerx, y + 80), MUTED, centered=True)
            return

        cells = list(Piece(kind, self.shapes[kind], 0).cells())
        left = min(col for col, _ in cells)
        top = min(row for _, row in cells)
        size = 22
        width = (max(col for col, _ in cells) - left + 1) * size
        height = (max(row for _, row in cells) - top + 1) * size

        for col, row in cells:
            block = pygame.Rect(
                rect.centerx - width // 2 + (col - left) * size,
                y + 80 - height // 2 + (row - top) * size,
                size,
                size,
            )
            self.draw_cell(surface, block, kind)

    def draw_board(self, surface):
        surface.fill(BG)
        text(surface, self.title, 30, (52, 29), MINT)
        pygame.draw.rect(surface, BORDER, BOARD.inflate(8, 8), 2)

        for y, row in enumerate(self.board):
            for x, kind in enumerate(row):
                rect = board_rect(x, y)
                if kind:
                    self.draw_cell(surface, rect, kind)
                else:
                    pygame.draw.rect(surface, "#0b0f1c", rect.inflate(-1, -1))

        if self.defeat is None and not self.won:
            distance = 0
            while self.fits(dy=distance + 1):
                distance += 1
            for x, y in self.piece.cells(dy=distance):
                pygame.draw.rect(surface, BORDER, board_rect(x, y).inflate(-6, -6), 2)
            for x, y in self.piece.cells():
                self.draw_cell(surface, board_rect(x, y), self.piece.kind)

        self.draw_preview(surface, "HOLD  /  C", self.held, 52)
        self.draw_preview(surface, "NEXT", self.queue[0] if self.queue else None, 604)

        for index, (title, value) in enumerate(self.stats()):
            y = 229 + index * 91
            text(surface, title, 22, (604, y), MINT)
            text(surface, value, 36, (604, y + 27))

        controls = ("Arrows  Move", "Up / Z  Rotate", "Space  Drop",
                    "P  Pause", "Esc  Menu")
        for index, hint in enumerate(controls):
            text(surface, hint, 22, (52, 232 + 32 * index), MUTED)

        self.draw_extra(surface)

    def draw(self, surface):
        if self.won:
            self.victory.draw(surface, self.draw_board)
            return

        if self.defeat:
            if self.defeat.emerging:
                self.draw_board(surface)
            self.defeat.draw(surface)
            return

        self.draw_board(surface)
        if self.paused:
            box = pygame.Rect(BOARD.x, HEIGHT // 2 - 55, BOARD.width, 110)
            pygame.draw.rect(surface, PANEL, box)
            pygame.draw.rect(surface, BORDER, box, 2)
            text(surface, "PAUSED", 40, (WIDTH // 2, HEIGHT // 2 - 12), centered=True)
            text(surface, "P  Resume", 24, (WIDTH // 2, HEIGHT // 2 + 24),
                 MUTED, centered=True)


class SnakeAttack(ClassicMode):
    title = "SNAKE MODE 1"
    route = "snake1"
    attack_interval = 5
    animation_duration = 0.65

    def __init__(self):
        super().__init__()
        self.pieces_until_attack = self.attack_interval
        self.attack_animation = 0.0

    def after_lock(self, cleared):
        self.pieces_until_attack -= 1
        if self.pieces_until_attack:
            return

        self.pieces_until_attack = self.attack_interval
        self.attack_animation = self.animation_duration

        if any(self.board[0]):
            self.defeat = DefeatAnimation()
            return

        row = ["G"] * COLS
        row[random.randrange(COLS)] = None
        self.board.pop(0)
        self.board.append(row)

    def update(self, dt):
        super().update(dt)
        if not self.paused:
            self.attack_animation = max(0, self.attack_animation - dt)

    def draw_extra(self, surface):
        text(surface, "SNAKE ATTACK", 24, (52, 424), RED)
        text(surface, f"Row in {self.pieces_until_attack} pieces", 22, (52, 454), MUTED)

        if self.attack_animation:
            progress = 1 - self.attack_animation / self.animation_duration
            head = BOARD.left + round((BOARD.width - 15) * progress)
            y = BOARD.bottom + 12
            for offset in range(4, -1, -1):
                x = head - offset * 15
                if x >= BOARD.left:
                    tile(surface, pygame.Rect(x, y, 15, 15), RED)
            pygame.draw.rect(surface, "white", (head + 10, y + 3, 2, 2))


class SnakeRush(ClassicMode):
    title = "SNAKE MODE 2"
    route = "snake2"
    level_count = 3
    lines_per_level = 10
    start_time = 20
    bonus_time = 10
    max_time = 30

    def __init__(self):
        super().__init__()
        self.time_left = float(self.start_time)

    def after_lock(self, cleared):
        self.time_left = min(self.max_time, self.time_left + cleared * self.bonus_time)

    def update(self, dt):
        if not (self.paused or self.won or self.defeat):
            self.time_left = max(0, self.time_left - dt)
            if self.time_left == 0:
                self.defeat = DefeatAnimation()
                return
        super().update(dt)

    def draw_extra(self, surface):
        text(surface, "SNAKE RUSH", 24, (52, 424), RED)
        text(surface, f"{math.ceil(self.time_left)} seconds left", 24, (52, 454), MUTED)
        text(surface, f"+{self.bonus_time} seconds per line", 20, (52, 484), MUTED)

        progress = 1 - self.time_left / self.max_time
        x = BOARD.right + CELL // 2
        head = BOARD.bottom - 13 - round((BOARD.height - 22) * progress)
        for y in range(head + 48, head - 1, -12):
            if y + 12 <= BOARD.bottom:
                tile(surface, pygame.Rect(x, y, 12, 12), RED)
        pygame.draw.rect(surface, "white", (x + 3, head + 2, 2, 2))
        pygame.draw.rect(surface, "white", (x + 7, head + 2, 2, 2))


class SpecialMode(ClassicMode):
    """Classic Tetris plus power-up blocks and, from level 2, tricky pieces.

    Bomb   lands and blasts every block within 2 steps (diamond shape).
    Laser  lands and burns out its whole column, handy for setting up an I.
    Dot    a single block that plugs one-wide gaps.
    Plus / U  awkward five-block pieces that start showing up at level 2.
    """

    title = "SPECIAL MODE"
    route = "special"
    level_count = 3
    lines_per_level = 5

    shapes = {
        **SHAPES,
        "bomb": ("#",),
        "laser": ("#",),
        "dot": ("#",),
        "plus": (".#.", "###", ".#."),
        "U": ("#.#", "###", "..."),
    }
    colors = {
        **COLORS,
        "bomb": "#2b2f3d",
        "laser": "#ff5ad1",
        "dot": "#dfe7ef",
        "plus": "#c0567f",
        "U": "#9a7b55",
    }

    POWER_UPS = ("bomb", "laser", "dot")
    POWER_UP_WEIGHTS = (3, 2, 2)
    TRICKY = ("plus", "U")
    TRICKY_CHANCE = 0.5
    BLAST_RADIUS = 2
    EFFECT_TIME = {"bomb": 0.45, "laser": 0.4}

    def __init__(self):
        self.effects = []
        super().__init__()

    # --- piece queue -------------------------------------------------------

    def new_bag(self):
        bag = list(SHAPES)
        random.shuffle(bag)
        power_up = random.choices(self.POWER_UPS, self.POWER_UP_WEIGHTS)[0]
        bag.insert(random.randrange(len(bag) + 1), power_up)
        if self.level >= 2 and random.random() < self.TRICKY_CHANCE:
            bag.insert(random.randrange(len(bag) + 1), random.choice(self.TRICKY))
        return bag

    # --- power-up effects --------------------------------------------------

    def blast_cells(self, cx, cy):
        radius = self.BLAST_RADIUS
        for y in range(cy - radius, cy + radius + 1):
            for x in range(cx - radius, cx + radius + 1):
                if (abs(x - cx) + abs(y - cy) <= radius
                        and 0 <= x < COLS and 0 <= y < ROWS):
                    yield x, y

    def place_piece(self):
        kind = self.piece.kind
        if kind not in ("bomb", "laser"):
            super().place_piece()
            return

        cx, cy = next(self.piece.cells())
        if kind == "bomb":
            targets = list(self.blast_cells(cx, cy))
        else:
            targets = [(cx, y) for y in range(ROWS)]

        destroyed = 0
        for x, y in targets:
            if self.board[y][x] is not None:
                self.board[y][x] = None
                destroyed += 1
        self.score += 10 * destroyed * self.level
        self.effects.append([kind, cx, cy, 0.0])

    def update(self, dt):
        super().update(dt)
        if not self.paused:
            for effect in self.effects:
                effect[3] += dt
            self.effects = [
                effect for effect in self.effects
                if effect[3] < self.EFFECT_TIME[effect[0]]
            ]

    # --- drawing -----------------------------------------------------------

    def draw_cell(self, surface, rect, kind):
        if kind == "bomb":
            self.draw_bomb(surface, rect)
        elif kind == "laser":
            tile(surface, rect, self.colors["laser"])
            beam = pygame.Rect(0, 0, max(2, rect.width // 6), rect.height - 6)
            beam.center = rect.center
            pygame.draw.rect(surface, "white", beam)
        else:
            tile(surface, rect, self.colors[kind])

    def draw_bomb(self, surface, rect):
        radius = round(rect.width * 0.36)
        cx, cy = rect.centerx, rect.centery + rect.height // 12
        pygame.draw.circle(surface, "#05070d", (cx, cy), radius + 2)
        pygame.draw.circle(surface, self.colors["bomb"], (cx, cy), radius)
        pygame.draw.circle(surface, "#59607a",
                           (cx - radius // 3, cy - radius // 3), max(2, radius // 4))
        fuse_end = (rect.right - 4, rect.top + 3)
        pygame.draw.line(surface, "#c9a46b",
                         (cx + radius // 2, cy - radius + 1), fuse_end, 2)
        flicker = (pygame.time.get_ticks() // 90) % 2
        pygame.draw.circle(surface, "#ffd967" if flicker else "#ff8a3d",
                           fuse_end, 3 if flicker else 2)

    def overlay(self, surface, rect, rgba):
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        layer.fill(rgba)
        surface.blit(layer, rect.topleft)

    def draw_target(self, surface):
        kind = self.piece.kind
        if kind not in ("bomb", "laser"):
            return
        distance = 0
        while self.fits(dy=distance + 1):
            distance += 1
        cx, cy = next(self.piece.cells(dy=distance))

        if kind == "bomb":
            for x, y in self.blast_cells(cx, cy):
                self.overlay(surface, board_rect(x, y), (255, 138, 61, 70))
        else:
            column = pygame.Rect(BOARD.x + cx * CELL, BOARD.y, CELL, BOARD.height)
            self.overlay(surface, column, (255, 90, 209, 55))

    def draw_effects(self, surface):
        for kind, cx, cy, age in self.effects:
            progress = age / self.EFFECT_TIME[kind]
            alpha = round(220 * (1 - progress))
            if kind == "bomb":
                for x, y in self.blast_cells(cx, cy):
                    self.overlay(surface, board_rect(x, y), (255, 217, 103, alpha))
                center = board_rect(cx, cy).center
                radius = round(CELL * (0.5 + (self.BLAST_RADIUS + 0.6) * progress))
                ring = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(ring, (255, 245, 207, alpha),
                                   (radius + 2, radius + 2), radius, 4)
                surface.blit(ring, (center[0] - radius - 2, center[1] - radius - 2))
            else:
                width = max(2, round(CELL * (1 - progress)))
                beam = pygame.Rect(0, BOARD.y, width, BOARD.height)
                beam.centerx = board_rect(cx, 0).centerx
                self.overlay(surface, beam, (255, 200, 240, alpha))

    def draw_extra(self, surface):
        if self.defeat is None and not self.won:
            self.draw_target(surface)
        self.draw_effects(surface)

        text(surface, "SPECIAL BLOCKS", 24, (52, 424), MINT)
        legend = (
            ("bomb", "Bomb  blasts nearby"),
            ("laser", "Laser  clears a column"),
            ("dot", "Dot  plugs a gap"),
        )
        for index, (kind, label) in enumerate(legend):
            y = 456 + index * 28
            self.draw_cell(surface, pygame.Rect(52, y, 18, 18), kind)
            text(surface, label, 20, (80, y + 2), MUTED)

        color = RED if self.level >= 2 else MUTED
        text(surface, "Level 2+: tricky pieces", 20, (52, 546), color)


def star_points(cx, cy, radius):
    points = []
    for index in range(10):
        r = radius if index % 2 == 0 else radius * 0.45
        angle = -math.pi / 2 + index * math.pi / 5
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return points


def draw_star(surface, center, radius, filled):
    points = star_points(*center, radius)
    if filled:
        pygame.draw.polygon(surface, "#ffd967", points)
    pygame.draw.polygon(surface, "#cf891b" if filled else BORDER, points, 2)


class BuildMode(ClassicMode):
    """Fill the outlined shape at the bottom of the board.

    Blocks outside the outline are waste. Early levels allow some waste and
    keep feeding random pieces after the planned ones, so mistakes can be
    fixed. The last levels are exact puzzles: a fixed set of pieces and no
    waste at all. Every piece list below was checked with a solver, so each
    level can be finished with straight drops.
    """

    title = "BUILD MODE"
    route = "build"
    CLEAR_TIME = 1.8

    # name, shape (bottom of the board), planned pieces, waste allowed
    LEVELS = (
        ("BRICK", ("...####...",
                   "...####..."), ("L", "L"), 12),
        ("WALL", (".########.",
                  ".########."), ("O", "J", "L", "I"), 10),
        ("STEPS", (".##.......",
                   ".####.....",
                   ".######...",
                   ".########."), ("I", "O", "J", "S", "J"), 8),
        ("PYRAMID", ("....##....",
                     "...####...",
                     "..######..",
                     ".########."), ("O", "T", "Z", "T", "S"), 6),
        ("CUP", ("..##..##..",
                 "..##..##..",
                 "..######..",
                 "..######.."), ("L", "I", "J", "J", "L"), 4),
        ("HEART", ("..##..##..",
                   ".########.",
                   "..######..",
                   "...####...",
                   "....##...."), ("O", "T", "T", "I", "Z", "S"), 0),
        ("ROCKET", ("....##....",
                    "...####...",
                    "...####...",
                    "..######..",
                    "..##..##.."), ("O", "S", "O", "Z", "O"), 0),
    )
    level_count = len(LEVELS)
    retry_stage = 0  # set when you press R after losing, so you keep your level

    def __init__(self):
        # ClassicMode.__init__ would spawn a random piece before the level
        # is loaded, so the shared fields are set up here instead.
        self.lines = 0
        self.score = 0
        self.paused = False
        self.won = False
        self.victory = None
        self.repeat_time = 0.0
        self.stars = 0
        self.stage = BuildMode.retry_stage
        BuildMode.retry_stage = 0
        self.start_stage()

    def start_stage(self):
        name, rows, pieces, waste = self.LEVELS[self.stage]
        top = ROWS - len(rows)
        self.stage_name = name
        self.target = frozenset(
            (x, top + row)
            for row, line in enumerate(rows)
            for x, char in enumerate(line)
            if char == "#"
        )
        self.waste_limit = waste
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.queue = deque(pieces)
        self.held = None
        self.can_hold = True
        self.fall_time = 0.0
        self.defeat = None
        self.repeat_key = None
        self.stage_clear = None
        self.stage_stars = 0
        self.stage_start_score = self.score
        self.spawn()

    # --- rules -------------------------------------------------------------

    @property
    def level(self):
        return self.stage + 1

    @property
    def fall_interval(self):
        return 0.95 * 0.92 ** self.stage

    @property
    def exact(self):
        return self.waste_limit == 0

    @property
    def waste(self):
        return sum(
            1
            for y, row in enumerate(self.board)
            for x, kind in enumerate(row)
            if kind and (x, y) not in self.target
        )

    @property
    def complete(self):
        return all(self.board[y][x] for x, y in self.target)

    def new_bag(self):
        if self.exact:
            return []
        return super().new_bag()

    def spawn(self, kind=None):
        if kind is None and not self.queue:
            if not self.exact:
                self.queue.extend(self.new_bag())
            elif self.held is not None:
                kind, self.held = self.held, None
            else:
                self.defeat = DefeatAnimation()  # out of pieces
                return
        super().spawn(kind)

    def lock(self):
        if self.stage_clear is not None:
            return
        self.place_piece()
        self.can_hold = True

        waste = self.waste
        if waste > self.waste_limit:
            self.defeat = DefeatAnimation()
            return

        if self.complete:
            if waste == 0:
                stars = 3
            elif waste <= self.waste_limit // 2:
                stars = 2
            else:
                stars = 1
            self.stage_stars = stars
            self.stars += stars
            self.score += (500 + 250 * stars) * self.level
            self.stage_clear = self.CLEAR_TIME
            return

        self.spawn()

    def update(self, dt):
        if self.stage_clear is not None and not self.won:
            self.stage_clear -= dt
            if self.stage_clear <= 0:
                if self.stage + 1 < len(self.LEVELS):
                    self.stage += 1
                    self.start_stage()
                else:
                    self.won = True
                    rows = sorted({y for _, y in self.target})
                    self.victory = WinAnimation(rows)
            return
        super().update(dt)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "menu"
            if self.stage_clear is not None and not self.won:
                return
            if event.key == pygame.K_r:
                if self.defeat is not None and self.defeat.finished:
                    BuildMode.retry_stage = self.stage
                    return self.route
                if not (self.won or self.defeat or self.paused):
                    self.score = self.stage_start_score
                    self.start_stage()
                    return
        return super().handle_event(event)

    # --- drawing -----------------------------------------------------------

    def stats(self):
        return (
            ("SCORE", f"{self.score:,}"),
            ("LEVEL", f"{self.level:02} / {self.level_count}"),
            ("WASTE", f"{self.waste} / {self.waste_limit}"),
        )

    def draw_extra(self, surface):
        active = self.defeat is None and not self.won and self.stage_clear is None
        piece_cells = set(self.piece.cells()) if active else set()

        for x, y in self.target:
            if self.board[y][x] is None and (x, y) not in piece_cells:
                pygame.draw.rect(surface, "#3f8f7a", board_rect(x, y).inflate(-4, -4), 2)

        for y, row in enumerate(self.board):
            for x, kind in enumerate(row):
                if kind and (x, y) not in self.target:
                    rect = board_rect(x, y).inflate(-8, -8)
                    pygame.draw.line(surface, RED, rect.topleft, rect.bottomright, 3)
                    pygame.draw.line(surface, RED, rect.bottomleft, rect.topright, 3)

        text(surface, self.stage_name, 26, (52, 424), MINT)
        text(surface, "Fill the outline", 20, (52, 454), MUTED)
        if self.exact:
            text(surface, "Exact fit: no waste!", 20, (52, 480), RED)
            left = len(self.queue) + (self.held is not None)
            text(surface, f"Pieces left: {left}", 20, (52, 506), MUTED)
        else:
            text(surface, f"Waste allowed: {self.waste_limit}", 20, (52, 480), MUTED)
        text(surface, f"Stars  {self.stars} / {3 * self.level_count}", 20, (52, 540), MUTED)
        text(surface, "R  Restart level", 20, (52, 566), MUTED)

        if self.stage_clear is not None and not self.won:
            box = pygame.Rect(BOARD.x - 10, HEIGHT // 2 - 80, BOARD.width + 20, 140)
            pygame.draw.rect(surface, PANEL, box)
            pygame.draw.rect(surface, MINT, box, 2)
            text(surface, "SHAPE COMPLETE!", 34, (box.centerx, box.y + 32),
                 MINT, centered=True)
            for index in range(3):
                center = (box.centerx + (index - 1) * 52, box.y + 86)
                draw_star(surface, center, 20, index < self.stage_stars)


# --- GeoDrop mode ---

GOLD = "#ffd967"

# Longitude, latitude
OUTLINE = [
    (9.5942, 47.5251),
    (9.6329, 47.3476),
    (9.4800, 47.1028),
    (9.9324, 46.9207),
    (10.4427, 46.8935),
    (10.3634, 46.4836),
    (9.9228, 46.3149),
    (9.1829, 46.4402),
    (8.9663, 46.0369),
    (8.4900, 46.0052),
    (8.3166, 46.1636),
    (7.7560, 45.8245),
    (7.2739, 45.7769),
    (6.8436, 45.9911),
    (6.5001, 46.4297),
    (6.0226, 46.2730),
    (6.0374, 46.7258),
    (6.7687, 47.2877),
    (6.7366, 47.5418),
    (7.1922, 47.4498),
    (7.4668, 47.6206),
    (8.3173, 47.6136),
    (8.5226, 47.8308)
]


@dataclass(frozen=True)
class Landmark:
    name: str
    lat: float
    lon: float
    kind: str = "city"


REFERENCES = [
    Landmark("Bern", 46.948, 7.447),
    Landmark("Zurich", 47.377, 8.542),
    Landmark("Geneva", 46.204, 6.143),
    Landmark("Lugano", 46.004, 8.951),
    Landmark("Basel", 47.559, 7.589),
    Landmark("Chur", 46.850, 9.532),
    Landmark("Lucerne", 47.050, 8.309),
    Landmark("Sion", 46.234, 7.360)
]

LANDMARKS = [
    Landmark("Matterhorn", 45.976, 7.658, "mountain"),
    Landmark("Eiger", 46.577, 8.005, "mountain"),
    Landmark("Pilatus", 46.979, 8.253, "mountain"),
    Landmark("Santis", 47.249, 9.343, "mountain"),
    Landmark("Piz Bernina", 46.383, 9.908, "mountain"),
    Landmark("Rhine Falls", 47.678, 8.615, "sight"),
    Landmark("Lausanne", 46.520, 6.633),
    Landmark("Interlaken", 46.686, 7.863),
    Landmark("Davos", 46.802, 9.836),
    Landmark("St. Moritz", 46.498, 9.838),
    Landmark("Neuchatel", 46.992, 6.930),
    Landmark("Fribourg", 46.806, 7.162),
    Landmark("St. Gallen", 47.424, 9.376),
    Landmark("Bellinzona", 46.195, 9.023),
    Landmark("Gotthard Pass", 46.557, 8.565, "sight"),
    Landmark("Chillon Castle", 46.414, 6.927, "sight"),
    Landmark("Zermatt", 46.021, 7.749),
    Landmark("Engelberg", 46.821, 8.404),
    Landmark("Aletsch Glacier", 46.45, 8.05, "sight"),
    Landmark("Appenzell", 47.331, 9.409)
]

ROUND_SIZE = 10


# name, grid size, reference count, target hints, fall interval
DIFFICULTIES = [
    ("Easy", 40, 8, True, 1.0),
    ("Medium", 30, 4, False, 0.6),
    ("Hard", 20, 0, False, 0.3)
]


# Simplified river paths (latitude, longitude)
RIVERS = {
    "Aare": [
        (46.57, 8.27),
        (46.73, 8.04),
        (46.69, 7.86),
        (46.76, 7.63),
        (46.95, 7.45),
        (47.13, 7.25),
        (47.21, 7.53),
        (47.39, 8.04),
        (47.60, 8.23)
    ],
    "Rhine": [
        (46.82, 9.41),
        (46.95, 9.55),
        (47.16, 9.48),
        (47.40, 9.65),
        (47.50, 9.53),
        (47.67, 9.17),
        (47.66, 8.86),
        (47.70, 8.63),
        (47.57, 8.23),
        (47.56, 7.59)
    ],
    "Rhone": [
        (46.57, 8.38),
        (46.44, 8.17),
        (46.32, 7.99),
        (46.23, 7.36),
        (46.10, 7.07),
        (46.35, 6.89),
        (46.45, 6.55),
        (46.20, 6.15)
    ],
    "Ticino": [
        (46.53, 8.61),
        (46.49, 8.79),
        (46.34, 8.94),
        (46.19, 9.02),
        (46.15, 8.90)
    ]
}

RIVER_COLOR = "#53a6df"


class GeoDrop:
    route = "geodrop"

    #  Initialization

    def __init__(self):
        self.state = "difficulty"
        self.selected = 0
        self.area = pygame.Rect(22, 134, 788, 458)

        self.score = 0
        self.index = 0
        self.paused = False
        self.fall_time = 0.0
        self.move_time = 0.0
        self.results = []

        # converting swiss border into coordinates
        self.border = []

        for lon, lat in OUTLINE:
            self.border.append(self.project(lat, lon))


    # coordinate conversion

    def project(self, lat, lon):
        # Approx geographical projection
        x = self.area.centerx + (lon - 8.23) * 110
        y = self.area.centery - (lat - 46.8) * 160

        return round(x), round(y)


    def to_grid(self, lat, lon):
        x, y = self.project(lat, lon)

        col = (x - self.area.left) // self.grid_size
        row = (y - self.area.top) // self.grid_size

        return col, row


    def cell_rect(self, col, row):
        x = self.area.left + col * self.grid_size
        y = self.area.top + row * self.grid_size

        return pygame.Rect(
            x, y,
            self.grid_size,
            self.grid_size
        )


    # new round:

    def start(self, difficulty):
        self.selected = difficulty

        (
            self.difficulty,
            self.grid_size,
            count,
            self.show_targets,
            self.fall_interval
        ) = DIFFICULTIES[difficulty]

        self.cols = self.area.width // self.grid_size
        self.rows = self.area.height // self.grid_size

        self.references = REFERENCES[:count]

        # Seven normal landmarks, three rivers
        landmarks = random.sample(LANDMARKS, ROUND_SIZE - 3)

        self.questions = []

        for landmark in landmarks:
            self.questions.append(landmark)

        river_names = random.sample(list(RIVERS), 3)

        for name in river_names:
            self.questions.append(
                Landmark(name, 0, 0, "river")
            )

        random.shuffle(self.questions)

        self.score = 0
        self.index = 0
        self.results = []
        self.paused = False
        self.fall_time = 0.0
        self.move_time = 0.0

        self.spawn()


    # river shapes

    def river_cells(self, name):
        cells = []

        for lat, lon in RIVERS[name]:
            col, row = self.to_grid(lat, lon)

            if len(cells) == 0:
                cells.append((col, row))
                continue

            # Connect this location to the previous one
            x, y = cells[-1]

            while x != col or y != row:

                if x < col:
                    x += 1
                elif x > col:
                    x -= 1

                if (x, y) not in cells:
                    cells.append((x, y))

                if y < row:
                    y += 1
                elif y > row:
                    y -= 1

                if (x, y) not in cells:
                    cells.append((x, y))

            # keep the current endpoint for the next segment
            if cells[-1] != (col, row):
                cells.append((col, row))

        # remove repeated cells
        unique_cells = []

        for cell in cells:
            if cell not in unique_cells:
                unique_cells.append(cell)

        return unique_cells


    def target_cells(self, landmark):
        if landmark.kind == "river":
            return self.river_cells(landmark.name)

        col, row = self.to_grid(
            landmark.lat,
            landmark.lon
        )

        return [(col, row)]


    # spawn a new piece

    def spawn(self):
        if self.index >= len(self.questions):
            self.state = "finished"
            return

        self.current = self.questions[self.index]

        # find correct position of piece
        self.target = self.target_cells(self.current)

        self.target_col = min(col for col, row in self.target)
        self.target_row = min(row for col, row in self.target)

        # express shape (relative to top left corner)
        self.shape = []

        for col, row in self.target:
            self.shape.append((
                col - self.target_col,
                row - self.target_row
            ))

        self.piece_width = max(
            col for col, row in self.shape
        ) + 1

        self.piece_height = max(
            row for col, row in self.shape
        ) + 1

        # spawn at top, approximately centered
        self.col = (self.cols - self.piece_width) // 2
        self.row = 0

        self.fall_time = 0.0
        self.move_time = 0.0
        self.state = "falling"


    # movement

    def move(self, direction):
        new_col = self.col + direction

        # Make sure the entire piece stays inside the grid
        if new_col >= 0:
            if new_col + self.piece_width <= self.cols:
                self.col = new_col


    def move_down(self):
        self.row += 1

        # Missing the placement gives zero points
        if self.row + self.piece_height > self.rows:
            self.place(missed=True)


    def current_cells(self):
        cells = []

        for col, row in self.shape:
            cells.append((
                self.col + col,
                self.row + row
            ))

        return cells


    # placement and scoring:

    def place(self, missed=False):
        if self.state != "falling":
            return

        if missed:
            points = 0
            distance = None
            guess = []

        else:
            dx = self.col - self.target_col
            dy = self.row - self.target_row

            distance = math.sqrt(dx**2 + dy**2)

            points = max(
                0,
                round(100 - 25 * distance)
            )

            guess = self.current_cells()

        self.score += points

        self.results.append((
            self.current,
            guess,
            distance,
            points
        ))

        self.state = "feedback"
        self.feedback_time = 1.8


    def next_landmark(self):
        self.index += 1
        self.spawn()


    # keyboard and mouse:

    def option_rect(self, index):
        return pygame.Rect(
            166,
            224 + 91 * index,
            500,
            74
        )


    def handle_event(self, event):

        # pause if window loses focus
        if event.type == pygame.WINDOWFOCUSLOST:
            if self.state in ("falling", "feedback"):
                self.paused = True

        # Mouse choosing of difficulty
        if self.state == "difficulty":
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    for i in range(len(DIFFICULTIES)):
                        if self.option_rect(i).collidepoint(event.pos):
                            self.start(i)
                            return

        if event.type != pygame.KEYDOWN:
            return

        key = event.key

        if key == pygame.K_ESCAPE:
            return "menu"

        # Difficulty selection
        if self.state == "difficulty":

            if key == pygame.K_UP:
                self.selected = (
                    self.selected - 1
                ) % len(DIFFICULTIES)

            elif key == pygame.K_DOWN:
                self.selected = (
                    self.selected + 1
                ) % len(DIFFICULTIES)

            elif key == pygame.K_RETURN:
                self.start(self.selected)

            return

        # End-of-round controls
        if self.state == "finished":

            if key == pygame.K_r:
                self.state = "difficulty"

            elif key == pygame.K_RETURN:
                return "menu"

            return

        # pause
        if key == pygame.K_p:
            self.paused = not self.paused
            return

        if self.paused:
            return

        # control the falling piece
        if self.state == "falling":

            if key == pygame.K_LEFT:
                self.move(-1)
                self.move_time = 0.18

            elif key == pygame.K_RIGHT:
                self.move(1)
                self.move_time = 0.18

            elif key == pygame.K_DOWN:
                self.move_down()
                self.fall_time = 0.0

            elif key == pygame.K_RETURN:
                self.place()

            elif key == pygame.K_SPACE:
                self.place()


    # updating the game

    def update(self, dt):
        if self.paused:
            return

        if self.state == "feedback":
            self.feedback_time -= dt

            if self.feedback_time <= 0:
                self.next_landmark()

        elif self.state == "falling":

            keys = pygame.key.get_pressed()

            # allow holding left/right
            self.move_time -= dt

            if self.move_time <= 0:

                if keys[pygame.K_LEFT]:
                    self.move(-1)
                    self.move_time = 0.10

                elif keys[pygame.K_RIGHT]:
                    self.move(1)
                    self.move_time = 0.10

            # automatic falling
            self.fall_time += dt

            interval = self.fall_interval

            # holding down speeds up the piece
            if keys[pygame.K_DOWN]:
                interval = interval / 3

            if self.fall_time >= interval:
                self.fall_time -= interval
                self.move_down()


    # Drawing individual cells

    def draw_cells(self, surface, cells, color, filled=True):

        for col, row in cells:
            if 0 <= col < self.cols and 0 <= row < self.rows:

                rect = self.cell_rect(col, row)

                if filled:
                    tile(surface, rect, color)

                else:
                    pygame.draw.rect(
                        surface,
                        color,
                        rect.inflate(-4, -4),
                        2
                    )


    # Drawing reference cities

    def marker(self, surface, landmark, color):
        x, y = self.project(
            landmark.lat,
            landmark.lon
        )

        pygame.draw.circle(surface, BG, (x, y), 6)
        pygame.draw.circle(surface, color, (x, y), 4)

        text(
            surface,
            landmark.name,
            19,
            (x, y - 13),
            color,
            centered=True
        )


    #  Drawing the map

    def draw_map(self, surface):

        # Background
        pygame.draw.rect(
            surface,
            "#0b0f1c",
            self.area
        )

        # Swiss outline
        pygame.draw.polygon(
            surface,
            "#253749",
            self.border
        )

        # Grid boundaries
        grid_right = (
            self.area.left + self.cols * self.grid_size
        )

        grid_bottom = (
            self.area.top + self.rows * self.grid_size
        )

        # Vertical grid lines
        for col in range(self.cols + 1):

            x = self.area.left + col * self.grid_size

            pygame.draw.line(
                surface,
                "#354558",
                (x, self.area.top),
                (x, grid_bottom),
                1
            )

        # Horizontal grid lines
        for row in range(self.rows + 1):

            y = self.area.top + row * self.grid_size

            pygame.draw.line(
                surface,
                "#354558",
                (self.area.left, y),
                (grid_right, y),
                1
            )

        # Draw the country border above the grid
        pygame.draw.lines(
            surface,
            MUTED,
            True,
            self.border,
            2
        )

        # show unlabeled target squares in easy mode
        if self.show_targets:

            for landmark in self.questions[len(self.results):]:

                cells = self.target_cells(landmark)

                self.draw_cells(
                    surface,
                    cells,
                    GOLD,
                    filled=False
                )

        # Show locations revealed in previous rounds
        for landmark, guess, distance, points in self.results:

            cells = self.target_cells(landmark)

            if landmark.kind == "river":

                self.draw_cells(
                    surface,
                    cells,
                    RIVER_COLOR
                )

            else:

                self.draw_cells(
                    surface,
                    cells,
                    MINT,
                    filled=False
                )

                self.marker(surface, landmark, MINT)

        # Show reference cities
        for landmark in self.references:
            self.marker(surface, landmark, MUTED)

        pygame.draw.rect(
            surface,
            BORDER,
            self.area,
            2
        )


    #  Difficulty menu

    def draw_difficulty(self, surface):

        text(
            surface, "GEODROP", 72,
            (416, 83), MINT, centered=True
        )

        text(
            surface,
            "How well do you know Switzerland?",
            28, (416, 145),
            WHITE, centered=True
        )

        text(
            surface,
            "Choose your difficulty",
            24, (416, 190),
            MUTED, centered=True
        )

        descriptions = [
            "Large squares, 8 cities and target hints",
            "Medium squares, 4 reference cities",
            "Small squares, no hints and faster falling"
        ]

        for i in range(len(DIFFICULTIES)):

            name = DIFFICULTIES[i][0]
            rect = self.option_rect(i)

            pygame.draw.rect(surface, PANEL, rect)

            if i == self.selected:
                color = MINT
            else:
                color = BORDER

            pygame.draw.rect(
                surface, color, rect, 2
            )

            text(
                surface, name.upper(), 30,
                (rect.centerx, rect.y + 22),
                WHITE, centered=True
            )

            text(
                surface, descriptions[i], 21,
                (rect.centerx, rect.y + 51),
                MUTED, centered=True
            )

        text(
            surface,
            "Up / Down + Enter  |  Click  |  Esc Menu",
            22, (416, 560),
            MUTED, centered=True
        )


    #Drawing the falling piece

    def draw_piece(self, surface):

        if self.current.kind == "river":
            color = RIVER_COLOR

        elif self.current.kind == "mountain":
            color = "#ffac66"

        else:
            color = GOLD

        cells = self.current_cells()

        self.draw_cells(surface, cells, color)

        # Display the landmark name above the piece
        rect = self.cell_rect(
            self.col,
            self.row
        )

        label_x = (
            rect.left
            + self.piece_width * self.grid_size // 2
        )

        label_y = max(
            self.area.top + 12,
            rect.top - 13
        )

        text(
            surface,
            self.current.name,
            23,
            (label_x, label_y),
            WHITE,
            centered=True
        )


    #  Feedback after placement

    def draw_feedback(self, surface):

        landmark, guess, distance, points = self.results[-1]

        target = self.target_cells(landmark)

        # Correct location in green
        self.draw_cells(
            surface,
            target,
            MINT,
            filled=False
        )

        # incorrect guessed cells in red
        for cell in guess:
            if cell not in target:
                self.draw_cells(
                    surface,
                    [cell],
                    RED,
                    filled=False
                )

        if distance is None:
            message = "Missed!  +0 points"

        elif distance == 0:
            message = "Perfect placement!  +100 points"

        else:
            message = (
                f"{distance:.1f} squares away"
                f"   |   +{points} points"
            )

        if points > 0:
            color = MINT
        else:
            color = RED

        text(
            surface,
            message,
            30,
            (416, 618),
            color,
            centered=True
        )


    #  Drawing the complete game

    def draw(self, surface):

        surface.fill(BG)

        if self.state == "difficulty":
            self.draw_difficulty(surface)
            return

        text(
            surface,
            "GEODROP / " + self.difficulty.upper(),
            31,
            (24, 20),
            MINT
        )

        text(
            surface,
            f"SCORE  {self.score} / {ROUND_SIZE * 100}",
            27,
            (550, 22),
            WHITE
        )

        self.draw_map(surface)

        # End-of-round screen
        if self.state == "finished":

            text(
                surface,
                "ROUND COMPLETE",
                56, (416, 86),
                MINT, centered=True
            )

            text(
                surface,
                f"Final score: {self.score} / {ROUND_SIZE * 100}",
                30, (416, 619),
                WHITE, centered=True
            )

            text(
                surface,
                "R New round  |  Enter / Esc Menu",
                22, (416, 652),
                MUTED, centered=True
            )

            return

        # Current question
        text(
            surface,
            f"{self.index + 1} / {ROUND_SIZE}"
            f"   |   Find: {self.current.name}",
            32, (24, 70),
            WHITE
        )

        text(
            surface,
            self.current.kind.upper(),
            22, (650, 80),
            MUTED
        )

        if self.state == "falling":

            self.draw_piece(surface)

            text(
                surface,
                "Left / Right: move   Down: faster   Enter: place",
                24, (416, 618),
                WHITE, centered=True
            )

        elif self.state == "feedback":

            self.draw_feedback(surface)

        text(
            surface,
            "P Pause   |   Esc Menu",
            21, (416, 652),
            MUTED, centered=True
        )

        # Pause overlay
        if self.paused:

            rect = pygame.Rect(
                236, 270, 360, 110
            )

            pygame.draw.rect(surface, PANEL, rect)
            pygame.draw.rect(surface, MINT, rect, 2)

            text(
                surface, "PAUSED", 42,
                (416, 303),
                WHITE, centered=True
            )

            text(
                surface, "P to resume", 25,
                (416, 348),
                MUTED, centered=True
            )

class Menu:
    OPTIONS = (
        ("Classic Mode", "classic"),
        ("Snake Attack", "snake1"),
        ("Snake Rush", "snake2"),
        ("Special Mode", "special"),
        ("Build Mode", "build"),
        ("GeoDrop", "geodrop"),
        ("Exit", "exit"),
    )

    def __init__(self):
        self.selected = 0

    def option_rect(self, index):
        return pygame.Rect(WIDTH // 2 - 158, 276 + index * 46, 316, 40)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, (_, destination) in enumerate(self.OPTIONS):
                if self.option_rect(index).collidepoint(event.pos):
                    return destination

        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_UP:
            self.selected = (self.selected - 1) % len(self.OPTIONS)
        elif event.key == pygame.K_DOWN:
            self.selected = (self.selected + 1) % len(self.OPTIONS)
        elif event.key == pygame.K_RETURN:
            return self.OPTIONS[self.selected][1]
        elif event.key == pygame.K_ESCAPE:
            return "exit"

    def update(self, dt):
        pass

    def draw(self, surface):
        surface.fill(BG)
        for y in range(20, HEIGHT, 20):
            pygame.draw.line(surface, "#151a2b", (0, y), (WIDTH, y))
        for x in range(16, WIDTH, 20):
            pygame.draw.line(surface, "#151a2b", (x, 0), (x, HEIGHT))

        blocks = ((0, 1, "I"), (1, 1, "I"), (2, 1, "I"), (3, 1, "I"),
                  (4, 0, "T"), (5, 0, "T"), (6, 0, "T"), (5, 1, "T"))
        for col, row, kind in blocks:
            rect = pygame.Rect(WIDTH // 2 - 84 + col * 24, 112 + row * 24, 24, 24)
            tile(surface, rect, COLORS[kind])

        text(surface, "TETRIX", 106, (WIDTH // 2, 231), MINT, centered=True)
        for index, (title, _) in enumerate(self.OPTIONS):
            rect = self.option_rect(index)
            active = index == self.selected
            pygame.draw.rect(surface, PANEL, rect)
            pygame.draw.rect(surface, MINT if active else BORDER, rect, 2)
            text(surface, title, 32, rect.center, MINT if active else WHITE, centered=True)
            if active:
                x, y = rect.x + 20, rect.centery
                pygame.draw.polygon(surface, MINT, [(x, y - 6), (x, y + 6), (x + 8, y)])

        text(surface, "Click an option or use Up / Down and Enter", 24,
             (WIDTH // 2, HEIGHT - 62), MUTED, centered=True)


MODES = {
    "menu": Menu,
    "classic": ClassicMode,
    "snake1": SnakeAttack,
    "snake2": SnakeRush,
    "special": SpecialMode,
    "build": BuildMode,
    "geodrop": GeoDrop,
}


def main():
    pygame.display.init()
    pygame.font.init()
    voice = VoiceController()
    try:
        surface = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Tetrix")
        clock = pygame.time.Clock()
        mode = Menu()
        voice.start()

        while True:
            dt = min(clock.tick(60) / 1000, 0.05)

            for cmd in voice.get_commands():
                key = VOICE_KEYS[cmd]
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
                pygame.event.post(pygame.event.Event(pygame.KEYUP, key=key))  # KEYUP sonst Auto-Repeat

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                destination = mode.handle_event(event)
                if destination == "exit":
                    return
                if destination is not None:
                    mode = MODES[destination]()

            mode.update(dt)
            mode.draw(surface)
            pygame.display.flip()
    finally:
        voice.stop()
        font.cache_clear()
        pygame.quit()

if __name__ == "__main__":
    main()