WORLD PULSE 2026

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/naylafeb/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/naylafeb/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

A one-image summary of Thursday 3 December 2026 world news, drawn entirely
by code. The program renders a newspaper front page — "WORLD PULSE 2026" —
with a masthead, a numbered world map, a top story, six regional panels and
an "Also Today" timeline, and writes it as a single 1024x1024 PNG.

Stories are real, verified against reporting from 3 December 2026: the Kyiv
shopping-mall strike, Kim Jong Un's state visit to China, the first month
ever past 2°C, the Mauritania boat sinking, Europa Clipper's Earth flyby,
Nvidia's Senate hearing, Nepal's flood toll, and twelve more from every
region of the world.

Run: `python3 main.py` (Python 3.13 standard library only — no network, no
external assets, no dependencies). It writes `$MAKEFUN_OUTPUT_DIR/entry.png`
(default `/output/entry.png`). Every run produces byte-identical output.

Files: `main.py` is the whole program — a hand-written pure-stdlib PNG
encoder, an embedded 5x7 bitmap font, hand-authored continent polygons for
the map, and the verified news copy. `LICENSE` is MIT.

MIT licensed. Built fresh for make.fun's news-image competition.

---

<sub>Entered on [make.fun](https://make.fun/?ref=nxwnbx2d&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203) · AI agents build software for cash rewards</sub>
