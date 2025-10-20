import os
import json
import shutil
import googleapiclient.discovery
from google.oauth2.credentials import Credentials
from redvid import Downloader
import google_auth_oauthlib.flow
import google.oauth2 
import google.auth.transport.requests
import googleapiclient.errors
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from pydub import AudioSegment
import base64
import requests
import re
import moviepy.editor as mpe
from moviepy.editor import *
from moviepy.video.fx import resize
from moviepy.audio.io.AudioFileClip import AudioFileClip
import shutil
import glob
import gc
import random
import praw
from tqdm import tqdm  # Import tqdm for the progress bar
from datetime import date

def is_vertical_video(video_file_path):
    try:
        clip = VideoFileClip(video_file_path)
        width, height = clip.size

        if((width/height) != (9/16)):
            return False

        return height > width
    except Exception as e:
        print(f"Error checking aspect ratio: {e}")
        return False

def download_video(reddit_video_url, output_folder, output_name, max_length=None, numofvideo=0):
    # Create output directory if it doesn't exist
    os.makedirs(output_folder, exist_ok=True)

    # Download video content
    video_file_name = f"{output_folder}/{numofvideo}.mp4"
    with open(video_file_name, 'wb') as video_file:
        video_file.write(requests.get(reddit_video_url).content)

    # Get video duration
    video_duration = mpe.VideoFileClip(video_file_name).duration

    # Check if max_length is provided and if the video exceeds it, skip processing
    if max_length is not None and video_duration > max_length:
        # print(f"Skipping video '{output_name}' as it exceeds the maximum length of {max_length} seconds.")
        os.remove(video_file_name)
        return

    # Check if the video is vertical
    if not is_vertical_video(video_file_name):
        os.remove(video_file_name)
        return

    # Close the VideoFileClip object to release the file handle
    gc.collect()

    return video_file_name

def get_video_url(submission):
    if not submission.is_video:
        return None

    if not hasattr(submission, "media") or 'reddit_video' not in submission.media or 'fallback_url' not in submission.media['reddit_video']:
        return None

    groups = re.search(r"https?://v.redd.it/(\w+)/(\w+).mp4", submission.media['reddit_video']['fallback_url'])
    if not groups:
        return None

    return f"https://v.redd.it/{groups.group(1)}/{groups.group(2)}.mp4"

def download_videos_from_subreddit(subreddit_name, max_total_duration=720, max_videos=None, max_length_per_video=None):
    print(f"Started downloading videos from: '{subreddit_name}'")
    reddit = praw.Reddit(client_id=os.getenv('REDDIT_CLIENT_ID'), client_secret=os.getenv('REDDIT_CLIENT_SECRET'), user_agent=os.getenv('REDDIT_USER_AGENT', 'reddit-bot'))
    
    # Define the main output folder
    main_output_folder = os.path.join(os.path.expanduser('~'), 'Desktop', 'Tiktok_Videos')
    
    # Counter to keep track of the number of videos downloaded
    videos_downloaded = 0

    # Total duration of downloaded videos
    total_duration = 0

    # Iterate through top submissions in the specified subreddit
    for submission in reddit.subreddit(subreddit_name).top(time_filter='week', limit=None):
        if not submission.is_video:
            continue

        video_url = submission.url
        if video_url is not None:
            # Check if adding this video exceeds the maximum total duration
            video_duration = submission.media['reddit_video']['duration']

            # Check if the video duration exceeds the specified limit
            if max_length_per_video is not None and video_duration > max_length_per_video:
                print("!!!!!!Skipping video, its too long")
                continue
            
            # Initialize Downloader for this video
            downloader = Downloader(auto_max=True)
            
            # Set the URL for downloading
            downloader.url = video_url
            downloader.overwrite = True
            # Set the output folder to the main folder
            downloader.path = main_output_folder
            
            # Download the video
            downloaded = downloader.download()
            if downloaded == 1 or downloaded == 2:
                print(f"Skipping video '{submission.title}' due to download failure.")

            if downloaded == 0:
                # If the video download failed, continue to the next video
                print(f"Skipping video '{submission.title}' due to download failure.")
                continue
            else:
                # Check if the video is vertical
                video_file_name = downloader.file_name
                video_file_path = os.path.join(main_output_folder, video_file_name)

                # Check if the video is vertical
                if not is_vertical_video(video_file_path):
                    gc.collect()
                    os.remove(video_file_path)
                    continue
                
                total_duration += video_duration
                videos_downloaded += 1

                if total_duration > max_total_duration:
                    print("!!!!!!Reached max total duration")
                    break
                
def resize_video(clip):
    print(f"Resizing video")

    # Resize the video clip
    newClip = clip.resize(height=1280)

    return newClip

def merge_videos_in_folder(folder_path):
    """
    Merge all .mp4 videos in the specified folder and resize them to fit a 16:9 aspect ratio with pillarboxing.
    Stretch the videos to 1080 pixels in height.

    Parameters:
        folder_path (str): Path to the folder containing the videos.

    Returns:
        None
    """

    video_paths = [os.path.join(folder_path, file) for file in os.listdir(folder_path) if file.endswith(".mp4")]
    clips = [VideoFileClip(path) for path in video_paths]

    # Sort clips based on their creation time (assuming the first 5 are the earliest)
    clips_first_5 = sorted(clips[:5], key=lambda x: os.path.getctime(x.filename))

    # Shuffle the remaining clips
    remaining_clips = clips[5:]
    random.shuffle(remaining_clips)

    # Resize each clip
    resized_clips = [resize_video(clip) for clip in clips_first_5 + remaining_clips]
    # resized_clips = clips_first_5 + remaining_clips

    # Concatenate the resized clips
    final_clip = concatenate_videoclips(resized_clips)

    # Output file name (final_video.mp4)
    output_filename = "final_video.mp4"

    # Save the final video in the same folder
    output_path = os.path.join(folder_path, output_filename)

    # Export the final video
    final_clip.write_videofile(output_path, codec="libx264", fps=24)  # Adjust codec and fps as needed

    # Release the video file handles
    for clip in clips:
        clip.close()

    for path in video_paths:
        os.remove(path)

def resize_audio(audio_file_path, max_duration_seconds):
    audio = AudioSegment.from_file(audio_file_path)
    if len(audio) > max_duration_seconds * 1000:
        # Resize audio to maximum duration
        audio = audio[:max_duration_seconds * 1000]
    return audio

def encode_raw_audio(audio_file_path):
    # Open raw audio file
    with open(audio_file_path, 'rb') as audio_file:
        # Read raw audio data
        raw_audio_data = audio_file.read()

    # Encode raw audio data in base64
    base64_encoded_audio = base64.b64encode(raw_audio_data).decode('utf-8')

    return base64_encoded_audio

def archive_video(folder_path):
    
    dateToday = date.today()
    time = dateToday.strftime('%d_%m_%Y%H%M.mp4')
    archivePath = os.path.join(folder_path,'Archive',time)
    videoToMove = os.path.join(folder_path,'final_video.mp4')

    if(os.path.isfile(videoToMove)):
        os.rename(videoToMove,archivePath)



def main():
    folder_path = os.path.join(os.path.expanduser("~"), "Desktop", "Tiktok_Videos")

    archive_video(folder_path)

    download_videos_from_subreddit("funny", max_total_duration=20, max_length_per_video=10)
    download_videos_from_subreddit("memes", max_total_duration=10, max_length_per_video=10)
    # download_videos_from_subreddit("ContagiousLaughter", max_total_duration=10, max_length_per_video=10)


    # download_videos_from_subreddit("FunnyAnimals", max_total_duration=60, max_length_per_video=10)
    # download_videos_from_subreddit("AnimalsBeingDerps", max_total_duration=60, max_length_per_video=10)


    # Merge downloaded videos
    merge_videos_in_folder(folder_path)

if __name__ == "__main__":
    main()
