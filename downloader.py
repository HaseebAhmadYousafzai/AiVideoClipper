
import yt_dlp

def download_video(url):
    options = {
        "format": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
        "outtmpl": "downloads/%(title)s.%(ext)s",
        "merge_output_format": "mp4",
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])


video_url = input("Enter YouTube URL: ")

download_video(video_url)

print("Download completed!")
