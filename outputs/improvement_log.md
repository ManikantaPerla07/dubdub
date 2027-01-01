# Improvement log

_Written by run.py. One entry per learning round; the creator's changes are exactly what its state-update code applied after reading how the three personas played._

Player model: `persona-knowledge-v3` (fixed in all rounds). Offline demo corpus: True. Target: each persona solves 5 or 6 of 8.

| Round | Date | Sports fan | Entertainment fan | Current affairs fan | Gave up | Topics |
|---|---|---|---|---|---|---|
| 1 | 2026-12-24 | 5 | 5 | 5 | sports | current_affairs:2, entertainment:3, sports:3 |
| 2 | 2026-12-25 | 6 | 5 | 3 | - | current_affairs:2, entertainment:3, sports:3 |
| 3 | 2026-12-26 | 4 | 6 | 6 | sports | current_affairs:3, entertainment:2, sports:3 |
| 4 | 2026-12-27 | 6 | 4 | 6 | entertainment | current_affairs:3, entertainment:2, sports:3 |
| 5 | 2026-12-28 | 7 | 6 | 7 | - | current_affairs:3, entertainment:2, sports:3 |

## Round 1 (2026-12-24, source: bundled-demo-corpus (offline))

- Creator changed: sports words solved at 56% across personas: difficulty 0.45->0.40
- Creator changed: entertainment words solved at 78% across personas: difficulty 0.45->0.48
- Creator changed: current_affairs words solved at 50% across personas: difficulty 0.45->0.39
- State after: topic_weights={'sports': 0.32, 'entertainment': 0.32, 'current_affairs': 0.31, 'other': 0.05}, difficulty={'sports': 0.3997596153846154, 'entertainment': 0.484375, 'current_affairs': 0.388125, 'other': 0.45}, clue_full_share=0.3

## Round 2 (2026-12-25, source: bundled-demo-corpus (offline))

- Creator changed: current_affairs_fan solved 3/8 (target 5-6): current_affairs weight 0.31->0.44
- Creator changed: sports words solved at 56% across personas: difficulty 0.40->0.35
- Creator changed: entertainment words solved at 56% across personas: difficulty 0.48->0.43
- Creator changed: current_affairs words solved at 67% across personas: difficulty 0.39->0.38
- Creator changed: average solved 4.7/8: full-article clue share 0.30->0.22
- State after: topic_weights={'sports': 0.2832, 'entertainment': 0.2832, 'current_affairs': 0.3893, 'other': 0.0443}, difficulty={'sports': 0.3495192307692308, 'entertainment': 0.4341346153846154, 'current_affairs': 0.38125, 'other': 0.45}, clue_full_share=0.21999999999999997

## Round 3 (2026-12-26, source: bundled-demo-corpus (offline))

- Creator changed: sports_fan solved 4/8 (target 5-6): sports weight 0.28->0.35
- Creator changed: sports words solved at 100% across personas: difficulty 0.35->0.47
- Creator changed: entertainment words solved at 40% across personas: difficulty 0.43->0.35
- Creator changed: current_affairs words solved at 56% across personas: difficulty 0.38->0.33
- State after: topic_weights={'sports': 0.3277, 'entertainment': 0.2656, 'current_affairs': 0.3651, 'other': 0.0416}, difficulty={'sports': 0.46850961538461544, 'entertainment': 0.34628739316239315, 'current_affairs': 0.3310096153846154, 'other': 0.45}, clue_full_share=0.21999999999999997

## Round 4 (2026-12-27, source: bundled-demo-corpus (offline))

- Creator changed: entertainment_fan solved 4/8 (target 5-6): entertainment weight 0.27->0.33
- Creator changed: sports words solved at 67% across personas: difficulty 0.47->0.46
- Creator changed: entertainment words solved at 67% across personas: difficulty 0.35->0.34
- Creator changed: current_affairs words solved at 67% across personas: difficulty 0.33->0.32
- State after: topic_weights={'sports': 0.3085, 'entertainment': 0.3085, 'current_affairs': 0.3438, 'other': 0.0392}, difficulty={'sports': 0.4605769230769231, 'entertainment': 0.33941239316239313, 'current_affairs': 0.32307692307692304, 'other': 0.45}, clue_full_share=0.21999999999999997

## Round 5 (2026-12-28, source: bundled-demo-corpus (offline))

- Creator changed: sports_fan solved 7/8 (target 5-6): sports weight 0.31->0.25
- Creator changed: current_affairs_fan solved 7/8 (target 5-6): current_affairs weight 0.34->0.28
- Creator changed: sports words solved at 78% across personas: difficulty 0.46->0.49
- Creator changed: entertainment words solved at 100% across personas: difficulty 0.34->0.44
- Creator changed: current_affairs words solved at 78% across personas: difficulty 0.32->0.36
- Creator changed: average solved 6.7/8: full-article clue share 0.22->0.30
- State after: topic_weights={'sports': 0.2853, 'entertainment': 0.352, 'current_affairs': 0.318, 'other': 0.0447}, difficulty={'sports': 0.4949519230769231, 'entertainment': 0.44253739316239316, 'current_affairs': 0.35745192307692303, 'other': 0.45}, clue_full_share=0.3

## Finals (frozen creator, unseen days; no learning between them)

| Final | Date | Sports fan | Entertainment fan | Current affairs fan | Topics |
|---|---|---|---|---|---|
| 1 | 2026-12-29 | 4 | 6 | 7 | current_affairs:3, entertainment:3, sports:2 |
| 2 | 2026-12-30 | 3 | 6 | 6 | current_affairs:3, entertainment:3, sports:2 |
| 3 | 2026-12-31 | 8 | 7 | 7 | current_affairs:3, entertainment:3, sports:2 |
