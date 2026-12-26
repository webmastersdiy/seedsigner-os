#!/bin/sh
# emulator only: like the original, but keeps the app's output so that an error can be reported
cd /opt/src/
( /usr/bin/python3 main.py > /tmp/app.log 2>&1 || /usr/bin/python3 emulator_report.py ) &
