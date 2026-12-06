# Check a workplace's sites from HQ

Run this from the frame checkout on the machine that will coordinate builds. HQ needs the Typify reader, Python 3.9 or later and the usual planning tools. A workplace with remote sites also needs the OpenSSH client on HQ and noninteractive public-key SSH and SCP access to each remote account.

```sh
bin/workplace build --check-sites sites.json
```

A single-site inventory can be as small as this. The local hostname becomes the site name, and the site is HQ.

```json
{
  "plans": { "starter": "./foundation" },
  "sites": [{ "endpoint": "local", "plan": "starter" }]
}
```

With multiple sites, name HQ once in the inventory. It must match the effective name of the one local endpoint. An explicit site name overrides the observed hostname. Final names must be unique. Two sites can share both their plan and their SSH identity.

```json
{
  "hq": "Office",
  "plans": {
    "office": { "root": "./office", "config": "./office/config" },
    "workers": "./worker-plan"
  },
  "sites": [
    { "name": "Office", "endpoint": "local", "plan": "office" },
    {
      "endpoint": "builder@node-a.example.org",
      "plan": "workers",
      "identity": "./keys/nodes.pem",
      "directory": "/srv/workplace"
    },
    {
      "endpoint": "builder@node-b.example.org",
      "plan": "workers",
      "identity": "./keys/nodes.pem",
      "directory": "/srv/workplace"
    }
  ]
}
```

Plan sources and identity paths are relative to the inventory file. A plan directory can hold `workplace.json` directly or in `config/`. In the explicit object form, both paths are relative to the inventory and the config must be inside or equal to the root. Floor configurations belong to the site plan. Each site's optional `directory` is an absolute path on that site. It defaults to the configuration directory on HQ and to `$HOME/workplace` on a remote site.

A remote endpoint may be an SSH config alias. Use a configured identity or the site's `identity` field, an optional numeric `port`, and an optional inventory-level `ssh_config` file. Verify host keys through your normal SSH setup first. The check requires a trusted host key and authenticates as a non-root account. The host owner manages the server's login policies and ordinary recovery access.

## What the result means

HQ compiles each distinct plan source in scratch space using the frame's planner. It tests hosts against the resulting program requirements and minimum versions, exercises unprivileged bubblewrap when the plan needs it, and checks directory permissions at the proposed destination or its nearest existing parent. On each remote it downloads the existing `/bin/sh` with SCP and compares its digest with one read over SSH.

The output has one line per declared site, in inventory order. HQ carries the suffix ` (HQ)`. Exit code zero means every site passed these checks. Any failed site makes the command exit nonzero. The check leaves site installations and existing `PLAN/` and `BUILD/` directories in place. A green check establishes tool availability, read transfer and basic destination permissions. Disk space, upload, per-host plan materialization and activation need separate verification. The existing `workplace build` still builds one local configuration.
