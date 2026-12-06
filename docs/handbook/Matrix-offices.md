An exported office contains the room layout, seat declarations and launch commands for an entire team. The receiving site chooses its floor. Copy the office export from the revision you intend to run and follow that revision's README to install its role instructions and executables.

- **Brainstorm Matrix** has one Visionary and six Analysts. Use it when you want independent proposals followed by a synthesis that records disagreements. [Brainstorm Matrix](https://github.com/CMZN-Consulting/brainstorm-matrix)
- **Simulation Matrix** has a manager, four processors and six shared cores. Use it when several independent readings of the same subject should be recorded before discussion. [Simulation Matrix](https://github.com/CMZN-Consulting/simulation-matrix)

With Start version 3 or later, both office exports select the `claude` adapter. Each seat supplies its own CLI arguments for the role, model, effort and starting skill. The six Simulation cores request Claude’s `Read,Write` tool set and pass `--` before their starting prompt. This ends Claude’s variable-length tool list so it receives the role prompt as a prompt. The site controls the installed adapter and keeps the ordinary shell as a direct command. [Brainstorm office](https://github.com/CMZN-Consulting/brainstorm-matrix/tree/main/workplace) · [Simulation office](https://github.com/CMZN-Consulting/simulation-matrix/tree/main/workplace)

In the receiving site's `programs/HARNESSES.typify`, register the absolute path to the executable from your installed frame. Use a JSON argument array. Keep other adapters in the catalog if the site uses them.

```typify
claude : ["/opt/tmux-workplace/adapters/claude/bin/workplace-adapt-claude", "--workplace-seat-v1"]
```

For example, the following entries belong in the receiving site's `workplace.json` when you have placed the exports in the indicated directories and declared a floor called `foundation`:

```json
{
  "offices": [
    { "source": "offices/brainstorm", "floor": "foundation" },
    { "source": "offices/simulation", "floor": "foundation" }
  ]
}
```

Declare `kind : claude` once in `programs/KINDS.typify` for these exports. Preserve the site's other manifest entries. Run the planner and inspect the resulting office names, rooms and seat commands before building. The unmodified Foundation shell plus these two offices gives 19 seats. See the [office export format](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/offices.md). An example deployment can use a stand-in executable to verify topology before enabling any provider session.

Earlier Matrix exports with direct `command` lines use the previous Start declaration. Use their matching starter when retaining those revisions. [Previous Foundation](https://github.com/CMZN-Consulting/tmux-workplace-foundation/tree/6c78b09ccc220ef37802a91de51b53f194c31c80) · [Earlier Brainstorm office](https://github.com/CMZN-Consulting/brainstorm-matrix/tree/25a8da27b031f8cef2c6ab924e28b37818d5abdb/workplace) · [Earlier Simulation office](https://github.com/CMZN-Consulting/simulation-matrix/tree/2c7e2015f47fb875079cf0482f6d1d08538027cb/workplace)
