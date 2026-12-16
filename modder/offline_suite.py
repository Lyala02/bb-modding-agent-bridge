"""Use the production plan runner without connecting to a Bridge host."""

import argparse
from pathlib import Path
import sys


PLAN = {
    "schema": 1,
    "steps": [
        {"case": "before save", "action": "sample.observe", "save_as": "before",
         "expect": {"Ironman": False, "Money": 300, "Names.0": "Hanna"}},
        {"case": "after reload", "action": "sample.observe", "same_as": "before"},
    ],
}


class CannedRoster:
    def __init__(self, output, changed):
        self.root = output
        before = {"Money": 300, "Names": ["Hanna", "Ralf"], "Ironman": False}
        after = {"Money": 300, "Names": ["Hanna"] if changed else ["Hanna", "Ralf"], "Ironman": False}
        self.observations = iter([before, after])

    def call(self, action, args, *, timeout):
        if action != "sample.observe" or args:
            raise ValueError(f"Unexpected example action {action}")
        return next(self.observations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge-source", type=Path, help="Extracted Bridge source root when running from the cookbook")
    parser.add_argument("--output", type=Path, required=True, help="Fresh report directory")
    parser.add_argument("--changed", action="store_true", help="Demonstrate a retained failure")
    args = parser.parse_args()
    bridge = args.bridge_source or Path(__file__).resolve().parents[1]
    if not (bridge / "bb_agent_bridge/suite.py").is_file():
        parser.error("Pass --bridge-source with the extracted Bridge source root")
    sys.path.insert(0, str(bridge.resolve()))
    from bb_agent_bridge.suite import require_passed, run

    args.output.mkdir(parents=True, exist_ok=False)
    try:
        require_passed(run(CannedRoster(args.output, args.changed), PLAN))
    except AssertionError as error:
        print(f"Observed failure: {error}", file=sys.stderr)
        return 1
    print(f"Passed both observations. Report: {args.output / 'suite-report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
