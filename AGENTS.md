# PythonASCIINewYearCountdownTerminal Repository Instructions

## Scope

PythonASCIINewYearCountdownTerminal is a single Python script, `countdown.py`, that draws a countdown to the next New Year over a city skyline in a terminal with 24-bit ANSI colour, plus its tests in `test_countdown.py`. It needs Python 3.9 or later, uses only the standard library and has no build step. Do not add third-party packages, a `requirements.txt`, a packaging setup or a curses dependency unless the project owner explicitly asks.

## Behavior contracts

- The simulation is a port of the block between `SIM-START` and `SIM-END` in `ThreeJS/ThreeJSASCIINewYearCountdown/index.html`: same seed, layout and timing. If one changes, change the other. The `test_matches_the_web_page*` tests compare against fixed counts, so a change on the web page alone does not make them fail.
- `SEED` = 2027. The target is 1 January, 00:00 in the computer's local time zone, and the time left is real elapsed time, so daylight saving changes do not shift it.
- `phase(now_ms)` picks the mode: `count`, `final` for the last 10 seconds, and `party` for the first `CELEBRATE_MS` = 60 s of the new year. Confetti starts when `party` begins.
- On a portrait screen with days left, the countdown uses two rows; otherwise one.
- Keys: `T` jumps to 15 s before midnight, `Space` pauses. Option: `--t N` starts N seconds before midnight (0 to 366 days; 0, the default, means the real time).
- A terminal cell is two square pixels, one above the other, drawn with the ramp ` .,:-~=+*vxo%#&W@`. The last line of the terminal is the status line.
- `--frame` prints one plain-text frame and exits 0. The live mode needs a terminal on stdin and stdout; without one it exits 2 with `countdown.py: needs an interactive terminal (use --frame for plain text)`. Bad arguments also exit 2.
- `Q`, `Esc` and `Ctrl-C` exit 0. `SIGTERM` and `SIGHUP` exit 143 and 129. Every one of these restores the terminal first: colours reset, cursor shown, alternate screen left, and the saved terminal mode put back.
- Arrow keys and other escape sequences are ignored, so they do not quit the app.
- The live mode sleeps 1/15 s between frames and follows terminal resizes.
- Keep the current look. Change it only when asked, one part at a time.

## Verification

Run the tests before committing:

```sh
python3 -B -m unittest -v   # 24 tests, about 10 seconds
python3 -B countdown.py --frame   # exit 0, one plain-text frame
```

Run the tests in the foreground. As a shell background job (`&`) the `Ctrl-C` test fails, because background jobs ignore `SIGINT`. The tests drive the live mode in a pseudo-terminal, but they do not judge the look; ask the owner to run `python3 countdown.py` and confirm it.

## Repository safety

- Use `SUDARSHANCHAUDHARI <sunny.sudarshan@gmail.com>` for Git operations.
- Stage files explicitly; do not use `git add .`.
- Never commit `.env*`, credentials, private keys, host-local state, or generated caches.
- Do not add GitHub Actions workflows.
