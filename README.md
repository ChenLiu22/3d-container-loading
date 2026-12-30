# How much space does rotation save?

**Python · Synthetic demonstration**  |  [Portfolio](https://github.com/ChenLiu22)

Place larger cartons first on an integer grid using a bottom-up first-fit search. Compare fixed orientation with all distinct axis permutations. Coordinates refer to the lower corner. This geometric heuristic omits load limits, support and unloading constraints.

## Run locally

Python 3.10+ with the standard library. No downloads or credentials are required after cloning.

```bash
python3 demo.py
```

## Example output

```text
Rotation False | 10/11 cartons | fill 84.0%
Rotation True | 6/11 cartons | fill 88.0%
```

Rotation increases volume utilization from 84% to 88% while reducing carton count from ten to six. The ordering favors large cartons.

## Scope

This AI-assisted portfolio example uses synthetic inputs and includes sanity checks. It contains no employer code, competition data or original coursework.
