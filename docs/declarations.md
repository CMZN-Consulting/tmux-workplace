# tmux-workplace declaration layers

Structure, Access, Agents and Host are the shared base layers for a workplace. The optional Identity layer declares which seats hold keys. Optional Homes and Runtime layers declare a kind's private program home and required runtime environment names. Optional Comms and Logs layers record communication reach and pane-recording policy. The optional SSH layer names key files and records scoped grants. The Typify reader validates programs and prints their terms. The frame executes the primitives and applies the recorded policy. For a complete planning example with the released reader, start with the [five-seat W4 workplace](../tests/fixtures/ssh-workplace/README.md).

`LanguageDeclarations.typify` assembles the four current base bodies in that order with one header. A configuration's `workplace.json` selects relative layer paths, and the frame assembles their complete bodies without editing lines. The Identity fixture additionally selects Identity. Shared layers contain no workplace identity or chosen filesystem root. Source files contain no comments.

Resource paths use `workplace-path`, the ordinary union of canonical absolute paths, canonical relative paths and `.`. Both captures and receiving signatures preserve the authored string. The frame joins relative resource slots before folding and applying them. A directory's first authored value supplies Start's directory context; the reader no longer joins it. A command's program path inside JSON is checked and resolved by the frame, while subsequent words and environment values remain literal. [The path-slot inventory](path-slots.md) lists every position and the exact boundary.

In `programs/WORKPLACE.typify`, declare `clearance-scale : turned` when using clearances or labels. Zero is the highest clearance. A room takes its own clearance if declared, otherwise its office's. Its seats share that number. A numbered label clears a room whose number is at most the label's number. A `closed` label clears no room. A seat can still carry its own `view` statements. The frame resolves the effective view using those statements, ancestor paths and label rules. The [frame contract](../CONTRACT.md) specifies the fold.

A flat kinds registry declares each name once, and a seat selects a registered kind or none. Native ensures and counts reject unknown, absent, duplicate and mixed selections. Kind shared places use ordinary view statements. A private program home is a separate declaration of the optional Homes layer, never a shared writable kind directory. The interface remains the six executable names server, session, window, pane, arrange and start. Provenance paths remain relative source addresses; they are never resource slots. The Structure body checks display-name uniqueness but does not independently reject different display names sharing a seat key; the frame retains its structural checks.

Sites using the Foundation structure can [import a reusable office](offices.md).

## Choose a seat's harness

A **harness** is the program that runs a model's turns in a seat. A site can name its launch command once and select that name in several seats. The reference Host layer offers two example names, `local-base` and `coding`. Supply the executable and arguments for each name you use in `programs/HARNESSES.typify`. These example paths belong to the site:

```typify
local-base : ["tools/run-local-model", "--interactive"]
coding : ["tools/run-coding-assistant"]
```

A seat with a named `agent` in `DIRECTORIES.typify` can put one line in `run/START.typify`:

```typify
harness : local-base
```

Two seats of one kind can choose different harnesses. Seats of different kinds can use the same harness. An ordinary terminal uses `command : ["/bin/sh"]`. A direct command works for any seat and needs no harness catalog. Typify checks that each seat has exactly one start and that the selected name has one command. The first directory in the seat's `DIRECTORIES.typify` supplies the working directory. Arguments are separate JSON strings, including strings with spaces. Program paths follow the [ordinary command path rules](path-slots.md).

To add a name, copy a unary constructor, its form and count in the site's `Harnesses` declaration, then copy its matching selector form in `Start` and point it at that constructor. Both are in the [Host layer](../layers/Host.typify). Fill in the command in `HARNESSES.typify`. The reader resolves these declarations to the existing five-argument `start` operation at plan time. Kind still controls the program home and kind-specific notice policy. A site that needs different vendor state or notification behavior must supply those separately.

`tests/fixtures/reader-workplace/` preserves the historical absolute-path reference, its four archived layers and generated PLAN/. Its raw-path reader plan is 63418a5f… and its independently compared 78-row view is cd4e82c6…, written by the frame at f4ea33f.

`tests/fixtures/relative-workplace/` reproduces the same historical layers and programs in absolute and relative editions. The identity, home/runtime, comms and logs fixtures below document stages of the declaration language under their recorded frame revisions. The W4 preparer applies the current layers and room policy to its inherited source.

`tests/fixtures/identity-workplace/` holds three independent key-selection inputs. Its preparation script uses the reference layers plus the current Identity body, and copies no PLAN/. `key : held` or `key : none` records `key A B C SCOPE STATE`; the frame contract supplies scoped selection, default none and same-scope conflict refusal. The auxiliary key-records cell is not that decision. No key is generated by the declarations, and cryptographic and socket mechanisms remain outside this source.

`tests/fixtures/home-runtime-workplace/` adds the optional Homes and Runtime bodies to the relative five-seat fixture. Its HOME files record kept/scratch selection, additional home-relative variables and a seed-program path. RUNTIME files record required names at four structural scopes; no supplied value is in those files or in a native plan. The layer checks ordinary classes and declared targets, while the frame owns equality, conflicts, variable protection and runtime delivery. [The home/runtime contract](homes-runtime.md) distinguishes this formation boundary from initialization, isolation and secret handling. Independent expected events and outcomes stay outside the repository until comparison.

`tests/fixtures/comms-workplace/` adds the optional Comms body to the accepted home/runtime source, with one mail path and thirteen reach statements. It checks declared source and target structure without deciding permissions. `tests/fixtures/logs-workplace/` adds four contextual Logs bodies, explicit pane selection, a file chain sink, a record path and record-read reach statements. Each preparer copies source only. Independent reach tables, fold refusals, request decisions and expected origins stay private until comparison. [Comms](comms.md) and [Logs](logs.md) describe which decisions belong to the frame; neither layer implements a carrier, keeper, trace or socket mechanism.

`tests/fixtures/ssh-workplace/` adds Identity and SSH to the same invented source. Its key names exercise Unicode and punctuation through existing text fields; its paths name no real key. [SSH grants](ssh-grants.md) separates native formation and emitted events from name validation, Identity filtering, file visibility, agent loading and signing behavior owned by the frame. Preparation runs no reader, frame or key tool.

For any integration use a fresh isolated root and a new configuration clone. Never replace an existing workplace. The frame generates exactly `workdir : ROOT` and `server : NAME : CONF`, each with a newline, where ROOT is the actual root, NAME follows the clone-path rule, and CONF is the raw configuration path. Program addresses and source line counts are preserved. No command here starts a server.
