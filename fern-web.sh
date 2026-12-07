#!/usr/bin/env bash
# Start (or restart) Fern for the phone: fern_web.py in the background, log in .fern-web.log.
# Usage: ./fern-web.sh        → prints the address to paste into fcad (⌄ My PC · Fern)
#        ./fern-web.sh stop
# Why a pid file: searching processes by name ("pkill -f fern_web") also hits the shell
# that runs the search, so we remember the exact process id instead.
cd "$(dirname "$0")" || exit 1
pidfile=.fern-web.pid
if [ -f $pidfile ] && kill -0 "$(cat $pidfile)" 2>/dev/null; then   # kill -0 = "does it exist?", sends nothing
  kill "$(cat $pidfile)" && echo "stopped $(cat $pidfile)"
fi
rm -f $pidfile
[ "$1" = stop ] && exit 0
# the real one, if one was started by hand earlier (match only the python process itself)
for p in $(pgrep -x python3 ; pgrep -x python); do
  grep -qa fern_web.py /proc/$p/cmdline 2>/dev/null && kill $p && echo "stopped old $p"
done
nohup .venv/bin/python fern_web.py > .fern-web.log 2>&1 &
echo $! > $pidfile
sleep 3
cat .fern-web.log                                 # the address with the key
