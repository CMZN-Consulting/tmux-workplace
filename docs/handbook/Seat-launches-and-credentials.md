A seat has a **kind** and a **launch command**. The kind can select shared policies or a kept program home. Its `run/START.typify` chooses the actual process. An ordinary shell uses `command : ["/bin/sh"]`. A named launch such as `harness : local-base` resolves to the site's argument list in `programs/HARNESSES.typify`. [Launch declarations](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/declarations.md)

For an API-billed seat, include the Runtime layer, declare a view and place one authentication declaration in the seat's `RUNTIME.typify`. Supply the corresponding key in the operator-owned `.env` next to `workplace.json` or through the existing scoped `values.json`.

| Authentication declaration | Variable delivered to that seat |
| -------------------------- | ------------------------------- |
| `auth : claude-api`        | `ANTHROPIC_API_KEY`             |
| `auth : codex-api`         | `OPENAI_API_KEY`                |
| `auth : agy-api`           | `GEMINI_API_KEY`                |

A site with only one API provider needs only that provider's key. Existing signed-in CLI seats can keep using their saved login. The provider CLI owns authentication and billing. For example, Antigravity's key mode also requires selecting the Gemini provider in the CLI settings. [Antigravity authentication](https://antigravity.google/docs/install/) · [Codex authentication](https://developers.openai.com/codex/auth/) · [Claude Code authentication](https://code.claude.com/docs/en/authentication)

Use mode 0600 for the site's `.env`. Keep the actual key out of the committed site plan, command line and ordinary environment declarations. The operator reference documents scope precedence, quoting and which values an expected name can take. [Private homes and runtime values](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/homes-runtime.md)
