# One Image: A Snowman Waiting in Line for Hot Coffee

[![make.fun](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588)
[![rank](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/m1651/makefun-snowman-coffee-dec21/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/leaderboard)
[![reward](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/m1651/makefun-snowman-coffee-dec21/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588)

A snowman patiently queues behind two bundled-up people at a cosy coffee
stand on a snowy night — coin in twig hand, thought bubble full of steaming
coffee, melt puddle growing beneath him. Worth it.

`main.py` is a pure-stdlib Python renderer (no third-party packages): it
rasterises the scene at 2x, box-downsamples for smooth edges, and writes a
1024x1024 PNG to `/output/entry.png` (falling back to `./output/entry.png`
when `/output` is not writable).

Run it with:

```sh
python3 main.py
```
