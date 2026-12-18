# Follow a measurement plan

Run `python3 -SB -m rockyscience tui`. A plan prescribes one action at each step and names the readings that can follow. Check the proposed settings with `policy arm` before taking a measurement. After measuring, report both the actual settings and the reading.

## Try two optical filters

The example uses an imaginary light source. The first report determines whether to try another filter. Commands operate in memory and never contact hardware.

```text
policy example
policy arm {"band":"red"}
policy record {"action":{"band":"red"},"reading":"dim"}
policy status
policy arm {"band":"blue"}
policy record {"action":{"band":"blue"},"reading":"bright"}
policy export
policy replay
```

To try recovery, enter `policy arm {"band":"red"}` just after the status command. This action is refused because the next filter must be blue. Continue with the blue arm command. A report of `"reading":"unknown"` is also refused and leaves the same action armed. Run `policy status` to check the next step, allowed labels, accepted count and digests. In a pipe any refusal sets the final exit status to 1 even when later steps succeed.

## Supply a different tree

```text
policy clear
policy load {"action":{"probe":2,"range":5},"on":{"low":{"stop":"adjust range"},"ok":{"stop":"retain range"}}}
policy arm {"range":5,"probe":2}
policy record {"action":{"probe":2,"range":5},"reading":"ok"}
policy replay
```

Each internal node has a nonempty JSON action object and an `on` map from exact string labels to child nodes. Leaves have a nonempty `stop` label. Object key order is ignored. Value types and list order matter. A plan can use 32 measurements per path and 16 KiB of compact ASCII JSON. Each policy command accepts up to 48 KiB after the command name. Clear a plan explicitly before loading another.

## Replay a report

At a leaf, `policy export` prints a JSON transcript. Save that object and the plan separately. In another session load the same tree and enter `policy replay` followed by the exported object on one line, omitting the terminal's `| ` prefix. Replay checks every action and reading from the root and leaves the live session unchanged.

SHA-256 binds the tree and the ordered accepted records. The armed digest includes the current log digest and proposed settings. The next log digest includes that armed digest and the reading. Keep a separate copy of the final digest for comparison. Anyone can recompute a new digest for a different valid path. The tool checks internal consistency only. It cannot establish who produced a reading, when a measurement happened or whether a physical sensor produced the reported value.
