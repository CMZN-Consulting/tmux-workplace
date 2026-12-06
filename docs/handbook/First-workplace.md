Use a Linux account with Bash, tmux, jq and the Typify reader. The Foundation README gives the tested reader download and digest. Start with a new directory so an existing workplace keeps its own configuration and runtime state. [Foundation setup](https://github.com/CMZN-Consulting/tmux-workplace-foundation#readme)

```sh
git clone https://github.com/CMZN-Consulting/tmux-workplace-foundation my-workplace
cd my-workplace
./workplace doctor
./workplace plan
./workplace build
./workplace up foundation
./workplace status foundation
./terminal
```

The starter opens a shell in the Main room. Detach from the outer tmux client with Ctrl-b, then d. The shell can keep running while you are detached. Use `./workplace down foundation` to stop the floor.

Edit the declarations under `config/programs/`. Running `plan` checks the changes and writes `config/PLAN/`. Running `build` prepares the files the floor will use under `config/BUILD/`. The starter README walks through adding a second seat and moving it to a new room. [Foundation examples](https://github.com/CMZN-Consulting/tmux-workplace-foundation#three-examples)
