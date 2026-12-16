set -e;mkdir -p v
ffmpeg -nostdin -v error -y -ss 22.0 -i raw/c2.mp4 -t 2.573 -an -vf crop=810:1440,scale=1080:1920,fps=30 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/00.mp4
ffmpeg -nostdin -v error -y -ss 10.0 -i raw/c7.mp4 -t 1.928 -an -vf crop=810:1440,scale=1080:1920,fps=30 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/01.mp4
ffmpeg -nostdin -v error -y -ss 11.928 -i raw/c7.mp4 -frames:v 1 -vf crop=810:1440,scale=1080:1920,fps=30,hue=s=0,eq=brightness=-0.12 v/f.png
ffmpeg -nostdin -v error -y -loop 1 -i v/f.png -t 1.602 -r 30 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/02.mp4
ffmpeg -nostdin -v error -y -ss 20.0 -i raw/c7.mp4 -t 1.681 -an -vf crop=810:1440,scale=1080:1920,fps=30 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/03.mp4
ffmpeg -nostdin -v error -y -ss 26.0 -i raw/c7.mp4 -t 5.123 -an -vf crop=810:1440,scale=1080:1920,fps=30,boxblur=18:2,eq=brightness=-0.18 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/04.mp4
ffmpeg -nostdin -v error -y -ss 30.0 -i raw/c4.mp4 -t 2.105 -an -vf crop=810:1440,scale=1080:1920,fps=30,boxblur=18:2,eq=brightness=-0.18 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/05.mp4
(cd v && ls 0*.mp4 | sed 's/^/file /' > list.txt) && ffmpeg -nostdin -v error -y -f concat -safe 0 -i v/list.txt -c copy v/bg.mp4