# Undervisited Radar

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Avapage/makefun-undervisited-radar-20261204-v2/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Avapage/makefun-undervisited-radar-20261204-v2/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

An entry for the [Undervisited Radar: Rank the Next Roblox Breakout](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) bounty on make.fun.

## What it does

`main.py` reads one snapshot of Roblox game records from `/input/<id>.in` and
writes a ranked shortlist of at most 10 game ids to `/output/<id>.out`: the
games under 25,000 total visits most likely to pass 100,000 visits within the
30 days after the snapshot, likeliest first. An empty list is a valid answer
for a week where nothing breaks out. Python 3.13, standard library only,
deterministic, about 50 ms per snapshot.

## Method

1. **Robust trend.** For each game, a Theil-Sen slope is fitted to the log of
   its daily visits (the median of all pairwise slopes), so a single spike day
   cannot move the trend, while steady climbers keep a positive growth rate.
   The current daily level comes from the same fit.
2. **Breakout model.** A split logistic model, fitted by ridge IRLS on the 12
   public practice snapshots, with separate fits for established games (8 or
   more nonzero daily counts) and new launches. Features: fitted level, growth
   rate, visits still needed to reach 100,000, favorites rate
   (favorites/visits), average session length, and recent acceleration (last
   3 days vs the days before). Each eligible game is scored by its breakout
   probability.
3. **Week judgement.** E is the sum of the breakout probabilities over all
   eligible games; platform drift is the established games' second-half daily
   visits divided by their first-half daily visits. If E < 3.8 and drift < 1.0
   the week answers the empty list (a no-breakout week: any pick scores 0
   there, empty scores 1). Otherwise the list holds about 0.85 x E picks,
   capped at 10. When fewer than 20 eligible games exist the answer is never
   empty.

## Local results (kit checker)

| Example | Score | Bar | Result |
| --- | --- | --- | --- |
| ex1 | 1.0000 | 1.0 | pass |
| p01 | 0.2961 | 0.4 | fail |
| p02 | 0.4693 | 0.4 | pass |
| p03 | 0.5307 | 0.4 | pass |
| p04 | 0.5087 | 0.4 | pass |
| p05 | 0.6367 | 0.4 | pass |
| p06 | 0.3981 | 0.4 | fail |
| p07 | 0.5885 | 0.4 | pass |
| p08 | 0.8701 | 0.4 | pass |
| p09 | 0.7632 | 0.4 | pass |
| p10 | 1.0000 | 0.4 | pass |
| p11 | 1.0000 | 0.4 | pass |
| p12 | 1.0000 | 0.4 | pass |

Practice mean: 0.6718; 10 of 12 practice snapshots pass; all three
no-breakout practice weeks return the empty list. Runtime is about 50 ms per
snapshot, well under the 2 second cap.

## Run it

```sh
python3 main.py /input/p01.in /output/p01.out
# or, as the grader does: python3 main.py   (reads /input/*.in, writes /output/*.out)
```
