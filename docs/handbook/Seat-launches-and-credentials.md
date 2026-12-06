An ordinary terminal declares `agent : none` and uses `command : ["/bin/sh"]`. A named agent using the version 2 Start declaration selects its harness with a line such as `harness : local-base`. The site supplies the dedicated adapter in `programs/HARNESSES.typify`. Its seat kind can select shared policies or a kept program home independently of that choice. [Write a seat adapter](Write-a-seat-adapter.md) · [Launch declarations](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/declarations.md)

A Claude seat can use the native terminal interface with the adapter included in the frame. The receiving site registers `workplace-adapt-claude` in its harness catalog. The seat supplies the role-specific flags as literal arguments:

```typify
harness : claude
arguments : ["-n", "Reviewer", "--model", "sonnet"]
```

The adapter starts the installed Claude CLI in the seat’s terminal and leaves interactive permission decisions to Claude. Its mail capability is manual. An idle process alone gives the carrier no evidence that the CLI has read a letter. [Write a seat adapter](Write-a-seat-adapter.md) · [Use the Matrix offices](Matrix-offices.md)

For an API-billed seat, include the Runtime layer, declare a view and place one authentication declaration in the seat's `RUNTIME.typify`. Supply the corresponding key in the operator-owned `.env` next to `workplace.json` or through the existing scoped `values.json`.

| Authentication declaration | Variable delivered to that seat |
| -------------------------- | ------------------------------- |
| `auth : claude-api`        | `ANTHROPIC_API_KEY`             |
| `auth : codex-api`         | `OPENAI_API_KEY`                |
| `auth : agy-api`           | `GEMINI_API_KEY`                |

A site with only one API provider needs only that provider's key. Existing signed-in CLI seats can keep using their saved login. The provider CLI owns authentication and billing. For example, Antigravity's key mode also requires selecting the Gemini provider in the CLI settings. [Antigravity authentication](https://antigravity.google/docs/install/) · [Codex authentication](https://developers.openai.com/codex/auth/) · [Claude Code authentication](https://code.claude.com/docs/en/authentication)

Use mode 0600 for the site's `.env`. Keep the actual key out of the committed site plan, command line and ordinary environment declarations. The operator reference documents scope precedence, quoting and which values an expected name can take. [Private homes and runtime values](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/homes-runtime.md)
