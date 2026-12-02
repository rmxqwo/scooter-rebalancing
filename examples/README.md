# Standalone greedy solver

Copy `solve_greedy_stdlib.py` and any benchmark JSON file to run the example
with Python 3 and its standard library.

~~~sh
python examples/solve_greedy_stdlib.py benchmarks/hard.json --out plan.json
PYTHONPATH=src python -m rebalance check benchmarks/hard.json plan.json
~~~

The second command uses this repository's plan checker. For each van, the
JSON plan lists each stop's zone ID and signed scooter quantity. See the
[benchmark format](../docs/benchmark_format.md) for the full schema.
