#!/bin/bash
cd /c/Users/mosto/Desktop/meguru/cad/blender/app_assets
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
while ! grep -q FIN build/log_pat.txt 2>/dev/null; do sleep 5; done
"$B" -b --factory-startup -P icons.py -- still solar wash wrench > build/log_q1.txt 2>&1
rm -f build/machine/*.png
"$B" -b --factory-startup -P machine.py -- still > build/log_q2.txt 2>&1
"$B" -b --factory-startup -P machine.py -- glb > build/log_q3.txt 2>&1
"$B" -b --factory-startup -P machine.py -- spin --frames 96 --res 640 --samples 32 > build/log_q4.txt 2>&1
"$B" -b --factory-startup -P icons.py -- anim > build/log_q5.txt 2>&1
"$B" -b --factory-startup -P scenes.py -- bg --frames 144 --res 540 > build/log_q6.txt 2>&1
echo QDONE > build/queue_done.txt
