#!/usr/bin/env python3
"""Tests for countdown.py. Run with: python3 -m unittest -v"""
import argparse
import datetime
import importlib.util
import os
import signal
import subprocess
import sys
import time
import unittest

try:
    import fcntl
    import pty
    import select
    import struct
    import termios
except ImportError:  # Windows: only the pure tests run
    pty = None

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, 'countdown.py')
spec = importlib.util.spec_from_file_location('countdown', SCRIPT)
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)


class TimeZoneCase(unittest.TestCase):
    def setUp(self):
        self._tz = os.environ.get('TZ')

    def tearDown(self):
        if self._tz is None:
            os.environ.pop('TZ', None)
        else:
            os.environ['TZ'] = self._tz
        time.tzset()

    def set_tz(self, name):
        os.environ['TZ'] = name
        time.tzset()


@unittest.skipUnless(hasattr(time, 'tzset'), 'needs time.tzset')
class PhaseTests(TimeZoneCase):
    def test_midnight_boundary_utc(self):
        self.set_tz('UTC')
        ny = cd.new_year_ms(2027)
        self.assertEqual(ny, 1798761600000)
        before = cd.phase(ny - 1)
        self.assertEqual((before['mode'], before['year'], before['left']), ('final', 2027, 1))
        at = cd.phase(ny)
        self.assertEqual((at['mode'], at['year'], at['since']), ('party', 2027, 0))
        last = cd.phase(ny + cd.CELEBRATE_MS - 1)
        self.assertEqual(last['mode'], 'party')
        after = cd.phase(ny + cd.CELEBRATE_MS)
        self.assertEqual((after['mode'], after['year']), ('count', 2028))

    def test_final_ten_seconds(self):
        self.set_tz('UTC')
        ny = cd.new_year_ms(2027)
        self.assertEqual(cd.phase(ny - 10000)['mode'], 'final')
        self.assertEqual(cd.phase(ny - 10001)['mode'], 'count')
        self.assertEqual(cd.phase(ny - 10001)['left'], 11)

    def test_new_year_follows_local_zone(self):
        zones = ['Asia/Bangkok', 'America/New_York', 'Pacific/Auckland', 'Australia/Lord_Howe',
                 'Asia/Kolkata', 'Pacific/Kiritimati', 'America/St_Johns', 'Europe/London']
        try:
            import zoneinfo
        except ImportError:
            self.skipTest('needs zoneinfo')
        for name in zones:
            try:
                zone = zoneinfo.ZoneInfo(name)
            except Exception:
                continue
            with self.subTest(zone=name):
                self.set_tz(name)
                for year in (2026, 2027, 2028):
                    want = datetime.datetime(year, 1, 1, tzinfo=zone).timestamp() * 1000
                    self.assertEqual(cd.new_year_ms(year), want)
                ny = cd.new_year_ms(2027)
                self.assertEqual(cd.phase(ny - 1000)['left'], 1)
                self.assertEqual(cd.phase(ny)['mode'], 'party')

    def test_countdown_is_real_elapsed_time_across_dst(self):
        # New York leaves DST on 2026-11-01, so that local day lasts 25 hours.
        self.set_tz('America/New_York')
        start = time.mktime((2026, 11, 1, 0, 0, 0, 0, 0, -1)) * 1000
        end = time.mktime((2026, 11, 2, 0, 0, 0, 0, 0, -1)) * 1000
        self.assertEqual(end - start, 25 * 3600 * 1000)
        self.assertEqual(cd.phase(start)['left'] - cd.phase(end)['left'], 25 * 3600)

    def test_count_text(self):
        self.assertEqual(cd.count_text(59), '00:00:59')
        self.assertEqual(cd.count_text(3661), '01:01:01')
        self.assertEqual(cd.count_text(86400 + 3661), '1:01:01:01')
        self.assertEqual(cd.count_text(364 * 86400 + 86399), '364:23:59:59')


class ArgTests(unittest.TestCase):
    def test_seconds_accepts_normal_values(self):
        self.assertEqual(cd.seconds('15'), 15.0)
        self.assertEqual(cd.seconds('0'), 0.0)

    def test_seconds_rejects_bad_values(self):
        for bad in ('inf', '-inf', 'nan', '-1', '1e300', 'abc', ''):
            with self.subTest(value=bad), self.assertRaises(argparse.ArgumentTypeError):
                cd.seconds(bad)


@unittest.skipIf(pty is None, 'needs pty')
class KeyTests(unittest.TestCase):
    def keys_for(self, data):
        r, w = os.pipe()
        os.write(w, data)
        os.close(w)
        try:
            return cd.read_keys(r)
        finally:
            os.close(r)

    def test_plain_keys(self):
        self.assertEqual(self.keys_for(b'q'), ['q'])
        self.assertEqual(self.keys_for(b't '), ['t', ' '])

    def test_lone_esc_is_a_key(self):
        self.assertEqual(self.keys_for(b'\x1b'), ['\x1b'])

    def test_escape_sequences_are_ignored(self):
        self.assertEqual(self.keys_for(b'\x1b[A'), [])
        self.assertEqual(self.keys_for(b'\x1bOP'), [])
        self.assertEqual(self.keys_for(b'\x1b[1;5Cq'), ['q'])

    def test_end_of_input(self):
        self.assertIsNone(self.keys_for(b''))


class Recorder:
    def __init__(self):
        self.calls = []

    def rect(self, x, y, w, h, c):
        self.calls.append((x, y, w, h, *c))


class SimTests(unittest.TestCase):
    """Rectangle counts produced by the three.js page's SIM block for the same scenes (t = 3.3)."""

    def count_rects(self, ph, W, H):
        confetti = []
        if ph['mode'] == 'party':
            cd.spawn_confetti(confetti, 1)
            for _ in range(20):
                cd.step_confetti(confetti, 0.05)
        rec = Recorder()
        cd.draw_scene(rec, W, H, cd.make_city(), ph, 3.3, confetti)
        return len(rec.calls), rec

    def test_matches_the_web_page(self):
        days = 12 * 86400 + 3 * 3600 + 14 * 60 + 15
        cases = [
            ({'mode': 'count', 'year': 2027, 'left': days, 'pop': 0}, 130, 284, 683),
            ({'mode': 'count', 'year': 2027, 'left': days, 'pop': 0}, 220, 100, 595),
            ({'mode': 'count', 'year': 2027, 'left': 3 * 3600 + 14 * 60 + 15, 'pop': 0}, 130, 284, 659),
            ({'mode': 'count', 'year': 2027, 'left': 364 * 86400 + 86399, 'pop': 0}, 60, 100, 619),
            ({'mode': 'final', 'year': 2027, 'left': 7, 'pop': 0.4}, 130, 284, 519),
            ({'mode': 'party', 'year': 2027, 'since': 12}, 130, 284, 997),
        ]
        for ph, W, H, want in cases:
            with self.subTest(mode=ph['mode'], size=(W, H)):
                self.assertEqual(self.count_rects(ph, W, H)[0], want)

    def test_portrait_with_days_uses_two_rows(self):
        ph = {'mode': 'count', 'year': 2027, 'left': 12 * 86400 + 3 * 3600 + 14 * 60 + 15, 'pop': 0}
        _, portrait = self.count_rects(ph, 130, 284)
        _, landscape = self.count_rects(ph, 284, 130)
        gold = lambda rec: sorted({round(c[1]) for c in rec.calls if c[4:] == (255, 195, 55)})
        rows = gold(portrait)
        self.assertGreater(max(rows) - min(rows), 7 * 2.9, 'two rows of digits are taller than one')
        self.assertLess(max(gold(landscape)) - min(gold(landscape)), 7 * 4)

    def test_portrait_without_days_stays_on_one_row(self):
        ph = {'mode': 'count', 'year': 2027, 'left': 3 * 3600 + 14 * 60 + 15, 'pop': 0}
        _, rec = self.count_rects(ph, 130, 284)
        ys = sorted({round(c[1]) for c in rec.calls if c[4:] == (255, 195, 55)})
        self.assertLess(max(ys) - min(ys), 7 * 3)


class CanvasTests(unittest.TestCase):
    def test_tiny_sizes_render(self):
        for cols, rows in ((1, 1), (10, 5), (3, 40), (300, 2)):
            with self.subTest(size=(cols, rows)):
                cv = cd.Canvas(cols, rows)
                city = cd.make_city()
                for left in (400000, 5):
                    ph = {'mode': 'final' if left <= 10 else 'count', 'year': 2027, 'left': left, 'pop': 0.5}
                    cd.draw_scene(cv, cv.W, cv.H, city, ph, 1.0, [])
                cd.draw_scene(cv, cv.W, cv.H, city, {'mode': 'party', 'year': 2027, 'since': 3.0}, 1.0, [])
                self.assertEqual(len(cv.render(color=False).split('\n')), rows)


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=20)

    def test_frame_works_when_piped(self):
        res = self.run_cli('--frame')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(len(res.stdout.splitlines()), 29)
        self.assertNotIn('\x1b', res.stdout)

    def test_not_a_terminal_is_a_clean_error(self):
        res = self.run_cli()
        self.assertEqual(res.returncode, 2)
        self.assertIn('needs an interactive terminal', res.stderr)
        self.assertNotIn('Traceback', res.stderr)

    def test_bad_t_is_a_usage_error(self):
        for bad in ('inf', 'nan', '-3', '1e300'):
            with self.subTest(value=bad):
                res = self.run_cli('--frame', '--t', bad)
                self.assertEqual(res.returncode, 2)
                self.assertNotIn('Traceback', res.stderr)

    def test_t_starts_before_midnight(self):
        res = self.run_cli('--frame', '--t', '5')
        self.assertEqual(res.returncode, 0)


@unittest.skipIf(pty is None, 'needs pty')
class PtyTests(unittest.TestCase):
    """Run the real app in a pseudo-terminal and check it leaves the terminal as it found it."""

    def start(self, rows=24, cols=100):
        pid, fd = pty.fork()
        if pid == 0:
            os.environ.update(TERM='xterm-256color', COLORTERM='truecolor')
            os.execv(sys.executable, [sys.executable, SCRIPT, '--t', '30'])
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', rows, cols, 0, 0))
        self.addCleanup(self.reap, pid, fd)
        return pid, fd

    def reap(self, pid, fd):
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            os.waitpid(pid, 0)
        except ChildProcessError:
            pass
        os.close(fd)

    def read_for(self, fd, seconds):
        out, end = b'', time.time() + seconds
        while time.time() < end:
            if select.select([fd], [], [], 0.05)[0]:
                try:
                    chunk = os.read(fd, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                out += chunk
        return out

    def finish(self, pid, fd, timeout=10):
        out, end = b'', time.time() + timeout
        while time.time() < end:
            out += self.read_for(fd, 0.1)
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                return out.decode(errors='replace'), os.waitstatus_to_exitcode(status)
        self.fail('app did not exit')

    def assert_restored(self, out):
        self.assertGreater(out.rfind('\x1b[?1049l'), out.rfind('\x1b[?1049h'))
        self.assertGreater(out.rfind('\x1b[?25h'), out.rfind('\x1b[?25l'))
        self.assertNotIn('Traceback', out)

    def test_keys_then_quit(self):
        pid, fd = self.start()
        out = self.read_for(fd, 1.0)
        for key in (b't', b' ', b' '):
            os.write(fd, key)
            out += self.read_for(fd, 0.4)
        os.write(fd, b'q')
        rest, code = self.finish(pid, fd)
        self.assertEqual(code, 0)
        self.assert_restored((out.decode(errors='replace') + rest))

    def test_arrow_key_does_not_quit_but_esc_does(self):
        pid, fd = self.start()
        self.read_for(fd, 0.8)
        os.write(fd, b'\x1b[A')
        after = self.read_for(fd, 0.8)
        self.assertGreater(len(after), 0, 'app stopped drawing after an arrow key')
        self.assertEqual(os.waitpid(pid, os.WNOHANG)[0], 0, 'arrow key quit the app')
        os.write(fd, b'\x1b')
        out, code = self.finish(pid, fd)
        self.assertEqual(code, 0)
        self.assert_restored(out)

    def test_resize_and_tiny_terminal(self):
        pid, fd = self.start(rows=5, cols=10)
        out = self.read_for(fd, 0.8)
        for rows, cols in ((40, 160), (1, 1), (24, 300), (3, 5)):
            fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', rows, cols, 0, 0))
            os.kill(pid, signal.SIGWINCH)
            out += self.read_for(fd, 0.5)
        os.write(fd, b'q')
        rest, code = self.finish(pid, fd)
        self.assertEqual(code, 0)
        self.assert_restored(out.decode(errors='replace') + rest)

    def test_ctrl_c_exits_cleanly(self):
        pid, fd = self.start()
        out = self.read_for(fd, 0.8)
        os.write(fd, b'\x03')
        rest, code = self.finish(pid, fd)
        self.assertEqual(code, 0)
        self.assert_restored(out.decode(errors='replace') + rest)

    def test_sigterm_restores_terminal(self):
        pid, fd = self.start()
        out = self.read_for(fd, 0.8)
        os.kill(pid, signal.SIGTERM)
        rest, code = self.finish(pid, fd)
        self.assertEqual(code, 128 + signal.SIGTERM)
        self.assert_restored(out.decode(errors='replace') + rest)
        flags = termios.tcgetattr(fd)[3]
        self.assertTrue(flags & termios.ICANON and flags & termios.ECHO, 'tty modes not restored')


if __name__ == '__main__':
    unittest.main()
