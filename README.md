# PythonASCIINewYearCountdownTerminal

**Web version:** https://newyearcountdown-three.sudarshantechlabs.com

**Project page:** https://newyearcountdown-py.sudarshantechlabs.com

![License: MIT](https://img.shields.io/badge/license-MIT-green) ![Python 3](https://img.shields.io/badge/python-3-blue) ![Terminal](https://img.shields.io/badge/platform-terminal-black)

> A New Year countdown drawn in coloured ASCII letters in your terminal. Giant digits tick down to midnight under a starry city sky, and at zero the year rolls over in a burst of confetti.

PythonASCIINewYearCountdownTerminal is the terminal twin of [ThreeJSASCIINewYearCountdown](https://github.com/SUDARSHANCHAUDHARI/ThreeJSASCIINewYearCountdown). It counts down to the next 1 January at midnight in your local time, with big block digits over a night skyline, a one-number-at-a-time final ten seconds, and "HAPPY NEW YEAR" with confetti at zero.

## Screenshots

![PythonASCIINewYearCountdownTerminal screenshot 1](screenshots/screenshot-1.jpg)
![PythonASCIINewYearCountdownTerminal screenshot 2](screenshots/screenshot-2.jpg)
![PythonASCIINewYearCountdownTerminal screenshot 3](screenshots/screenshot-3.jpg)
![PythonASCIINewYearCountdownTerminal screenshot 4](screenshots/screenshot-4.jpg)

## Overview

One Python file, standard library only. Each frame is drawn with 24-bit ANSI colour, one letter per terminal cell, picked by brightness from the same 17-step ramp as the three.js version.

## Features

- Counts down to midnight on 1 January in your local time, then rolls on to the next year.
- Big block digits for days, hours, minutes and seconds over a starry night skyline.
- On a tall, narrow terminal the days countdown is drawn on two rows so the digits stay big.
- The last ten seconds count down one big number at a time.
- At zero: "HAPPY NEW YEAR" with the new year and a confetti burst.

## Usage

```sh
git clone https://github.com/SUDARSHANCHAUDHARI/PythonASCIINewYearCountdownTerminal.git
cd PythonASCIINewYearCountdownTerminal
python3 countdown.py
python3 countdown.py --t 15     # start 15 seconds before midnight
python3 countdown.py --frame    # print one plain-text frame and exit
python3 countdown.py --version
```

Tip: a wide terminal (150 columns or more) gives bigger, clearer digits.

## Keys

- `T` jump to 15 seconds before midnight
- `Space` pause
- `Q`, `Esc` or `Ctrl-C` quit

Arrow keys and other keys do nothing. Resize the window any time; the picture follows.

## Requirements

- Python 3.9 or newer (tested on 3.9, 3.11 and 3.15), standard library only. Nothing to install.
- A real terminal on stdin and stdout. Piped or redirected output stops with an error; use `--frame` for that.
- A terminal with truecolor (24-bit) support, such as iTerm2, Kitty, WezTerm or Windows Terminal. The default macOS Terminal.app has no truecolor, so the colours look wrong there.

## Exit codes

- `0` quit with `Q`, `Esc` or `Ctrl-C`, or `--frame` printed
- `2` bad arguments, or not running in a terminal
- `143` / `129` stopped by `SIGTERM` / `SIGHUP`. The terminal is put back first.

## Tests

```sh
python3 -m unittest -v
```

They cover the midnight boundary, time zones and daylight saving, key handling and a real pseudo-terminal run. No network needed.

## License

MIT © 2026 Sudarshan Kishor Chaudhari (SudarshanTechLabs) — see [LICENSE](LICENSE).

---

## About

I'm Sudarshan Kishor Chaudhari, a Senior Quality Engineer, Test Automation specialist, and AI systems builder based in Bangkok, Thailand.

I have 13+ years of experience in software quality engineering, working across SaaS, fintech, gaming, web, mobile, cloud, and digital signage platforms. My background combines hands-on test automation with QA leadership, test strategy, CI/CD, release quality, production investigation, and cross-platform validation.

Alongside my professional QA career, I run [SudarshanTechLabs](https://sudarshantechlabs.com/), my independent engineering and product lab where I design, build, test, and ship software across Android, web, AI, cybersecurity, developer tooling, and cross-platform applications.

### What I work on

- ⚙️ **Quality Engineering & Test Automation** — Playwright, Selenium, Cypress, Appium, API testing, automation frameworks, end-to-end testing, CI/CD, release gates, GitHub Actions, risk-based testing, and production validation
- 🤖 **AI Systems & Automation** — AI agents, multi-agent orchestration, MCP servers, AI-assisted QA, prompt tooling, developer workflows, automation systems, and Claude Code plugins
- 📱 **Mobile & Cross-Platform Applications** — Android applications built with Kotlin and Jetpack Compose, Google Play releases, automated build and publishing pipelines, and cross-platform development spanning iOS, web, Windows, and macOS
- 🌐 **Web Applications & Platforms** — Full-stack applications using Next.js, TypeScript, Firebase, Cloudflare, REST APIs, and modern web infrastructure
- 🛠️ **Developer Tooling & CLI Engineering** — Rust, Python, TypeScript, CLI utilities, multi-repository tooling, build automation, release tooling, and engineering productivity systems
- 🛡️ **Cybersecurity & Observability** — Threat detection, log analysis, security auditing, vulnerability assessment, monitoring, and security-focused developer tools
- 📺 **Digital Signage & Device Platforms** — Content validation, playback testing, device compatibility, production investigation, monitoring, and QA across diverse hardware and operating-system environments

My work sits at the intersection of quality engineering, automation, AI, and software development. I approach products with a QA mindset from the beginning: understanding failure modes, designing for testability, automating repetitive work, and building release confidence into the engineering process.

Through SudarshanTechLabs, I also build products and tools from idea to production, covering architecture, development, testing, CI/CD, release automation, monitoring, and ongoing maintenance.

🌐 [sudarshantechlabs.com](https://sudarshantechlabs.com/) · 💼 [LinkedIn](https://linkedin.com/in/sudarshan-chaudhari) · 🐙 [GitHub](https://github.com/SUDARSHANCHAUDHARI) · ✉️ [sunny.sudarshan@gmail.com](mailto:sunny.sudarshan@gmail.com)
