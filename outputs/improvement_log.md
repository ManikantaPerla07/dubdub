# Improvement log

_Written by run.py. One entry per learning round; the creator's changes are exactly what its state-update code applied after reading how the three personas played._

Player model: `persona-knowledge-v3` (fixed in all rounds). Offline demo corpus: True. Target: each persona solves 5 or 6 of 8.

| Round | Date | Sports fan | Entertainment fan | Current affairs fan | Gave up | Topics |
|---|---|---|---|---|---|---|
| 1 | 2026-12-24 | 5 | 5 | 5 | sports | current_affairs:2, entertainment:3, sports:3 |
| 2 | 2026-12-25 | 6 | 5 | 3 | - | current_affairs:2, entertainment:3, sports:3 |
| 3 | 2026-12-26 | 4 | 7 | 4 | sports | current_affairs:3, entertainment:2, sports:3 |
| 4 | 2026-12-27 | 5 | 5 | 3 | sports | current_affairs:3, entertainment:2, sports:3 |
| 5 | 2026-12-28 | 6 | 3 | 7 | entertainment | current_affairs:4, entertainment:2, sports:2 |

## Round 1 (2026-12-24, source: bundled-demo-corpus (offline))

- Creator changed: sports words solved at 56% across personas: difficulty 0.45->0.40
- Creator changed: entertainment words solved at 78% across personas: difficulty 0.45->0.48
- Creator changed: current_affairs words solved at 60% across personas: difficulty 0.45->0.42
- State after: topic_weights={'sports': 0.32, 'entertainment': 0.32, 'current_affairs': 0.31, 'other': 0.05}, difficulty={'sports': 0.3997596153846154, 'entertainment': 0.484375, 'current_affairs': 0.4232638888888889, 'other': 0.45}, clue_full_share=0.3

## Round 2 (2026-12-25, source: bundled-demo-corpus (offline))

- Creator changed: current_affairs_fan solved 3/8 (target 5-6): current_affairs weight 0.31->0.44
- Creator changed: sports words solved at 62% across personas: difficulty 0.40->0.38
- Creator changed: entertainment words solved at 71% across personas: difficulty 0.48->0.49
- Creator changed: current_affairs words solved at 80% across personas: difficulty 0.42->0.46
- Creator changed: average solved 4.7/8: full-article clue share 0.30->0.22
- State after: topic_weights={'sports': 0.2832, 'entertainment': 0.2832, 'current_affairs': 0.3893, 'other': 0.0443}, difficulty={'sports': 0.37684294871794877, 'entertainment': 0.49375, 'current_affairs': 0.45763888888888893, 'other': 0.45}, clue_full_share=0.21999999999999997

## Round 3 (2026-12-26, source: bundled-demo-corpus (offline))

- Creator changed: sports_fan solved 4/8 (target 5-6): sports weight 0.28->0.35
- Creator changed: entertainment_fan solved 7/8 (target 5-6): entertainment weight 0.28->0.23
- Creator changed: current_affairs_fan solved 4/8 (target 5-6): current_affairs weight 0.39->0.48
- Creator changed: sports words solved at 88% across personas: difficulty 0.38->0.45
- Creator changed: current_affairs words solved at 75% across personas: difficulty 0.46->0.48
- State after: topic_weights={'sports': 0.3166, 'entertainment': 0.208, 'current_affairs': 0.4352, 'other': 0.0401}, difficulty={'sports': 0.44559294871794874, 'entertainment': 0.49375, 'current_affairs': 0.4805555555555556, 'other': 0.45}, clue_full_share=0.21999999999999997

## Round 4 (2026-12-27, source: bundled-demo-corpus (offline))

- Creator changed: current_affairs_fan solved 3/8 (target 5-6): current_affairs weight 0.44->0.50
- Creator changed: sports words solved at 62% across personas: difficulty 0.45->0.42
- Creator changed: entertainment words solved at 67% across personas: difficulty 0.49->0.49
- Creator changed: current_affairs words solved at 57% across personas: difficulty 0.48->0.44
- Creator changed: average solved 4.3/8: full-article clue share 0.22->0.14
- State after: topic_weights={'sports': 0.2974, 'entertainment': 0.1954, 'current_affairs': 0.4696, 'other': 0.0377}, difficulty={'sports': 0.42267628205128205, 'entertainment': 0.486875, 'current_affairs': 0.4399305555555556, 'other': 0.45}, clue_full_share=0.13999999999999996

## Round 5 (2026-12-28, source: bundled-demo-corpus (offline))

- Creator changed: entertainment_fan solved 3/8 (target 5-6): entertainment weight 0.20->0.28
- Creator changed: current_affairs_fan solved 7/8 (target 5-6): current_affairs weight 0.47->0.38
- Creator changed: sports words solved at 80% across personas: difficulty 0.42->0.46
- Creator changed: entertainment words solved at 83% across personas: difficulty 0.49->0.54
- Creator changed: current_affairs words solved at 64% across personas: difficulty 0.44->0.42
- State after: topic_weights={'sports': 0.2995, 'entertainment': 0.2792, 'current_affairs': 0.3833, 'other': 0.038}, difficulty={'sports': 0.4570512820512821, 'entertainment': 0.535, 'current_affairs': 0.4193055555555556, 'other': 0.45}, clue_full_share=0.13999999999999996

## Finals (frozen creator, unseen days; no learning between them)

| Final | Date | Sports fan | Entertainment fan | Current affairs fan | Topics |
|---|---|---|---|---|---|
| 1 | 2026-12-29 | 5 | 6 | 7 | current_affairs:3, entertainment:2, sports:3 |
| 2 | 2026-12-30 | 5 | 4 | 6 | current_affairs:3, entertainment:2, sports:3 |
| 3 | 2026-12-31 | 4 | 7 | 5 | current_affairs:3, entertainment:2, sports:3 |
