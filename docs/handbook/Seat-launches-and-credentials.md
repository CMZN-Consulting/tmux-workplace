An ordinary terminal declares `agent : none` and uses `command : ["/bin/sh"]`. A named agent using Start version 3 or later selects its harness with a line such as `harness : local-base`. The site supplies the dedicated adapter in `programs/HARNESSES.typify`. Its seat kind can select shared policies or a kept program home independently of that choice. [Write a seat adapter](Write-a-seat-adapter.md) · [Launch declarations](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/declarations.md)

Start version 4 includes dedicated selectors for Claude Code, Codex CLI and Antigravity CLI. Each runs the installed CLI in the seat’s terminal. A site can register whichever adapters it uses in `programs/HARNESSES.typify`. Set the first argument of each row to the installed adapter’s absolute path.

```typify
claude : ["/opt/tmux-workplace/adapters/claude/bin/workplace-adapt-claude", "--workplace-seat-v1"]
codex : ["/opt/tmux-workplace/adapters/codex/bin/workplace-adapt-codex", "--workplace-seat-v1"]
agy : ["/opt/tmux-workplace/adapters/agy/bin/workplace-adapt-agy", "--workplace-seat-v1"]
```

For example, a Codex seat can open its interactive UI in read-only mode with this `run/START.typify`. A seat can omit the arguments line to use its CLI defaults.

```typify
harness : codex
arguments : ["--sandbox", "read-only"]
```

Install the selected CLI on the seat’s `PATH`. Its native interface owns keyboard input and approval prompts. With these adapters, the operator can prompt the seat to check its mailbox. A process receipt confirms the launcher started. [Write a seat adapter](Write-a-seat-adapter.md) · [Use the Matrix offices](Matrix-offices.md)

For an API-billed seat, include the Runtime layer, declare a view and place one authentication declaration in the seat's `RUNTIME.typify`. Supply the corresponding key in the operator-owned `.env` next to `workplace.json` or through the existing scoped `values.json`.

| Authentication declaration | Variable delivered to that seat |
| -------------------------- | ------------------------------- |
| `auth : claude-api`        | `ANTHROPIC_API_KEY`             |
| `auth : codex-api`         | `OPENAI_API_KEY`                |
| `auth : agy-api`           | `GEMINI_API_KEY`                |

A site with only one API provider needs only that provider's key. Existing signed-in CLI seats can keep using their saved login. The provider CLI owns authentication and billing. For example, Antigravity's key mode also requires selecting the Gemini provider in the CLI settings. [Antigravity authentication](https://antigravity.google/docs/install/) · [Codex authentication](https://developers.openai.com/codex/auth/) · [Claude Code authentication](https://code.claude.com/docs/en/authentication)

Use mode 0600 for the site's `.env`. Keep the actual key out of the committed site plan, command line and ordinary environment declarations. The operator reference documents scope precedence, quoting and which values an expected name can take. [Private homes and runtime values](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/homes-runtime.md)
