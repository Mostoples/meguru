#!/bin/bash
cd /c/Users/mosto/Desktop/meguru/cad/blender/app_assets
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
while [ ! -f build/queue_done.txt ]; do sleep 5; done
"$B" -b --factory-startup -P icons.py -- still emblem bottle battery > build/log_r1.txt 2>&1
"$B" -b --factory-startup -P scenes.py -- pat > build/log_r2.txt 2>&1
"$B" -b --factory-startup -P machine.py -- hotspots > build/log_r3.txt 2>&1
python pack.py > build/log_pack.txt 2>&1
echo Q2DONE > build/queue2_done.txt
