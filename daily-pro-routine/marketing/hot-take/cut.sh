set -e;mkdir -p v
ffmpeg -nostdin -v error -y -ss 5.0 -i raw/c1.mp4 -t 3.834 -an -vf crop=810:1440,scale=1080:1920,fps=30 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/00.mp4
ffmpeg -nostdin -v error -y -ss 11.0 -i raw/c4.mp4 -t 1.962 -an -vf crop=810:1440,scale=1080:1920,fps=30 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/01.mp4
ffmpeg -nostdin -v error -y -ss 12.96 -i raw/c4.mp4 -frames:v 1 -vf crop=810:1440,scale=1080:1920,fps=30,hue=s=0,eq=brightness=-0.12 v/f.png
ffmpeg -nostdin -v error -y -loop 1 -i v/f.png -t 1.428 -r 30 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/02.mp4
ffmpeg -nostdin -v error -y -ss 25.0 -i raw/c4.mp4 -t 5.611 -an -vf crop=810:1440,scale=1080:1920,fps=30,boxblur=18:2,eq=brightness=-0.18 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/03.mp4
ffmpeg -nostdin -v error -y -ss 13.0 -i raw/c1.mp4 -t 2.157 -an -vf crop=810:1440,scale=1080:1920,fps=30,boxblur=18:2,eq=brightness=-0.18 -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 18 v/04.mp4
ls v/0*.mp4 | sed 's/^/file /' > v/list.txt; ffmpeg -nostdin -v error -y -f concat -safe 0 -i v/list.txt -c copy v/bg.mp4
