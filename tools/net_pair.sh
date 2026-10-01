#!/usr/bin/env bash
# Online test on one machine: a host and a client of Barnyard Baash side by side.
#   tools/net_pair.sh OUTDIR SECONDS "HOST_KEYS" "CLIENT_KEYS" "EXTRA_HOST_ARGS" "EXTRA_CLIENT_ARGS"
# Keys use the flow format (0.8:space,1.5:right:1.0). Both players spawn in the
# wagon with --fe_at=240,190 on each side, so the match starts by itself.
# Screenshots land in OUTDIR/host and OUTDIR/client (SHOT=seconds between),
# logs in OUTDIR/host.log and OUTDIR/client.log. GODOT overrides the editor path.
G="${GODOT:-/c/Users/phoen/Downloads/Godot_v4.6.2-stable_win64.exe/Godot_v4.6.2-stable_win64_console.exe}"
OUT="$1"; SECS="$2"; HK="$3"; CK="$4"; HX="$5"; CX="$6"
cd "$(dirname "$0")/.." || exit 1
rm -rf "$OUT"; mkdir -p "$OUT"
PORT=$((24000 + RANDOM % 1000))
# NET_MODE=code: connect by barn code over WebRTC through the matchmaker at
# SIGNAL (default: `npm run dev` in tools/signal, ws://127.0.0.1:8787/ws).
SIGNAL="${SIGNAL:-ws://127.0.0.1:8787/ws}"
if [ "${NET_MODE:-ip}" = "code" ]; then
  HOSTNET="--net=host_code --signal=$SIGNAL"
else
  HOSTNET="--net=host --port=$PORT"
fi
timeout $((SECS + 30)) "$G" --path . -- --autotest=flow $HOSTNET --keys="$HK" \
  --shots="$OUT/host" --shot_every=${SHOT:-0.5} --seconds="$SECS" $HX > "$OUT/host.log" 2>&1 &
HP=$!
if [ "${NET_MODE:-ip}" = "code" ]; then
  CODE=""
  for i in $(seq 1 40); do
    CODE=$(grep -o "NET code=[0-9]*" "$OUT/host.log" 2>/dev/null | head -1 | cut -d= -f2)
    [ -n "$CODE" ] && break
    sleep 0.5
  done
  echo "barn code: ${CODE:-none}"
  CLIENTNET="--net=join_code:$CODE --signal=$SIGNAL"
else
  CLIENTNET="--net=join:127.0.0.1 --port=$PORT"
fi
timeout $((SECS + 30)) "$G" --path . -- --autotest=flow $CLIENTNET --keys="$CK" \
  --shots="$OUT/client" --shot_every=${SHOT:-0.5} --seconds="$((SECS - 1))" $CX > "$OUT/client.log" 2>&1 &
CP=$!
wait $HP $CP
for side in host client; do
  echo "== $side"
  grep -A6 "SCRIPT ERROR\|WARNING" "$OUT/$side.log" | grep -v "Unreferenced static\|leaked at exit\|Pages in use\|resources still\|unref (core\|PagedAllocator" | head -30
done
