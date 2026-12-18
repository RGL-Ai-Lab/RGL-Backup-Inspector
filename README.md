![RGL Backup Inspector](docs/banner.svg)

# RGL Backup Inspector
**A snapshot is not the same as a successful backup.**

[Polski](README.pl.md) · [MIT](LICENSE) · [Validation](docs/VALIDATION.md)

Read-only Python tool derived from RGL's backup evidence checks. It correlates Restic snapshot metadata with the last completed systemd service invocation. A partially successful backup (for example exit status 3) must not be reported as a successful backup simply because a snapshot exists.

![Evidence model](docs/evidence.svg)

## Quick start

Linux, Python 3.9+, Restic and systemd. Run the Restic command using your existing trusted repository configuration. No repository password is stored by this tool.

    restic snapshots --json > snapshots.json
    python3 backup_inspector.py --snapshots snapshots.json --service example-backup.service --host example-host --tag daily --path /example

Replace the example host, unit, tag and path with your actual backup contract. Repeat --path for additional required paths. Use --user for your current user's systemd service. Use --service-json only when you trust the origin and freshness of the exported service properties.

## Results

| Status | Meaning |
| --- | --- |
| CORRELATED | Snapshot metadata and successful invocation window agree |
| FAILED | Latest invocation reports failure |
| RUNNING | Completion not established |
| MISMATCH | Snapshot falls outside the successful invocation window |
| STALE | Correlated snapshot exceeds max age (default 30 hours) |
| UNKNOWN | Required evidence missing |

Exit codes: 0 correlated, 2 failed/mismatch/stale, 3 running/unknown. The result always includes restore_tested: false.

Correlation is not cryptographic proof that a given invocation produced a snapshot. Use a uniquely scoped host/tag/path contract; the service should run one backup per invocation. This tool does not read repository contents, run restic check, restore files or prove recoverability. Test restores separately. Snapshot exports can contain private paths: do not publish them.

## Test

    python3 -m unittest -v

Version 0.1.0, local-only, no dependencies beyond Python standard library for offline fixture mode.

[RGL Open Source](https://github.com/RGL-Ai-Lab) · [YouTube](https://www.youtube.com/channel/UCF1jxJh6JCfRQazdSQlh79g) · [Patronite](https://patronite.pl/retrogaminglab)
