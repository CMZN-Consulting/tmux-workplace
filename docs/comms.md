# Mail and reach declarations

The optional Comms body records two policy terms. It supplies no carrier, mailbox binding, tmux operation or network restriction. The accepted Typify reader remains pinned. Native validation checks formation and recorded event emission; independent frame and runtime measurements establish the operational properties.

## Delivery and persistent storage

`workplace up` starts the carrier from the verified build when the plan declares mail. For a site with floors, each running floor serves its own writers and all floors commit deliveries to one private Git store. `workplace status` shows the store path and the seat-visible mailbox path. `workplace down` stops the carrier with its floor.

For a new mail-enabled site the store is `$WORKPLACE_CONFIG/comms`, beside `BUILD`. It contains the `mail` branch plus each seat’s `in` and `sent` directories. An operator can inspect delivered messages with `git -C "$WORKPLACE_CONFIG/comms" log` after bringing the entire workplace down or deleting its build. The declared `mail : PATH` remains the mailbox path seats see. Enforced views mask the config clone and private workplace state and expose the individual mailbox. Unenforced seats share the operator’s Unix account and its filesystem access.

Choose a different archive **before the first mail build** by setting `WORKPLACE_COMMS_DIR=archives/mail` in the configuration clone’s owner-only `.env`. Create the parent `archives` first. The setting accepts an absolute or relative physical path beneath the masked configuration clone, or `@state` for the private workplace state’s `mail` directory. A process environment setting takes precedence. An arbitrary host path outside these existing masks could expose everyone's letters to an enforced seat, so the build refuses it. Add the chosen archive path to the deployment’s Git ignore file.

For a new archive, the workplace records its physical path in the symbolic link `S/mail`. Existing operator tools can still read mail through that path. An older frame that requires a physical directory there will refuse to build. If the archive registration is lost while queues or floor journals survive, restore the matching archive and registration. The build refuses a replacement location even when an operator explicitly selects one. Older installations with a physical `S/mail` repository continue using it automatically. No move is required.

For a backup that can **resume delivery**, stop all floors and save the Git archive **and** the matching workplace state directory `S` (reported by `status` or in the sealed `mail.json`). The state holds the archive registration, outboxes, receipts, pending notifications, counters and per-floor journals. Also back up the declared mailbox directory for trusted-floor physical client endpoints that may hold pending submissions. Keep each directory at its original physical location for a restart. Site-owned notes and room-chat records are separate data and need their own backup if the site uses them.

## Declarations

| Form position                                   | Recorded term                                    |
| ----------------------------------------------- | ------------------------------------------------ |
| programs/COMMS.typify: `mail : PATH`            | `mail PATH`                                      |
| COMMS.typify at workplace, office, room or seat | `reach A B C SCOPE ACTION TA TB TC TSCOPE STATE` |

Each source scope comes from its file position. Unused structural keys are the literal `-`. Targets have four explicit forms:

```text
reach : mail workplace = allowed
reach : grab office harbor = allowed
reach : write room harbor/dock = banned
reach : record seat harbor/dock/pilot = allowed
```

ACTION is mail, grab, write or record. STATE is allowed or banned. Record is the Logs action; its meaning and default belong to the Logs contract. No record policy is inferred here.

Intermediate terms reach-workplace, reach-office, reach-room and reach-seat translate to the single canonical reach primitive. Native ensures require the named source office, room or seat and the named target office, room or seat to exist. A workplace selector has no structural key to look up. Keys in target captures use distinct class names from file-context captures. The auxiliary shadow cells are bookkeeping; the frame reads every recorded event with its origin, including equal duplicates and conflicting values.

Mail is formed only in the workplace file, with the ordinary workplace-path class: canonical absolute path, canonical relative path or dot. The layer does not inspect the filesystem or enforce a multiplicity. The frame allows one value for the workplace: equal mail terms count once and retain every origin; different values refuse with each value and its origins. It also owns path protection and all mailbox construction.

For mail, grab and write on a site without floors, the fold first filters terms matching the asking seat, target and action, then takes the narrowest asking scope and, within it, the narrowest target scope; with no matching term, mail is allowed and grab/write are banned, and clearance and structural-key values give no communication authority. On a site without floors, an explicit ban or allowance overrides only through that scoped selection; neither a later line nor a lower clearance wins by itself. On a site with floors (`libexec/fold.jq`, `CONTRACT.md` C54), precedence runs in order: first, cross-office mail is banned if either office declares `mail-contact` and that office's seat is not the named contact; next, any matching ban wins over any allowance; next, for intra-office grab in an office declaring `observe-juniors`, the grab is allowed only when the asking room precedes the target room in the plan's window order and banned otherwise; next, an explicit office-to-same-office mail allowance permits an enforced-floor asker to mail a peer or room above inside its office; next, remaining matching explicit allowances apply by narrowest scope; and with no matching term an enforced-floor asker defaults to grab in its own room and grab and mail toward lower-cleared sub-rooms of its office (never write), while an unenforced-floor asker has no default (mail included).

Conflicts are global. Reach terms with the same whole asking selector, action and whole target selector but different states refuse the plan even when a narrower term would mask them. Equal terms count once and retain all origins. This remains a frame decision; the declaration records both events.

The frame refuses reach without mail, a Comms term with a seat having no view, and the mailbox/path conflicts of the Comms contract. A mail path cannot be slash, inside the configuration clone or beneath a hidden row; a seat's directory/program cannot lie at or beneath it. A statement or label at the mailbox path or below it is also refused. Build checks that the resolved path is an existing directory and does not contain or lie in the state directory. Relative mail paths join the workplace root, separately from the configuration clone.

The request contract admits grab counts from 1 to 5,000 in decimal with no leading zero, defaulting to 200. A repeated head word is refused. A write has empty text or one line, optionally followed by one framing LF; other line structure is refused. CR is a forbidden control character in both head and text, and the text is at most 4,096 bytes. These are carrier decisions, not Typify form checks.

Before any measurement, the declaration author freezes independent terms, source origins, per-seat reach and request decisions privately. The carrier and view implementation are not read to derive those predictions. Equal-value coalescing, global conflict refusal and the request boundaries above follow the Comms clarification of 2026-11-12T19:25Z.

See tests/fixtures/comms-workplace/ for the invented five-seat source overlay. Its preparation copies selected source only; it starts no carrier or workplace and supplies no runtime credential.
