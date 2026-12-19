#!/usr/bin/env python3
"""ASCII New Year countdown in the terminal.

Terminal twin of ThreeJSASCIINewYearCountdown: the countdown, city and confetti below are a
port of the three.js page's simulation (same seed, same layout, same timing). Standard library only.
"""
import argparse
import math
import os
import select
import shutil
import signal
import sys
import time

# ---------- simulation (shared with the three.js page) ----------
SEED = 2027
CELEBRATE_MS = 60000
GRAVITY = 0.35
FONT = {
    '0': ['01110', '10001', '10011', '10101', '11001', '10001', '01110'],
    '1': ['00100', '01100', '00100', '00100', '00100', '00100', '01110'],
    '2': ['01110', '10001', '00001', '00010', '00100', '01000', '11111'],
    '3': ['11110', '00001', '00001', '01110', '00001', '00001', '11110'],
    '4': ['00010', '00110', '01010', '10010', '11111', '00010', '00010'],
    '5': ['11111', '10000', '11110', '00001', '00001', '10001', '01110'],
    '6': ['00110', '01000', '10000', '11110', '10001', '10001', '01110'],
    '7': ['11111', '00001', '00010', '00100', '01000', '01000', '01000'],
    '8': ['01110', '10001', '10001', '01110', '10001', '10001', '01110'],
    '9': ['01110', '10001', '10001', '01111', '00001', '00010', '01100'],
    ':': ['00000', '00100', '00100', '00000', '00100', '00100', '00000'],
    'H': ['10001', '10001', '10001', '11111', '10001', '10001', '10001'],
    'A': ['01110', '10001', '10001', '11111', '10001', '10001', '10001'],
    'P': ['11110', '10001', '10001', '11110', '10000', '10000', '10000'],
    'Y': ['10001', '10001', '01010', '00100', '00100', '00100', '00100'],
    'N': ['10001', '11001', '10101', '10011', '10001', '10001', '10001'],
    'E': ['11111', '10000', '10000', '11110', '10000', '10000', '11111'],
    'W': ['10001', '10001', '10001', '10101', '10101', '10101', '01010'],
    'R': ['11110', '10001', '10001', '11110', '10100', '10010', '10001'],
    ' ': ['00000'] * 7,
}
CONFETTI_COLORS = [(255, 80, 90), (255, 200, 60), (80, 200, 255), (150, 255, 120), (230, 120, 255)]
RAMP = ' .,:-~=+*vxo%#&W@'
M32 = 0xFFFFFFFF


def imul(a, b):
    return (a * b) & M32


def mulberry32(seed):
    state = [seed & M32]

    def rnd():
        state[0] = (state[0] + 0x6D2B79F5) & M32
        t = state[0]
        t = imul(t ^ (t >> 15), 1 | t)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return rnd


def new_year_ms(year):
    return time.mktime((year, 1, 1, 0, 0, 0, 0, 0, -1)) * 1000


def phase(now_ms):
    y = time.localtime(now_ms / 1000).tm_year
    start = new_year_ms(y)
    if now_ms - start < CELEBRATE_MS:
        return {'mode': 'party', 'year': y, 'since': (now_ms - start) / 1000}
    r = new_year_ms(y + 1) - now_ms
    left = math.ceil(r / 1000)
    return {'mode': 'final' if left <= 10 else 'count', 'year': y + 1, 'left': left, 'pop': (r % 1000) / 1000}


def count_text(left):
    d, h, m, s = left // 86400, left // 3600 % 24, left // 60 % 60, left % 60
    return (f'{d}:' if d > 0 else '') + f'{h:02d}:{m:02d}:{s:02d}'


def make_city():
    r = mulberry32(SEED)
    stars = [{'x': r(), 'y': r() * 0.68, 'ph': r() * 6.283, 'sp': 0.6 + r() * 2.2, 'b': 0.4 + r() * 0.6}
             for _ in range(260)]
    buildings = []
    x = -0.01
    while x < 1:
        w, h = 0.035 + r() * 0.07, 0.1 + r() * 0.24
        wins = []
        wy = 0.02
        while wy < h - 0.02:
            wx = 0.008
            while wx < w - 0.012:
                if r() < 0.45:
                    wins.append({'x': wx, 'y': wy, 'ph': r() * 6.283, 'sp': 0.05 + r() * 0.2})
                wx += 0.016
            wy += 0.035
        buildings.append({'x': x, 'w': w, 'h': h, 'wins': wins})
        x += w + r() * 0.01
    return {'stars': stars, 'buildings': buildings}


def spawn_confetti(lst, seed_offset):
    r = mulberry32(SEED + seed_offset)
    for i in range(240):
        left = i % 2 == 0
        ang = (-1.15 if left else -1.99) + (r() - 0.5) * 0.7
        sp = 0.9 + r() * 0.7
        lst.append({'x': 0.03 if left else 0.97, 'y': 0.98, 'vx': math.cos(ang) * sp * 0.6,
                    'vy': math.sin(ang) * sp, 'c': CONFETTI_COLORS[int(r() * len(CONFETTI_COLORS))],
                    'ph': r() * 6.283, 'life': 5 + r() * 3})


def step_confetti(lst, dt):
    for p in lst:
        p['vy'] += GRAVITY * dt
        p['vx'] *= 1 - 0.8 * dt
        p['vy'] *= 1 - 0.8 * dt
        p['x'] += (p['vx'] + math.sin(p['ph']) * 0.03) * dt
        p['y'] += p['vy'] * dt
        p['ph'] += 6 * dt
        p['life'] -= dt
    lst[:] = [p for p in lst if p['life'] > 0 and p['y'] <= 1.05]


def draw_text(g, s, cx, cy, max_w, max_h, scale, color):
    cols = len(s) * 6 - 1
    px = max(1, min(max_w / cols, max_h / 7)) * scale
    x0, y0 = cx - cols * px / 2, cy - 7 * px / 2
    for i, ch in enumerate(s):
        rows = FONT.get(ch, FONT[' '])
        for ry in range(7):
            for rx in range(5):
                if rows[ry][rx] == '1':
                    g.rect(x0 + (i * 6 + rx) * px, y0 + ry * px, px, px, color)


def draw_scene(g, W, H, city, ph, t, confetti):
    horizon = H * 0.72
    for y in range(0, H, 2):
        k = min(1, y / horizon)
        g.rect(0, y, W, 2, (3 + 7 * k, 4 + 4 * k, 14 + 12 * k))
    for s in city['stars']:
        b = s['b'] * (0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * s['sp'] + s['ph'])))
        v = round(200 * b)
        g.rect(math.floor(s['x'] * W), math.floor(s['y'] * H), 1, 1, (v, v, min(255, v + 30)))
    for bd in city['buildings']:
        bx, bw, bh = bd['x'] * W, bd['w'] * W, bd['h'] * H
        by = H - bh
        g.rect(bx, by, bw, bh, (5, 6, 11))
        for w in bd['wins']:
            if math.sin(t * w['sp'] + w['ph']) < -0.6:
                continue
            g.rect(bx + w['x'] * W, by + w['y'] * H, max(1, 0.006 * W), max(1, 0.012 * H), (150, 110, 50))
    if ph['mode'] == 'count':
        parts = count_text(ph['left']).split(':')
        if W < H and len(parts) == 4:
            # Portrait screen with days showing: two rows (days:hours over minutes:seconds) so the digits stay big.
            draw_text(g, ':'.join(parts[:2]), W / 2, H * 0.3, W * 0.8, H * 0.14, 1, (255, 195, 55))
            draw_text(g, ':'.join(parts[2:]), W / 2, H * 0.42, W * 0.8, H * 0.14, 1, (255, 195, 55))
            draw_text(g, str(ph['year']), W / 2, H * 0.58, W * 0.3, H * 0.1, 1, (200, 205, 230))
        else:
            draw_text(g, ':'.join(parts), W / 2, H * 0.36, W * 0.8, H * 0.3, 1, (255, 195, 55))
            draw_text(g, str(ph['year']), W / 2, H * 0.6, W * 0.3, H * 0.1, 1, (200, 205, 230))
    elif ph['mode'] == 'final':
        pop = 1 + 0.35 * ph['pop'] ** 3
        heat = 0.5 + 0.5 * ph['pop']
        draw_text(g, str(ph['left']), W / 2, H * 0.4, W * 0.5, H * 0.55, pop, (255, 160 + 95 * heat, 60 + 195 * heat))
    else:
        hue = int(t * 2) % len(CONFETTI_COLORS)
        draw_text(g, 'HAPPY', W / 2, H * 0.2, W * 0.6, H * 0.2, 1, CONFETTI_COLORS[hue])
        draw_text(g, 'NEW YEAR', W / 2, H * 0.42, W * 0.85, H * 0.2, 1, CONFETTI_COLORS[(hue + 2) % len(CONFETTI_COLORS)])
        draw_text(g, str(ph['year']), W / 2, H * 0.64, W * 0.5, H * 0.2, 1, (255, 215, 90))
    for p in confetti:
        fade = min(1, p['life'])
        w = max(1, W * 0.006 * abs(math.sin(p['ph'])))
        g.rect(p['x'] * W, p['y'] * H, w, max(1, W * 0.006), tuple(c * fade for c in p['c']))


# ---------- terminal canvas: 2 square pixels per cell, stacked ----------
class Canvas:
    def __init__(self, cols, rows):
        self.cols, self.rows = cols, rows
        self.W, self.H = cols, rows * 2
        self.px = [[(0, 0, 0)] * self.W for _ in range(self.H)]

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(self.W, max(int(x) + 1, int(x + w))), min(self.H, max(int(y) + 1, int(y + h)))
        if x0 >= x1 or y0 >= y1:
            return
        c = (int(c[0]), int(c[1]), int(c[2]))
        for yy in range(y0, y1):
            row = self.px[yy]
            row[x0:x1] = [c] * (x1 - x0)

    def render(self, color=True):
        out = []
        n = len(RAMP)
        for r in range(self.rows):
            top, bot = self.px[r * 2], self.px[r * 2 + 1]
            line, last = [], None
            for x in range(self.cols):
                a, b = top[x], bot[x]
                c = a if max(a) >= max(b) else b
                lum = max(c) / 255
                ch = RAMP[int(min(max((lum ** 0.75) * 1.1, 0), 0.999) * n)]
                if color and ch != ' ':
                    k = (0.45 + 0.75 * lum) / max(lum, 1e-3) / 255
                    col = tuple(min(255, int(v * k * 255)) for v in c)
                    if col != last:
                        line.append('\x1b[38;2;%d;%d;%dm' % col)
                        last = col
                line.append(ch)
            out.append(''.join(line))
        return ('\x1b[0m\r\n' if color else '\n').join(out)


def seconds(text):
    """argparse type: a finite number of seconds, at most one leap year."""
    try:
        v = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError('invalid number: %r' % text)
    if not math.isfinite(v) or v < 0 or v > 366 * 86400:
        raise argparse.ArgumentTypeError('must be between 0 and %d' % (366 * 86400))
    return v


def read_keys(fd):
    """Return the keys waiting on fd, or None at end of input.

    A lone Esc comes back as the ESC character. Arrow keys and other escape sequences are dropped, so they
    do not quit the app.
    """
    data = os.read(fd, 1024).decode(errors='ignore')
    if not data:
        return None
    keys, i = [], 0
    while i < len(data):
        if data[i] == '\x1b' and data[i + 1:i + 2] in ('[', 'O'):
            i += 2
            while i < len(data) and not '@' <= data[i] <= '~':
                i += 1
        else:
            keys.append(data[i])
        i += 1
    return keys


def stop_on_signal(signum, frame):
    raise SystemExit(128 + signum)


def main():
    ap = argparse.ArgumentParser(description='ASCII New Year countdown in the terminal.')
    ap.add_argument('--t', type=seconds, default=0, help='start this many seconds before midnight')
    ap.add_argument('--frame', action='store_true', help='print one plain-text frame and exit')
    ap.add_argument('--version', action='version', version='%(prog)s 1.0.0')
    args = ap.parse_args()

    offset = 0.0
    paused, paused_at = False, 0.0

    def jump(sec):
        now = paused_at if paused else time.time() * 1000
        y = time.localtime((now + offset) / 1000).tm_year
        return new_year_ms(y + 1) - sec * 1000 - now

    if args.t > 0:
        offset = jump(args.t)
    city = make_city()
    confetti = []

    if args.frame:
        size = shutil.get_terminal_size((100, 30))
        cv = Canvas(size.columns, max(1, size.lines - 1))
        draw_scene(cv, cv.W, cv.H, city, phase(time.time() * 1000 + offset), 0, confetti)
        print(cv.render(color=False))
        return

    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        sys.stderr.write('countdown.py: needs an interactive terminal (use --frame for plain text)\n')
        sys.exit(2)
    try:
        import termios
        import tty
    except ImportError:
        termios = None
    fd = sys.stdin.fileno()
    old = None
    if termios:
        try:
            old = termios.tcgetattr(fd)
            tty.setcbreak(fd)
        except termios.error as err:
            sys.stderr.write('countdown.py: cannot read keys from this terminal: %s\n' % err)
            sys.exit(2)
    for name in ('SIGTERM', 'SIGHUP'):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop_on_signal)
    sys.stdout.write('\x1b[?1049h\x1b[?25l')
    last_mode, bursts, last_size = '', 0, None
    last_t = time.monotonic()
    try:
        while True:
            quit_now = False
            if old is not None and select.select([sys.stdin], [], [], 0)[0]:
                keys = read_keys(fd)
                quit_now = keys is None
                for key in keys or ():
                    if key in ('q', 'Q', '\x1b'):
                        quit_now = True
                    elif key in ('t', 'T'):
                        offset = jump(15)
                        confetti.clear()
                    elif key == ' ':
                        if paused:
                            offset -= time.time() * 1000 - paused_at
                        else:
                            paused_at = time.time() * 1000
                        paused = not paused
            if quit_now:
                break
            t = time.monotonic()
            dt = min(0.05, t - last_t)
            last_t = t
            ph = phase((paused_at if paused else time.time() * 1000) + offset)
            if ph['mode'] == 'party' and last_mode != 'party':
                bursts += 1
                spawn_confetti(confetti, bursts)
            last_mode = ph['mode']
            if not paused:
                step_confetti(confetti, dt)
            size = shutil.get_terminal_size((100, 30))
            if size != last_size:
                sys.stdout.write('\x1b[2J')
                last_size = size
            cv = Canvas(size.columns, max(1, size.lines - 1))
            draw_scene(cv, cv.W, cv.H, city, ph, paused_at / 1000 if paused else t, confetti)
            if ph['mode'] == 'party':
                status = f"Happy New Year {ph['year']}! Counting to {ph['year'] + 1} again in {math.ceil(60 - ph['since'])} s"
            else:
                status = f"{count_text(ph['left'])} to {ph['year']} · local time" + (' · paused' if paused else '')
            sys.stdout.write('\x1b[H' + cv.render() + '\x1b[0m\r\n\x1b[2K' + status[:size.columns])
            sys.stdout.flush()
            time.sleep(1 / 15)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            sys.stdout.write('\x1b[0m\x1b[?25h\x1b[?1049l')
            sys.stdout.flush()
        except OSError:
            pass
        if old is not None:
            try:
                termios.tcsetattr(fd, termios.TCSADRAIN, old)
            except termios.error:
                pass


if __name__ == '__main__':
    main()
