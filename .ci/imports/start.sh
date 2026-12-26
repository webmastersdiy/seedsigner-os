#!/bin/sh
# emulator only: like .ci/emulator/start.sh, but Python also notes how long each part takes to load
cd /opt/src/
( /usr/bin/python3 -X importtime main.py > /tmp/app.log 2>&1 || /usr/bin/python3 emulator_report.py ) &
