# Reproducing an Astra CPU source kit

## Build contract

Build on Windows from the same Git commit and supported CPython environment.
The reviewed inventory lives in [the standalone helper](../scripts/restore_astra.py).
It lists source, tests, documentation, launchers and project metadata. The
Git database, workflows, runtime state, personal sessions, logs, models,
installers and other unlisted files stay outside. Publication requires all
listed paths to be regular tracked blobs whose working bytes match HEAD.
Ignored or untracked neighbors cannot extend the inventory.

The archive uses a fixed order, stored entries, fixed permissions and a fixed
timestamp. UTF-8 JSON uses sorted keys and a defined trailing newline.
The manifest pins the commit and package, journal, checkpoint, tool contract
and evaluation formats. The environment file describes a target profile.
Local paths, installed version readings, free memory and timings never enter
the reproducible package. The project version and the phase number remain
independent of the archive format.

`offline drill` builds twice and compares the raw ZIP bytes and checksum
list fingerprints. S41–S55 use temporary test bundles with an all-zero
fixture revision so the checks can also run from a restored tree without
Git history. The separate release drill requires a real commit. Neither
restore nor its probes recursively invoke the test or benchmark command.

## Verification and network scope

The standalone script checks exact entry names, regular-file metadata,
bounded sizes and canonical content before creating a staged tree. Windows
publishes a new sibling without replacing an existing destination. A fresh
interpreter launched with `-I -B -S` checks the location of each imported
Astra module and validates demo, project inspection, calculator repair and,
when Git is present, a synthetic Git investigation.

The Python probe installs an audit hook before the restored imports. A
synthetic denied event checks that the hook is active. Monitored connect,
bind, sendto and address-resolution events accept IPv4 loopback only.
`external_requests` counts rejected events from the probed application after
the self-test. This is application-level evidence. It does not trace native
libraries, Git or child processes at the OS level. No firewall or physical
network changes are involved.

## Recovery boundary

The parent stores an exact snapshot and a bounded write-ahead record for
the multi-file agent. Each record is flushed, synchronized and replaced
before a source replacement. An exclusive Windows lease protects normal
operation and manual recovery. New processes compare the record, snapshots,
template versions and current bytes, then undo the intended prefix in
reverse. Recovery performs no forward replay. The state of the bytes makes
a second interruption recoverable. Corruption and third-party changes
require investigation. See [ADR-004](decisions/0004-offline-recovery.md).

## Future environment recovery

An offline environment kit would need approved Python and Git installation
media, platform and architecture checks, pinned vendor references, license
review, storage planning, installation order and an isolated clean-machine
trial. Full inference recovery additionally requires verified engine and model
artifacts, compatible drivers, the original safety checks and separate resource
approval. The CPU source kit alone provides none of those installations.
