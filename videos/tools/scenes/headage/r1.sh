cd "$(dirname "$0")/../.."; S=scenes/headage; python3 $S/avto.py avto.exr 64 100; echo AVTO_OK
python3 $S/vershyna.py run 0 6.4 12 70 2; echo VER_OK; python3 $S/lab.py run 14.6 21.0 12 70 2; echo LAB_OK
python3 $S/gps.py run 34.4 42.5 10 75; echo GPS_OK; python3 $S/iss.py run 20.4 35.0 10 75; echo ISS_OK
python3 $S/vershyna.py plate 6.4 40 130; echo PLATE_OK
