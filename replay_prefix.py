"""Check whether truncating a market event stream changes earlier target positions."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


class ProtocolError(ValueError):
    pass


def read_tape(path):
    events = []
    for line_no, row in enumerate(path.read_bytes().splitlines(), 1):
        try:
            seq = json.loads(row)["seq"]
        except (ValueError, KeyError, TypeError) as err:
            raise ProtocolError(f"input line {line_no}: expected a JSON object with seq") from err
        if type(seq) is not int or (events and seq <= events[-1][0]):
            raise ProtocolError(f"input line {line_no}: seq must be a strictly increasing integer")
        events.append((seq, row))
    if len(events) < 2:
        raise ProtocolError("at least two events are required for a prefix comparison")
    return events


def positions(command, events, timeout):
    tape = b"".join(row + b"\n" for _, row in events)
    run = subprocess.run(command, input=tape, stdout=subprocess.PIPE, timeout=timeout)
    if run.returncode:
        raise ProtocolError(f"strategy exited with {run.returncode} on {len(events)} events")
    rows = run.stdout.splitlines()
    if len(rows) != len(events):
        raise ProtocolError(f"expected {len(events)} decisions, received {len(rows)}")
    result = []
    for (seq, _), row in zip(events, rows):
        try:
            decision = json.loads(row)
            target = decision["target_units"]
            key = decision["seq"]
        except (ValueError, TypeError, KeyError) as err:
            raise ProtocolError(f"invalid decision for seq {seq}") from err
        if type(key) is not int or key != seq or type(target) is not int:
            raise ProtocolError(f"expected seq {seq} and an integer target_units")
        result.append(target)
    return result


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cut", type=int, action="append", help="prefix length, repeatable; default: every proper prefix")
    parser.add_argument("--timeout", type=int, default=30, help="seconds per strategy run")
    parser.add_argument("tape", type=Path)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    opts = parser.parse_args(args)
    if not opts.command or opts.timeout <= 0:
        parser.error("provide a strategy command and a positive timeout")
    try:
        events = read_tape(opts.tape)
        cuts = sorted(set(opts.cut)) if opts.cut else range(1, len(events))
        if cuts[0] < 1 or cuts[-1] >= len(events):
            raise ProtocolError(f"cuts must be between 1 and {len(events)-1}")
        full = positions(opts.command, events, opts.timeout)
        if full != positions(opts.command, events, opts.timeout):
            raise ProtocolError("two full runs produced different decisions")
        for count in cuts:
            partial = positions(opts.command, events[:count], opts.timeout)
            for i, target in enumerate(partial):
                if target != full[i]:
                    print(f"cut={count} seq={events[i][0]} full={full[i]} prefix={target}")
                    return 1
        print(f"{len(cuts)} prefixes passed ({len(events)} events)")
        return 0
    except (OSError, ValueError, subprocess.TimeoutExpired) as err:
        print(err, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
