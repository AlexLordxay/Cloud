#!/bin/bash
# чистові 3D-рендери по черзі (готові файли пропускаються)
cd "$(dirname "$0")/../.."; K=work/threesuns; S=scenes/threesuns
[ -f $K/dol_sky.exr ] || python3 $S/dolyna.py 44 100
[ -f $K/kyi_sky.exr ] || python3 $S/kyiv.py 40 100 sun sky
[ -f $K/pah_sky.exr ] || python3 $S/pahorb.py 40 100 sun sky
[ -f $K/ruk2_sky.exr ] || python3 $S/ruka.py 48 100
[ -f $K/stil.png ] || python3 $S/stil.py
[ -f $K/kny_amb.exr ] || python3 $S/knyha.py 96 100
[ -f $K/env_o.npy ] || python3 $S/env.py
python3 $S/kryha.py odna 20.1 25.4 ${SPP:-16} ${RES:-75}; python3 $S/kryha.py pyl 11.9 20.7 ${SPP:-16} ${RES:-75}; echo R3D_OK
