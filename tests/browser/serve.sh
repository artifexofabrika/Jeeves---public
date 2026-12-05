#!/bin/bash
# Serves the repo so the browser tests can run. Then open, in a browser:
#   http://<this-host>:8899/tests/browser/parse.html
#   http://<this-host>:8899/tests/browser/tap.html
cd "$(dirname "$0")/../.." || exit 1
PORT="${1:-8899}"
echo "serving $(pwd) on port $PORT"
pkill -f "[h]ttp.server $PORT" 2>/dev/null
sleep 0.5
setsid nohup python3 -m http.server "$PORT" --bind 0.0.0.0 </dev/null >/tmp/jeeves-browser-tests.log 2>&1 &
sleep 1
curl -s -o /dev/null -w "parse.html %{http_code}\n" "http://127.0.0.1:$PORT/tests/browser/parse.html"
curl -s -o /dev/null -w "tap.html   %{http_code}\n" "http://127.0.0.1:$PORT/tests/browser/tap.html"
echo "stop it with: pkill -f 'http.server $PORT'"
