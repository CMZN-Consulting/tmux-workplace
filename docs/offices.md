# Import an office

A site can mount a reusable office on any floor that houses offices. The office supplies rooms, seats, working directories and launch programs. The site owns the floor, credentials, permissions, mail routes and storage. Review the export's launch commands and access declarations as you would your own site source.

Check the receiving site's Start declaration against the exported seats. Start versions 3 and 4 select a dedicated adapter for each named agent and accept a separate literal argument list. Each Matrix export keeps its per-seat role arguments and uses the receiving site’s Claude adapter. The Matrix guide also lists the starter for the original direct-command exports. [Matrix office compatibility](handbook/Matrix-offices.md)

Copy the export into the site's configuration directory and add an entry to the existing `workplace.json`. For example, these two office packages share one floor:

```json
{
  "offices": [
    { "source": "offices/brainstorm", "floor": "foundation" },
    { "source": "offices/simulation", "floor": "foundation" }
  ]
}
```

Keep the existing `layers` and `floors` fields. Each `source` is a directory named `offices/KEY` under the configuration directory. Keep its reviewed files in the site version you deploy. The planner makes no network requests for offices. Put any runtime programs or method checkouts the office needs in the working directories its seats declare.

## Publish an export

For an office with key `review`, publish a directory containing these two entries:

```text
STRUCTURE.typify
OFFICE[review]/ROOM[desk]/SEAT[reviewer]/DIRECTORIES.typify
OFFICE[review]/ROOM[desk]/SEAT[reviewer]/run/START.typify
```

Write the office and its rooms and seats in `STRUCTURE.typify`, in the Foundation site's declaration syntax:

```typify
office : review = Review
room : review / desk = Desk : tiled
seat : Reviewer = review / desk / reviewer
```

The first line names the exported office. The site manifest supplies its floor. Write each seat's regular programs in the matching subtree. For example, `DIRECTORIES.typify` can contain `agent : none` and `directory : seats/reviewer`; `run/START.typify` can contain `command : ["bash"]`. For a named agent, the site declares the kind once in its `programs/KINDS.typify`. An export shares those site declarations. To add site-specific seat policy such as `RUNTIME.typify`, place that file under the matching office, room and seat in the site’s own `programs/` tree. A second file with the same program path is refused.

`workplace plan` builds a private copy of the site programs, appends the office structure with its selected floor, copies the scoped subtree and runs the normal Typify reader. The plan manifest records each export file's digest. Run `workplace plan` and `workplace build` again after changing a package. Duplicate office keys, seat names and mismatched seat programs fail validation. A site with different room or seat forms needs to align its Structure declaration with the exported forms before importing.
