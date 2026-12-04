# Unknown Outcome Protocol v1.0
Requires Python 3.10+ with the standard-library sqlite3 module. No packages, credentials, or network. Run in this directory after extraction. Use separate fresh state directories for each scenario.
```sh
python3 -m unittest -v
python3 unknown_outcome.py --state demo-success execute
python3 unknown_outcome.py --state demo-timeout execute --fault timeout-after-effect
python3 unknown_outcome.py --state demo-timeout execute
python3 unknown_outcome.py --state demo-timeout verify
python3 unknown_outcome.py --state demo-timeout count
python3 unknown_outcome.py --state demo-crash execute --fault crash-before-send
python3 unknown_outcome.py --state demo-crash verify
python3 unknown_outcome.py --state demo-crash count
```
Expected: success CONFIRMED; timeout UNKNOWN then UNKNOWN then CONFIRMED and count 1; crash-before-send exits 71, then UNKNOWN and count 0. Crash after the provider's commit exits 72 and reconciles to CONFIRMED with count 1. Thirteen automated tests include exit-code checks and eight concurrent calls, verifying one adapter invocation, not just one resulting row. No automatic retry from UNKNOWN. The CLI rejects a half-missing database pair; it cannot identify a mistaken new state directory or detect loss of both files. State directories persist; do not reset the state of a real unresolved action.
The demo does not perform approval itself. Its typed adapter is only an example, and the local provider is trusted. Do not expose execute or evidence mutation directly to a model. Guarantees are bounded to a shared intact state file, stable application-controlled action identifiers, and a compliant adapter.
Source and tests AGPL-3.0-only; article and README text CC BY-SA 4.0, attribution The Rebel Marketer / Agentic Innovation Studio. See LICENSE.md.
