#!/usr/bin/env bash
# Runs ON THE LAPTOP (WSL). Drives the test battery on the two boxes over SSH.
#
#   test_files/run_test.sh push                          copy files + helpers to ~/test_files on both Pis (checks MD5s)
#   test_files/run_test.sh MODE RATE FILE [TX]           one test, e.g.  sri 1m p2p/en_1M.txt c2
#                                                        MODE qm|sri|mrm, RATE 250k|1m|2m, TX c1|c2 (default c2)
#   test_files/run_test.sh sri 250k p2p/en_1M.txt c2 stop=10   STOP both boxes 10 s in: the RX file must be an
#                                                        exact prefix of the original -> PARTIAL_OK_<n>B (needs modes
#                                                        >= 052b31d; 0227084 saves nothing -> NOT_SAVED)
#   test_files/run_test.sh nm - nm/nm_en_500B.txt [TX]   NM: TX = source, the other = relay; GO on both,
#                                                        STOP (Ctrl+C) on both after NM_SECONDS (default 20)
#   test_files/run_test.sh --plan test_files/battery.txt [BLOCK ...]   every line of a plan (or only those blocks)
#
# Boxes: C1=user@ip C2=user@ip in the environment, else PI_USER_Cn@PI_IP_Cn from the repo's .env.
# Rate: passed with --config ~/test_files/rates/<rate>.json, so the box's config.json is never touched.
# Each p2p run: stage the file on the TX stick (old root .txt -> _old/), clear the RX stick root, start the
# receiver in the background (its output goes to ~/teamc-run.log like a panel run), wait for "Radio ready",
# run the sender in the foreground (output here and in ~/teamc-run.log), wait for the receiver to exit, MD5 of
# the received file vs the original, then tools/runstats.py.
# Results: test_files/results/results.csv (one line per run) and results/<when>_<id>.log (everything).
# Do not press GO on a box while this runs. Ctrl+C here does not stop the Pis: after one, check with
#   ssh <box> "pgrep -af '[m]ain.py'"   and stop a leftover with   ssh <box> "pkill -INT -f '[m]ain.py'".
set -uo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$(dirname "$HERE")
ENV_FILE=${ENV_FILE:-$ROOT/.env}
envval() { grep -E "^$1=" "$ENV_FILE" 2>/dev/null | head -1 | cut -d= -f2- | sed 's/[[:space:]]*#.*//' | tr -d '"[:space:]'; }
C1=${C1:-$(envval PI_USER_C1)@$(envval PI_IP_C1)}
C2=${C2:-$(envval PI_USER_C2)@$(envval PI_IP_C2)}
NM_SECONDS=${NM_SECONDS:-20}
MNT=${TEAMC_MNT:-/mnt/usb}                        # the stick on the Pi (teamc-stick mounts it there)
SSH=(${TEAMC_SSH:-ssh} -o BatchMode=yes -o ConnectTimeout=5)
PY='$HOME/mtp_transciever/.venv/bin/python'      # expanded on the Pi
PAT='^/home/[^ ]+/mtp_transciever/\.venv/bin/python -u [m]ain\.py'   # [m]: never matches this command line
RESULTS=$HERE/results
CSV=$RESULTS/results.csv

say() { printf '\033[1m== %s\033[0m\n' "$*"; }
box() { case $1 in c1) echo "$C1" ;; c2) echo "$C2" ;; *) echo "bad box '$1' (c1|c2)" >&2; exit 2 ;; esac; }
other() { [ "$1" = c1 ] && echo c2 || echo c1; }
rsh() { local t=$1; shift; "${SSH[@]}" "$t" "$@" </dev/null; }
running() { rsh "$1" "pgrep -f '$PAT' >/dev/null"; }
loglines() { rsh "$1" 'wc -l 2>/dev/null < ~/teamc-run.log || echo 0' | tr -d '[:space:]'; }
logsince() { rsh "$1" "tail -n +$(( $2 + 1 )) ~/teamc-run.log 2>/dev/null"; }
stick_md5() {   # md5 of a file at the stick root, or MISSING
  rsh "$1" "sudo -n teamc-stick mount >/dev/null && { md5sum 2>/dev/null < \"$MNT/$2\" | cut -d' ' -f1; }; \
            sync; sudo -n teamc-stick umount >/dev/null" | head -1 | grep . || echo MISSING
}
stick_stat() {  # "size md5" of a file at the stick root, or "0 MISSING"
  rsh "$1" "sudo -n teamc-stick mount >/dev/null && { f=\"$MNT/$2\"; [ -f \"\$f\" ] && echo \"\$(stat -c %s \"\$f\") \$(md5sum < \"\$f\" | cut -d' ' -f1)\"; }; \
            sync; sudo -n teamc-stick umount >/dev/null" | head -1 | grep . || echo "0 MISSING"
}
start_bg() {    # start main.py detached on a box (SIGINT stays live: setsid, not a shell background job)
  rsh "$1" "cd ~/mtp_transciever && setsid -f bash -c 'exec $PY -u main.py $2 >> ~/teamc-run.log 2>&1' \
            </dev/null >/dev/null 2>&1"
}
wait_exit() {   # wait until main.py has exited on a box, up to $2 s
  local t=0
  while running "$1"; do
    [ $t -ge "$2" ] && { echo "  still running after $2 s"; return 1; }
    sleep 2; t=$((t + 2))
  done
}
wait_ready() {  # wait for "Radio ready" (or an early exit) in the box log after line $2, up to $3 s
  local t=0
  while [ $t -lt "$3" ]; do
    logsince "$1" "$2" | grep -q 'Radio ready' && return 0
    running "$1" || { echo "  main.py exited before the radio was ready:"; logsince "$1" "$2" | tail -5; return 1; }
    sleep 1; t=$((t + 1))
  done
  echo "  no 'Radio ready' after $3 s (going on)"
}
csv_row() {
  mkdir -p "$RESULTS"
  [ -f "$CSV" ] || echo "when,id,mode,rate,file,bytes,tx,rx,tx_exit,send_s,packets,ms_per_packet,file_kbps,result,log" > "$CSV"
  echo "$*" >> "$CSV"
}
preflight() {
  local b
  for b in c1 c2; do
    rsh "$(box $b)" true || { echo "$b ($(box $b)) not reachable"; return 1; }
    if running "$(box $b)"; then echo "$b: a main.py is already running (panel GO or a leftover): stop it first"; return 1; fi
  done
}

push() {   # generated files + any .txt at the test_files root (course files, e.g. the pretest file), MD5-checked
  local b t extra=()
  ( cd "$HERE" && shopt -s nullglob && f=() && for x in *.txt; do [ "$x" = battery.txt ] || f+=("$x"); done && { [ ${#f[@]} -eq 0 ] || md5sum "${f[@]}"; } > EXTRA.md5 )
  mapfile -t extra < <(cd "$HERE" && cut -d' ' -f3- EXTRA.md5)
  [ ${#extra[@]} -gt 0 ] && echo "course files: ${extra[*]}"
  for b in c1 c2; do
    t=$(box $b); say "push to $b ($t)"
    tar -C "$HERE" -cf - p2p nm rates stage.sh setrate.py MANIFEST.md5 EXTRA.md5 "${extra[@]}" \
      | "${SSH[@]}" "$t" 'mkdir -p ~/test_files && tar -C ~/test_files -xf - && cd ~/test_files && md5sum --quiet -c MANIFEST.md5 && { [ ! -s EXTRA.md5 ] || md5sum --quiet -c EXTRA.md5; } && echo "  all files identical"' \
      || echo "  PUSH FAILED on $b"
  done
}

run_p2p() {   # MODE RATE FILE TXBOX [STOP_AFTER_S]
  local mode=$1 rate=$2 file=$3 txb=$4 stop=${5:-} rxb tx rx id out log n_rx n_tx when txexit line sent packets ms kbps
  local result want got size args
  rxb=$(other "$txb"); tx=$(box "$txb"); rx=$(box "$rxb")
  [ -f "$HERE/$file" ] || { echo "no file $HERE/$file (run make_test_files.py)"; return 1; }
  [ -f "$HERE/rates/$rate.json" ] || { echo "rate must be 250k, 1m or 2m"; return 1; }
  when=$(date +%Y%m%d-%H%M%S); id="${mode}_${rate}_$(basename "$file" .txt)_${txb}to${rxb}${stop:+_stop${stop}s}"
  out="rx_${id}.txt"; log="$RESULTS/${when}_${id}.log"; mkdir -p "$RESULTS"
  say "$id  ($(stat -c %s "$HERE/$file") B, $txb -> $rxb${stop:+, STOP on both after $stop s})" | tee "$log"
  preflight | tee -a "$log"; [ "${PIPESTATUS[0]}" = 0 ] || return 1
  rsh "$tx" "bash ~/test_files/stage.sh ~/test_files/$file" 2>&1 | tee -a "$log"
  [ "${PIPESTATUS[0]}" = 0 ] || { echo "staging failed" | tee -a "$log"; return 1; }
  rsh "$rx" "bash ~/test_files/stage.sh --clear" 2>&1 | tee -a "$log"
  args="--config ~/test_files/rates/$rate.json"
  n_rx=$(loglines "$rx"); n_tx=$(loglines "$tx")
  start_bg "$rx" "--mode $mode --role rx $args --out $out"
  wait_ready "$rx" "$n_rx" 20 | tee -a "$log"
  if [ -z "$stop" ]; then
    echo "-- TX ($txb) --" >> "$log"
    rsh "$tx" "set -o pipefail; cd ~/mtp_transciever && $PY -u main.py --mode $mode --role tx $args 2>&1 | tee -a ~/teamc-run.log" | tee -a "$log"
    txexit=${PIPESTATUS[0]}
    wait_exit "$rx" 60 | tee -a "$log"
    if [ "${PIPESTATUS[0]}" != 0 ]; then
      # the receiver waits up to 35 s (modes 0227084) / 160 s (052b31d on) for a packet: STOP it like the panel
      echo "  receiver still running 60 s after the sender ended: STOP (Ctrl+C) to it" | tee -a "$log"
      rsh "$rx" "pkill -INT -f '$PAT' || true"; wait_exit "$rx" 45 | tee -a "$log"
    fi
  else
    start_bg "$tx" "--mode $mode --role tx $args"
    sleep "$stop"
    rsh "$tx" "pkill -INT -f '$PAT' || true"; rsh "$rx" "pkill -INT -f '$PAT' || true"
    echo "  STOP (Ctrl+C) sent to both after $stop s" | tee -a "$log"
    wait_exit "$tx" 45 | tee -a "$log"; wait_exit "$rx" 45 | tee -a "$log"
    { echo "-- TX ($txb) --"; logsince "$tx" "$n_tx"; } >> "$log"
    txexit=stopped
  fi
  { echo "-- RX ($rxb) --"; logsince "$rx" "$n_rx"; } >> "$log"
  want=$(md5sum < "$HERE/$file" | cut -d' ' -f1)
  read -r size got < <(stick_stat "$rx" "$out")
  if [ "$got" != "$want" ] && [ "$got" != MISSING ]; then      # re-read once: a transient read must not fail a run
    echo "  RX stick: $size B md5 $got (want $want): re-reading in 3 s" >> "$log"; sleep 3
    read -r size got < <(stick_stat "$rx" "$out")
  fi
  echo "  RX stick: $out $size B md5 $got (original $want)" >> "$log"
  if [ "$got" = "$want" ]; then result=MD5_OK
  elif [ "$got" = MISSING ]; then result=NOT_SAVED
  elif [ "$(head -c "$size" "$HERE/$file" | md5sum | cut -d' ' -f1)" = "$got" ]; then result="PARTIAL_OK_${size}B"
  else result=MD5_DIFF; fi
  line=$(grep -oE 'Sent [0-9]+ bytes as [0-9]+ payload bytes \([a-z]+\) in [0-9]+ packets in [0-9.]+s' "$log" | tail -1)
  sent=$(sed -E 's/.* in ([0-9.]+)s$/\1/' <<<"$line"); packets=$(sed -E 's/.* in ([0-9]+) packets.*/\1/' <<<"$line")
  if [ -n "$line" ]; then
    ms=$(awk -v s="$sent" -v p="$packets" 'BEGIN{printf "%.3f", p ? s*1000/p : 0}')
    kbps=$(awk -v s="$sent" -v b="$(stat -c %s "$HERE/$file")" 'BEGIN{printf "%.1f", (s > 0) ? b*8/s/1000 : 0}')
  else sent=; packets=; ms=; kbps=; fi
  { echo "-- runstats --"; python3 "$ROOT/tools/runstats.py" --c1 "$C1" --c2 "$C2" 2>&1; } >> "$log"
  echo "RESULT $id: $result  tx_exit=$txexit  send=${sent:-?}s  packets=${packets:-?}  ms/packet=${ms:-?}  file kbps=${kbps:-?}" | tee -a "$log"
  csv_row "$when,$id,$mode,$rate,$file,$(stat -c %s "$HERE/$file"),$txb,$rxb,$txexit,$sent,$packets,$ms,$kbps,$result,$(basename "$log")"
  if [ -n "$stop" ]; then [[ "$result" == PARTIAL_OK* || "$result" == MD5_OK ]]; else [ "$result" = MD5_OK ]; fi
}

run_nm() {    # FILE TXBOX (source)
  local file=$1 txb=$2 rxb tx rx id log when n_tx n_rx want c_tx c_rx r_tx r_rx result
  rxb=$(other "$txb"); tx=$(box "$txb"); rx=$(box "$rxb")
  [ -f "$HERE/$file" ] || { echo "no file $HERE/$file"; return 1; }
  when=$(date +%Y%m%d-%H%M%S); id="nm_$(basename "$file" .txt)_${txb}src"; log="$RESULTS/${when}_${id}.log"; mkdir -p "$RESULTS"
  say "$id  ($(stat -c %s "$HERE/$file") B, source $txb, relay $rxb, STOP after ${NM_SECONDS} s)" | tee "$log"
  preflight | tee -a "$log"; [ "${PIPESTATUS[0]}" = 0 ] || return 1
  rsh "$tx" "bash ~/test_files/stage.sh ~/test_files/$file" 2>&1 | tee -a "$log"
  rsh "$rx" "bash ~/test_files/stage.sh --clear" 2>&1 | tee -a "$log"     # no stale output.txt
  n_tx=$(loglines "$tx"); n_rx=$(loglines "$rx")
  start_bg "$rx" "--mode nm --role rx"; sleep 3
  start_bg "$tx" "--mode nm --role tx"
  echo "  both nodes started (GO); STOP in ${NM_SECONDS} s" | tee -a "$log"; sleep "$NM_SECONDS"
  rsh "$tx" "pkill -INT -f '$PAT' || true"; rsh "$rx" "pkill -INT -f '$PAT' || true"
  echo "  STOP sent (Ctrl+C) to both" | tee -a "$log"
  wait_exit "$tx" 45 | tee -a "$log"; wait_exit "$rx" 45 | tee -a "$log"
  { echo "-- source ($txb) --"; logsince "$tx" "$n_tx"; echo "-- relay ($rxb) --"; logsince "$rx" "$n_rx"; } >> "$log"
  # NMP-1 sends at most 854 bytes: a longer file is truncated with a warning (Sofia's code), not refused
  want=$(head -c 854 "$HERE/$file" | md5sum | cut -d' ' -f1)
  c_tx=$(stick_md5 "$tx" output.txt); c_rx=$(stick_md5 "$rx" output.txt)
  if [ "$c_tx" != "$want" ] || [ "$c_rx" != "$want" ]; then
    echo "  first read: source $c_tx, relay $c_rx (want $want): re-reading in 3 s" >> "$log"; sleep 3
    [ "$c_tx" = "$want" ] || c_tx=$(stick_md5 "$tx" output.txt)
    [ "$c_rx" = "$want" ] || c_rx=$(stick_md5 "$rx" output.txt)
  fi
  echo "  output.txt md5: source $c_tx, relay $c_rx (want $want)" >> "$log"
  for v in tx rx; do
    local got; [ $v = tx ] && got=$c_tx || got=$c_rx
    if [ "$got" = "$want" ]; then printf -v "r_$v" OK; elif [ "$got" = MISSING ]; then printf -v "r_$v" NONE; else printf -v "r_$v" DIFF; fi
  done
  result="source:$r_tx relay:$r_rx"
  echo "RESULT $id: output.txt  $txb (source) $r_tx,  $rxb (relay) $r_rx   (nm_over_855B: OK = the first 854 B, NMP-1 truncates)" | tee -a "$log"
  csv_row "$when,$id,nm,1m,$file,$(stat -c %s "$HERE/$file"),$txb,$rxb,,,,,,$result,$(basename "$log")"
  [ "$r_tx $r_rx" = "OK OK" ]
}

run_one() {   # MODE RATE FILE [TX] [stop=S]
  local mode=${1:?mode} rate=${2:?rate} file=${3:?file} txb=${4:-c2} stop=${5:-}
  stop=${stop#stop=}
  box "$txb" >/dev/null || return 2
  case $mode in
    qm|sri|mrm) run_p2p "$mode" "$rate" "$file" "$txb" "$stop" ;;
    nm) run_nm "$file" "$txb" ;;
    *) echo "mode must be qm, sri, mrm or nm"; return 2 ;;
  esac
}

run_plan() {  # PLAN [BLOCK ...]
  local plan=$1; shift
  local blocks=" $* " n=0 ok=0 fail=0 b mode rate file txb rest
  while read -r b mode rate file txb rest <&3; do
    [[ -z "$b" || "$b" == \#* ]] && continue
    [ "$blocks" != "  " ] && [[ "$blocks" != *" $b "* ]] && continue
    n=$((n + 1))
    if run_one "$mode" "$rate" "$file" "$txb" ${rest%% *}; then ok=$((ok + 1)); else fail=$((fail + 1)); fi
    sleep 2
  done 3< "$plan"
  say "plan done: $n runs, $ok passed, $fail failed or not verified  (test_files/results/results.csv)"
}

case ${1:-} in
  push) push ;;
  --plan) shift; run_plan "$@" ;;
  ""|-h|--help) awk 'NR > 1 && !/^#/ {exit} NR > 1 {sub(/^# ?/, ""); print}' "$0" ;;
  *) run_one "$@" ;;
esac
