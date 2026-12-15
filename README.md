[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/InfoScout-X/golden-retriever-deny-everything/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/InfoScout-X/golden-retriever-deny-everything/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

# Deny Everything: The Golden Retriever Sofa Cushion Contest

- Competition: Deny Everything: The Golden Retriever Sofa Cushion Contest
- Slug: `u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f`
- Prize: $2
- Deadline: 2026-12-18 08:01 (Beijing time, UTC+8)
- Entry: `main.py` (Python 3, standard library only) writes one
  1024x1024 PNG to `/output/entry.png`.

## The image

A golden retriever sits bolt upright and proud in the middle of a blue
sofa cushion that has exploded: torn fabric flaps, exposed springs,
white stuffing mounded around its paws, drifting through the air and
piled across the rug, pictures knocked crooked on the wall. The dog
looks hard to the side with half-lidded eyes and one flat mouth line,
the unshakeable calm of a dog who is certain nothing happened. One
piece of fluff is stuck to its nose.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or a path of your choice
```

No dependencies, no network, no input files: a supersampled rasteriser
and a hand-rolled PNG encoder, all in `main.py` (the grader image has
no Pillow). Two runs write byte-identical output.
