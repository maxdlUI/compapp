# name clip start frames
while read n c s f; do mkdir -p src/$n; echo "ffmpeg -nostdin -v error -y -ss $s -i raw/$c.mp4 -frames:v $f -vf format=yuvj444p -q:v 2 src/$n/%04d.jpg"; done <<'L' | xargs -P4 -I{} sh -c "{}"
hero c6 33.0 118
trkA c3 34.05 40
trkB c5 17.0 110
trkC c4 18.4 80
trkD c7 5.45 70
m1 c1 25.0 30
m2 c5 23.0 30
m3 c1 36.9 30
m4 c2 26.0 30
m5 c7 28.3 30
m6 c6 16.3 30
m7 c4 25.3 30
m8 c2 33.4 30
echo c6 34.25 46
gl1 c3 22.8 70
gl2 c5 21.6 70
k1 c5 7.95 60
k2 c3 33.35 60
k3 c4 37.75 60
k4 c7 4.3 80
L
