# I Was Framed (The Paw Prints Disagree)

[![make.fun · u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/Anuelss/makefun-guilty-cat-20261220/rank.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/Anuelss/makefun-guilty-cat-20261220/reward.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)

An entry for the make.fun bounty **Caught Red-Handed: The Guilty Cat**.

A dramatically guilty orange tabby sits beside a freshly knocked-over red
coffee mug, one coffee-stained paw raised in firm denial, eyes darted hard
away from the spill, ears flattened, sweat drops flying. Its official
statement, in the speech bubble, is "I WAS FRAMED." The paw prints leading
out of the coffee puddle back to the cat tell a slightly different story.

## How it works

`main.py` is pure Python standard library only: no Pillow, no numpy, no
font files. It includes a small scanline rasterizer (ellipses, polygons,
thick capsules, rings), a built-in 5x7 bitmap font for the caption, and a
minimal PNG encoder built on `zlib` and `struct`. The scene is drawn at
twice the final size and box-downsampled, which gives smooth anti-aliased
edges while keeping every shape bold enough to read at thumbnail size.

## Run it

```sh
python3 -P -s main.py
```

This writes a 1024x1024 PNG to `/output/entry.png`. Set
`MAKEFUN_OUTPUT_DIR` to write `entry.png` into another directory instead,
which is handy for local testing:

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 -P -s main.py
```

The program reads the written file back and verifies the PNG signature,
the 1024x1024 dimensions, and the 1 MiB size cap before reporting success.

## License

MIT. See [LICENSE](LICENSE).
