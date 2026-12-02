"""Two tiny fixture strategies for the prefix comparison."""
import json
import sys

events = [json.loads(row) for row in sys.stdin]
for i, event in enumerate(events):
    if sys.argv[1:] == ["lookahead"]:
        # Tomorrow's price is available when the full tape is present.
        ref = events[min(i + 1, len(events) - 1)]
    else:
        ref = events[max(0, i - 1)]
    print(json.dumps({"seq": event["seq"], "target_units": int(event["price_ticks"] > ref["price_ticks"])}))
