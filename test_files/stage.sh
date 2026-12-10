#!/usr/bin/env bash
# Runs ON A PI. Put one test file on the stick as the only .txt at its root
# (the sender sends the largest .txt at the root).
#
#   bash ~/test_files/stage.sh ~/test_files/p2p/en_1M.txt   # sender's stick
#   bash ~/test_files/stage.sh --clear                      # receiver's stick: no .txt at the root
#                                                           #   (NM: no stale output.txt)
#
# Nothing is deleted: the .txt files that were at the root go to /mnt/usb/_old/<date-time>/.
# Mounts with teamc-stick (password-free sudo rule) and unmounts at the end, so the stick can be pulled.
set -euo pipefail
MNT=${TEAMC_MNT:-/mnt/usb}
file=${1:?usage: stage.sh FILE | --clear}
if [ "$file" != "--clear" ] && [ ! -f "$file" ]; then echo "stage: no such file: $file"; exit 1; fi

sudo -n teamc-stick mount >/dev/null
trap 'sync; sudo -n teamc-stick umount >/dev/null || echo "stage: umount failed (busy?), retry: sudo teamc-stick umount"' EXIT

shopt -s nullglob nocaseglob
old=("$MNT"/*.txt)
if [ ${#old[@]} -gt 0 ]; then
  dest="$MNT/_old/$(date +%Y%m%d-%H%M%S)"
  mkdir -p "$dest"
  mv -f "${old[@]}" "$dest/"
  echo "stage: moved ${#old[@]} old .txt to ${dest#$MNT/}"
fi
if [ "$file" != "--clear" ]; then
  cp "$file" "$MNT/"
  sync
  a=$(md5sum < "$file" | cut -d' ' -f1)
  b=$(md5sum < "$MNT/$(basename "$file")" | cut -d' ' -f1)
  [ "$a" = "$b" ] || { echo "stage: COPY MISMATCH $a vs $b"; exit 1; }
  echo "stage: $(basename "$file") on the stick ($(stat -c %s "$file") B, md5 $a)"
else
  echo "stage: stick root has no .txt"
fi
