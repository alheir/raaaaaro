#!/bin/sh
# Pasa un .wav de FluidSynth por un gramófono y lo deja en MP3 mono a 80 kbps.
# Uso: musica/render.sh entrada.wav salida.mp3 duracion_en_segundos [empalme]
# Con "empalme" (el tango, que se repite) la cola de reverb que pasa de la duración se suma al
# principio y no hay fundido: el final empalma con el comienzo. Sin él, fundido de 2,5 s.
set -e
D=$3
if [ "$4" = empalme ]; then
  ARMAR="[0]atrim=0:$D,asetpts=PTS-STARTPTS[a];[0]atrim=start=$D,asetpts=PTS-STARTPTS[b];[a][b]amix=inputs=2:normalize=0:duration=first[s]"
  FIN=anull
else
  ARMAR="[0]atrim=0:$D[s]"
  FIN="afade=t=out:st=$(awk "BEGIN{print $D-2.5}"):d=2.5"
fi
ffmpeg -y -loglevel error -i "$1" \
  -f lavfi -i "anoisesrc=c=pink:a=0.012:d=$D:r=44100" \
  -f lavfi -i "aevalsrc='if(lt(random(0)\,0.0003)\,(random(1)-0.5)*0.5\,0)':s=44100:d=$D" \
  -filter_complex "$ARMAR;[s]pan=mono|c0=0.5*c0+0.5*c1,volume=${GANANCIA:-20}dB,highpass=f=150,lowpass=f=5000,vibrato=f=0.55:d=0.02,acompressor,alimiter=limit=0.8[m];[m][1][2]amix=inputs=3:normalize=0,$FIN" \
  -ac 1 -b:a 80k "$2"
