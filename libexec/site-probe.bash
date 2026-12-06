# The HQ supplies destination, remote, programs and versioned as Bash data on stdin.
export LC_ALL=C
problem() { printf 'problem\t%s\n' "$*"; }
name=$(hostname) || exit 1
printf 'hostname\t%s\n' "$name"
if [[ $remote == yes && $EUID == 0 ]]; then problem 'remote build login is root'; fi
for program in "${programs[@]}"; do
  if ! type -P "$program" > /dev/null; then problem "missing $program"; fi
done
for program in "${versioned[@]}"; do
  type -P "$program" > /dev/null || continue
  flag=--version
  [[ $program == tmux ]] && flag=-V
  if version=$("$program" "$flag" 2> /dev/null); then
    printf 'version\t%s\t%s\n' "$program" "${version%%$'\n'*}"
  else
    problem "cannot read $program version"
  fi
done
if ! setpriv --no-new-privs -- /bin/true 2> /dev/null; then problem 'setpriv cannot set no-new-privileges'; fi
for program in "${programs[@]}"; do
  if [[ $program == bwrap ]] && type -P bwrap > /dev/null; then
    bwrap --unshare-user --unshare-pid --unshare-ipc --die-with-parent --ro-bind / / -- /bin/true \
      < /dev/null > /dev/null 2>&1 || problem 'bwrap cannot run in an unprivileged user namespace'
  fi
done

# Before staging, require an accessible directory or a parent in which to create it.
destination=${destination:-"$HOME/workplace"}
parent=$destination
while [[ ! -e $parent && ! -L $parent && $parent != / ]]; do
  parent=${parent%/*}
  parent=${parent:-/}
done
if [[ ! -d $parent || ! -x $parent || ! -w $parent ]]; then
  problem "cannot stage at $destination"
fi
if [[ -L $destination || -L $destination/BUILD || (-e $destination/BUILD && ! -d $destination/BUILD) ]]; then
  problem "invalid build location at $destination"
fi
if [[ $remote == yes ]]; then
  digest=$(sha256sum < /bin/sh) || exit 1
  printf 'transfer\t%s\n' "${digest%% *}"
fi
printf 'complete\n'
