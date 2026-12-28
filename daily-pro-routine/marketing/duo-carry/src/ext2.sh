while read n c s f; do mkdir -p src/$n; echo "ffmpeg -nostdin -v error -y -ss $s -i ../pw/raw/$c.mp4 -frames:v $f -vf format=yuvj444p -q:v 2 src/$n/%04d.jpg"; done <<'L' | xargs -P4 -I{} sh -c "{}"
lob c5 11.95 110
hit c4 15.35 64
hit2 c5 6.0 84
fin c2 36.2 78
L
