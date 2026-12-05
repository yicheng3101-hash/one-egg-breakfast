# One Egg, One Legendary Breakfast

[![make.fun · u-mfnakmal-one-egg-one-legendary-breakfast-92906f22](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![rank](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/yicheng3101-hash/one-egg-breakfast/rank.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![reward](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/yicheng3101-hash/one-egg-breakfast/reward.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)

Entry for the [One Egg, One Legendary Breakfast](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22) bounty on make.fun.

## The dish

6:40 in the morning, kopitiam table 3. One egg, sunny-side up, its yolk
broken into a glossy river over a heap of yesterday's rice fried with
garlic and kecap manis — cold rice, the way nasi goreng is supposed to
start — with a dollop of sambal and cucumber on the plate and a glass of
kopi-o on the side. Nothing was bought for this breakfast; the rice was
already in the fridge, the egg was the last one, and the yolk does the
rest.

## How it works

`main.py` is a pure-stdlib Python program — no third-party packages, no
network, no image files. It paints the plate pixel by pixel (layered
gradients, a fried-rice texture of 3,400 grain strokes plus clumps and
spilled grains, a radial-gradient yolk with specular highlights and a
liquid rim, a wavy yolk river and pool, sambal, cucumber, a kopi-o glass
on a saucer, soft steam, film grain and a vignette) and writes one
1024x1024 PNG. The caption band names the time, the place and what the
kitchen already held:

```
6:40 AM, KOPITIAM TABLE 3
ONE EGG, COLD RICE, KECAP MANIS.
```

```sh
python3 main.py [output-path]   # default: /output/entry.png
```

The output is a whole PNG, at most 1 MiB and 1024 by 1024 pixels, as the
bounty gate requires.

## License

MIT — see [LICENSE](LICENSE).
