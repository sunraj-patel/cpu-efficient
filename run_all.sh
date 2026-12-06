#!/bin/bash
# Waits for any running suite, then runs the remaining experiments; resumable.
cd "$(dirname "$0")"
while pgrep -f "src.exp.suite E1" >/dev/null; do sleep 10; done
for e in E2 E3 E4; do .venv/bin/python -m src.exp.suite $e --reps 6 > results_$e.log 2>&1; done
.venv/bin/python -m src.exp.suite E1 --reps 6 > results_E1b.log 2>&1
echo ALLDONE > results_ALLDONE
