# Write a seat adapter

A harness can run directly in a terminal. To run it in a Workplace seat, package a small executable adapter beside a JSON descriptor. A site installs both, selects the adapter by name and passes it the harness options. Hosts running adapter seats need Python 3 for the frame’s descriptor checks. A regular shell needs only a direct command.

## Package the executable and descriptor

Suppose your standalone program is named `notebook-cli` and you want to use the site's existing `coding` selector. Save this executable as `workplace-adapt-notebook` and grant it execute permission. Install `notebook-cli` on the seat's PATH. The adapter runs inside the seat with its working directory, terminal and scoped environment.

```sh
#!/bin/sh
if [ "$#" -eq 0 ] || [ "$1" != "--workplace-seat-v1" ]; then
  echo 'Expected --workplace-seat-v1 as the first argument' >&2
  exit 2
fi
shift
exec notebook-cli "$@"
```

Save the descriptor in the same directory as `workplace-adapt-notebook.json`. Its filename is the complete executable filename plus `.json`.

```json
{
  "api": 1,
  "harness": "coding",
  "capabilities": {
    "mail": "manual",
    "readiness": "process",
    "approvals": "none"
  }
}
```

Choose the values that describe the adapter's behavior.

| Capability  | Values              | What the operator can rely on                                                                                                                                                                    |
| ----------- | ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `mail`      | `manual`, `native`  | The operator or seat reads delivered mail. Choose a seat kind without an automatic wake for a manual adapter. For native delivery the adapter author supplies and tests the harness integration. |
| `readiness` | `process`, `native` | Process readiness means a process is running. An adapter reporting native readiness supplies its own signal for when the harness can accept input.                                               |
| `approvals` | `none`, `native`    | Use `none` for a program with no approval interface. With `native`, the harness handles its own permission prompts.                                                                              |

These fields describe the installed adapter. Version 1 defines the launch interface. The frame checks the descriptor as data and records digests of the executable and descriptor in its plan. After updating either file, plan and build again. Keep the harness and its dependencies at the site revision you intend to run. The two digests cover only the adapter files. The carrier, the harness's input buffer and the harness's approval UI each have their own behavior. To claim idle wake or message ingestion, test the actual harness with a letter while idle, while typing a draft and while awaiting approval. A running pane alone establishes process liveness. [Mail and rebuilds](Mail-and-rebuilds.md)

## Register the adapter and start the seat

In the site's `programs/HARNESSES.typify`, register the absolute path to the executable as installed on that host. Put each argument in a separate JSON string. With this example the standalone program receives the last argument as one string, spaces included.

```typify
coding : ["/opt/notebook/workplace-adapt-notebook", "--workplace-seat-v1", "field notes"]
```

In a seat whose `DIRECTORIES.typify` declares a named agent kind, select it in `run/START.typify`:

```typify
harness : coding
```

Run `./workplace plan`, `./workplace build` and `./workplace up foundation` in a disposable Foundation site. Open the seat in `./terminal`. Check the prompt and try an ordinary input. Keep the executable and its interpreter visible to the seat under its access policy. The operator supplies credentials through the normal scoped runtime settings. [Seat launches and credentials](Seat-launches-and-credentials.md)

To introduce a new selector, extend the site's `Harnesses` declaration with a term, form and count following `coding`, and extend `Start` with a matching `harness` form. Use the same key in the `launch` rule invocation, the descriptor and the site catalog. This requires only site and adapter changes. [Reference Host declarations](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/layers/Host.typify)

## Diagnose a failed launch

| Observation                                              | Check                                                                                                                       |
| -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Planning says the adapter is missing or not executable.  | Check the first catalog argument on the site host, its execute bit and the sibling JSON file.                               |
| A build reports that the adapter changed after planning. | Review the installed revision, then plan and build again.                                                                   |
| The seat runs but its endpoint is unavailable.           | Read the harness’s health message in the pane and check the configured endpoint. Process readiness checks the seat process. |
| The site rejects a direct command on a named agent.      | Choose its adapter in `run/START.typify`. Give an ordinary shell `agent : none` and a direct command.                       |

## Try a complete implementation

The raw-model adapter starts the standalone Bun client on the seat's terminal. The client checks the configured llama.cpp endpoint and sends a raw request when the operator enters a prompt. Foundation's worked example adds this seat alongside its ordinary shell. [Raw-model adapter](https://github.com/CMZN-Consulting/base-model-harness/tree/main/bin) · [Foundation example](https://github.com/CMZN-Consulting/tmux-workplace-foundation/blob/main/examples/raw-completion.md)

The three vendor adapters each execute one CLI from the seat’s `PATH` and forward the literal argument list. The term in the catalog is `claude`, `codex` or `agy`. The process inherits the seat’s working directory, terminal and scoped environment. The CLIs handle sign-in, interactive editing and approvals. Their descriptors declare manual mail and process readiness. The Matrix offices use the Claude adapter to supply a different starting skill for each role. [Native adapter packages](https://github.com/CMZN-Consulting/tmux-workplace/tree/main/adapters) · [Seat configuration](Seat-launches-and-credentials.md) · [Matrix office setup](Matrix-offices.md)
