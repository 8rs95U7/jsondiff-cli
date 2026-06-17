# jsondiff-cli

Structural diff for two JSON documents. It walks both payloads and prints every
added, removed, or changed value with a dotted path, which makes webhook
fixtures easy to review.

python -m src.jsondiff before.json after.json --ignore-keys ts

Exit codes: 0 for identical input, 1 when differences were found, 2 for
unreadable or invalid JSON. Add --format json for machine-readable records.
