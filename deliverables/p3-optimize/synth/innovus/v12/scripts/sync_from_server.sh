#!/bin/bash
set -e
export SSH_ASKPASS=/home/casey/.ssh/askpass_stu3.sh
export SSH_ASKPASS_REQUIRE=force
export DISPLAY=:0
S="ssh -T -o StrictHostKeyChecking=accept-new -o PreferredAuthentications=password -o PubkeyAuthentication=no -o NumberOfPasswordPrompts=1 -o ConnectTimeout=15 -o ServerAliveInterval=30 -o ServerAliveCountMax=240 -o LogLevel=ERROR"
SRC=stu3@10.52.130.238:/home/stu3/Desktop/student-mini-v1-cpu-gpu/
DST=/mnt/c/Users/Casey/Documents/student-mini-v1-cpu-gpu/

set +e
setsid -w rsync -rtL --ignore-existing --info=progress2 \
  --exclude='/innovus.cmd*' \
  --exclude='/innovus.log*' \
  --exclude='/command.log' \
  --exclude='/default.svf' \
  --exclude='/lc_command.log' \
  --exclude='/lc_output.txt' \
  --exclude='/*.mr' \
  --exclude='/*-verilog.syn' \
  --exclude='/*-verilog.pvl' \
  --exclude='/timingReports/' \
  --exclude='*.enc.dat.tmp/' \
  --exclude='*.lock' \
  --exclude='.nfs*' \
  -e "$S" "$SRC" "$DST"
rc=$?
echo "RSYNC_RC=$rc"
if [ "$rc" -ne 0 ] && [ "$rc" -ne 23 ] && [ "$rc" -ne 24 ]; then
  exit "$rc"
fi

echo SYNC_FROM_SERVER_OK
