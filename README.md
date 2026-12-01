# Tiny Robot Coffee Buddy

[![make.fun](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/Djebrix/tiny-robot-coffee-buddy/rank.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/Djebrix/tiny-robot-coffee-buddy/reward.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

Entry for [Tiny Robot Coffee Buddy Art Jam](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f) on make.fun: one square picture of the cutest tiny robot buddy holding a cup of coffee.

## The picture

A tiny teal robot buddy with a big happy face — wide eyes, raised eyebrows, blush cheeks and a warm smile — holding out a steaming caramel coffee cup with both hands, a little heart on the cup's band. Behind it, a cozy cafe: a sunny window, a shelf with potted plants and books, a wooden floor and a soft rug. Warm cream, caramel, soft orange and teal palette, clean deliberate shapes with tidy edges, so it holds up as a game icon at small size.

## How it works

`main.py` (Python stdlib only — no PIL, no third-party imports) draws the picture onto a pixel buffer with signed-distance shapes (rounded rectangles, circles, ellipses, thick lines, polygons) with 1px anti-aliased edges, encodes it as a PNG with `zlib` + `struct`, and writes exactly one 1024x1024 image to `/output/entry.png` (71,401 bytes, under the 1 MiB cap). The output is fully deterministic: two runs produce byte-identical PNGs.

Run it with:

```sh
python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).
