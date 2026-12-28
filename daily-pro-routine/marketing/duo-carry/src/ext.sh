while read n c s f; do mkdir -p src/$n; echo "ffmpeg -nostdin -v error -y -ss $s -i ../pw/raw/$c.mp4 -frames:v $f -vf format=yuvj444p -q:v 2 src/$n/%04d.jpg"; done <<'L' | xargs -P3 -I{} sh -c "{}"
d1 c3 6.75 60
d2 c3 9.70 60
d3 c3 33.0 78
spl c3 10.4 90
spy c5 24.3 90
lob c5 12.0 66
fb1 c1 16.9 96
fb2 c1 19.2 96
bor c4 28.0 60
rep c2 2.75 130
ed c3 4.45 80
ed2 c2 30.0 90
frb c2 24.6 130
pc c3 30.9 130
tim c2 28.4 150
die c4 8.95 66
win c3 28.9 90
L
