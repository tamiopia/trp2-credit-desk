# Results

(Fill from real runs. Each figure needs a file in runs/ behind it.)

## The general agent's quarter beside ours
The brief's general agent scored 28 on its quarter. Our run: `runs/<run_id>/` (score: ...).
Decisions that separate them: ...

## The two decisions that cost our desk the most
1. ...
2. ...

## Changes, with the runs before and after
| Change | Why (which run and decision) | Runs before | Runs after | Holds for one quarter or carries over |
|--------|------------------------------|-------------|------------|----------------------------------------|

## Local bench (fake desk, not the real world)
`python -m replay.bench --seeds 1 2 3 --no-model --label code-only` on Dec 31: mean book value
2,793 against 879 below zero for a desk that keeps every limit (`runs/bench-code-only.json`).
