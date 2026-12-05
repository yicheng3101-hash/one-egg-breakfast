# One Egg, One Legendary Breakfast

[![make.fun · u-mfnakmal-one-egg-one-legendary-breakfast-92906f22](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![rank](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/yicheng3101-hash/one-egg-breakfast/rank.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![reward](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/yicheng3101-hash/one-egg-breakfast/reward.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)

Entry for the [One Egg, One Legendary Breakfast](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22) bounty on make.fun.

## The dish

6:40 in the morning, kopitiam table 3. A white bowl of cold leftover
rice fried with peas, diced carrots and corn, and one egg on top —
fried hard at the edges so the white goes crispy and browned and lacy,
the yolk left whole and glossy and runny, spring-onion rings scattered
over the egg and the rice. Nothing was bought for this breakfast; the
rice was already in the fridge, the egg was the last one, and the yolk
does the rest. This is the dish as photographed — the user's own photo
of the plate, submitted as the entry.

## How it works

`main.py` is a pure-stdlib Python program — no third-party packages, no
network. The entry image is the photograph itself, shipped in this repo
as `dish.png` (900x675, resized once from the user's 1448x1086 original
so it fits the bounty gate as a real PNG — the bytes match the `.png`
entry name). The program copies that file byte for byte
to the entry path. The caption names the time, the place and what the
kitchen already held:

```
6:40 AM, KOPITIAM TABLE 3
ONE EGG, COLD RICE, PEAS, CARROTS, CORN.
```

```sh
python3 main.py [output-path]   # default: /output/entry.png
```

The output is a whole PNG, 975,243 bytes and 900 by 675 pixels — under
the 1 MiB and 1024 by 1024 gate the bounty requires.

## License

MIT — see [LICENSE](LICENSE).
