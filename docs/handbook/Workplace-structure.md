A **site** is a host with a site plan. A multi-site inventory identifies one local HQ. Two remote hosts can use the same plan. HQ can preflight the inventory with `bin/workplace build --check-sites sites.json`. The current build command materializes one local configuration. [Site inventory and preflight](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/sites.md)

Within a site, a **floor** names a tmux configuration, socket and enforcement policy. A floor that houses offices maps each **office** to a tmux session, each **room** to a window and each **seat** to a pane. A seat's address has three components, such as `harbor/dock/pilot`. The displayed seat name can differ from its address.

| Edit                          | Effect                                                                |
| ----------------------------- | --------------------------------------------------------------------- |
| `workplace.json`              | Select the declaration layers, floors and any imported offices.       |
| `programs/STRUCTURE.typify`   | Name the site's own offices, rooms and seats and assign room layouts. |
| A seat's `DIRECTORIES.typify` | Set its kind and working directory.                                   |
| A seat's `run/START.typify`   | Choose its command or named harness.                                  |
| `programs/HARNESSES.typify`   | Bind site-defined harness names to executable argument lists.         |

An enforced floor applies the declared seat view. On an unenforced floor, programs run with the Unix account's ordinary filesystem permissions. This distinction matters when multiple seats share a host that stores operator credentials. [Declaration reference](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/declarations.md) · [Runtime checks](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/running.md)
