cd "$(dirname "$0")/../.."; S=scenes/headage      # готові кадри пропускаються; супутник, станція й лабораторія — через один, решта за оптичним потоком (film.seq)
[ -f work/headage/avto.exr ] || python3 $S/avto.py avto.exr 64 100
python3 $S/gps.py run 34.4 42.5 10 75; echo GPS_OK; [ -f work/headage/plate_15.exr ] || python3 $S/vershyna.py plate 15 40 130; echo PLATE_OK
python3 $S/vershyna.py run 0 6.6 12 70 1; python3 $S/vershyna.py run 6.6 15.3 12 70 3; echo VER_OK; python3 $S/lab.py run 14.6 21.0 12 70 2; echo LAB_OK; python3 $S/iss.py run 20.4 35.0 10 75; echo ISS_OK
