# replay-prefix

Check whether a deterministic trading strategy changes an earlier target position when later market events are added. Useful for testing strategy adapters, offline features and agent decisions in CI.

Run from this directory with Python 3.10 or later. Each example starts a fresh strategy process for each replay.

```sh
python replay_prefix.py examples/ticks.jsonl python examples/strategy.py
# 2 prefixes passed (3 events)
python replay_prefix.py examples/ticks.jsonl python examples/strategy.py lookahead
# cut=1 seq=10 full=1 prefix=0
python -m unittest -v
```

Supply one JSON object per input line in **arrival order**, with a strictly increasing integer `seq`. Other fields pass through to the strategy. Have the adapter write one JSON decision per event to stdout with the same `seq` and an integer `target_units` (choose a fixed lot scale for fractional positions). Send logs to stderr. Keep the seed, configuration and initial portfolio fixed. Each process must start from a clean state and take its market data from stdin.

The runner checks two full replays for repeatability and then compares each selected prefix to the same part of the full run. Exit 0 means the tested prefixes agreed, exit 1 identifies a changed decision, and exit 2 reports a runner, input or strategy error. Terminal liquidation or other intentional end-of-stream actions can also explain a difference. Input features that already include future information can pass this test.

Checking every prefix takes quadratic total input and starts one process per cut. For a long tape, select boundaries with repeated options before the file name, e.g. `--cut 1 --cut 256`. Set `--timeout 60` to allow a minute per run.
