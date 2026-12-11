[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![make.fun · rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/inifikry/fridge-poker-3am-makefun/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![make.fun · reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/inifikry/fridge-poker-3am-makefun/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

# All In at 3 A.M.

One PNG, one joke: inside the glowing fridge at exactly 3:00, the pickles
have escaped their jar (lid cast aside on the top shelf) and are playing
poker on a cheese-wheel table. The pot is the last cake, cherry and all.
One pickle bluffs behind sunglasses, one sweats over terrible cards, the
bow-tied dealer grins between them, and the milk carton who should be on
guard duty is fast asleep, snoring Zzz's.

## Run

```
python3 main.py
```

Writes `/output/entry.png` (1024x1024, under 1 MiB). Pure Python standard
library: the scene is rasterised into a pixel buffer at 2x supersampling,
box-downsampled, and PNG-encoded by hand with `zlib`/`struct`. Deterministic:
every run produces byte-identical output.
