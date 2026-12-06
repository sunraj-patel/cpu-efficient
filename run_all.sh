#!/bin/bash
# Waits for any running suite, then runs the remaining experiments; resumable.
cd "$(dirname "$0")"
while pgrep -f "src.exp.suite E1" >/dev/null; do sleep 10; done
.venv/bin/python -m src.exp.suite E3 --reps 6 > results_E3.log 2>&1
.venv/bin/python -m src.exp.suite E2 --reps 5 > results_E2.log 2>&1
.venv/bin/python -m src.exp.suite E4 --reps 3 > results_E4.log 2>&1
echo ALLDONE > results_ALLDONE
