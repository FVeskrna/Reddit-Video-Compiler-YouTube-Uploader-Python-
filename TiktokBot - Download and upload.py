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
from moviepy.editor import VideoFileClip, concatenate_videoclips
from moviepy.video.fx import resize
from moviepy.audio.io.AudioFileClip import AudioFileClip
import shutil
import glob
import gc
import random
import praw
from tqdm import tqdm  # Import tqdm for the progress bar

# def download_media(url, output_folder, output_name):
#     # Create output directory if it doesn't exist
#     os.makedirs(output_folder, exist_ok=True)

#     # Download media content
#     file_name = os.path.join(output_folder, output_name)
#     with open(file_name, 'wb') as file:
#         file.write(requests.get(url).content)

#     return file_name

# def download_video_with_audio(reddit_video_url, output_folder, output_name):
#     # Create output directory if it doesn't exist
#     os.makedirs(output_folder, exist_ok=True)

#     # Initialize the downloader
#     downloader = Downloader(max_q=True)
    
#     # Set the video URL
#     downloader.url = reddit_video_url

#     # Download the video
#     video_path = downloader.download()

#     # Get the audio URL by replacing the video extension with audio extension
#     audio_url = reddit_video_url.replace(".mp4", "/DASH_audio.mp4")

#     # Download the audio
#     audio_path = downloader.download_url(audio_url)

#     # Combine video and audio
#     video_with_audio_path = os.path.join(output_folder, output_name)
#     video = VideoFileClip(video_path)
#     audio = AudioSegment.from_file(audio_path)
#     combined = video.set_audio(audio)
#     combined.write_videofile(video_with_audio_path, codec='libx264')

#     # Remove the separate video and audio files
#     os.remove(video_path)
#     os.remove(audio_path)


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
    main_output_folder = os.path.join(os.path.expanduser('~'), 'Desktop', 'reddit_videos')
    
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
                total_duration += video_duration
                videos_downloaded += 1

                if total_duration + video_duration > max_total_duration:
                    break
                
    
def resize_video(clip):
    """
    Resize the video clip to 1920x1080 while maintaining aspect ratio and adding black bars if necessary.

    Parameters:
        clip (VideoClip): The input video clip.

    Returns:
        VideoClip: The resized video clip.
    """
    print(f"Resizing video")
    # Calculate target width and height maintaining aspect ratio
    video_width, video_height = clip.size
    aspect_ratio = video_width / video_height
    target_height = 1080
    target_width = int(target_height * aspect_ratio)

    # Check if the target height exceeds 1080 pixels
    if target_width > 1920:
        target_width = 1920
        target_height = int(target_width / aspect_ratio)

    # Resize the video clip
    newClip = clip.resize(width=target_width, height=target_height)
    print(newClip.size)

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


    # Concatenate the resized clips
    final_clip = concatenate_videoclips(resized_clips, method="compose")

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


def authenticate():
    scopes = ["https://www.googleapis.com/auth/youtube.upload"]

    _credentials = None

    # The file token.json stores the user's access and refresh tokens
    token_path = os.path.join(os.path.expanduser('~'), 'Desktop', 'youtubeautomation', os.getenv('YOUTUBE_TOKEN', 'token.json'))

    # If there are no (valid) credentials available, let the user log in.
    if os.path.exists(token_path):
        # Load credentials from the token file
        with open(token_path, 'r') as token_file:
            token_data = token_file.read()
            token_info = json.loads(token_data)
            _credentials = google.oauth2.credentials.Credentials(
                token_info['token'],
                refresh_token=token_info['refresh_token'],
                token_uri=token_info['token_uri'],
                client_id=token_info['client_id'],
                client_secret=token_info['client_secret'],
                scopes=scopes
            )
    
    if not _credentials or not _credentials.valid:
        if _credentials and _credentials.expired and _credentials.refresh_token:
            _credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                os.path.join(os.path.expanduser('~'), 'Desktop', 'youtubeautomation', os.getenv('YOUTUBE_CLIENT_SECRET', 'client_secret.json')), 
                scopes
            )
            _credentials = flow.run_local_server(port=0)

        # Save the credentials for the next run
        token_info = {
            'token': _credentials.token,
            'refresh_token': _credentials.refresh_token,
            'token_uri': _credentials.token_uri,
            'client_id': _credentials.client_id,
            'client_secret': _credentials.client_secret
        }
        with open(token_path, 'w') as token:
            json.dump(token_info, token)

    return _credentials


def upload_video(youtube, video_file, title, description, category_id=23, privacy_status='private'):
    # Construct the resource body for the video
    body = {
        'snippet': {
            'title': title,
            'description': description,
            'categoryId': category_id,
        },
        'status': {
            'privacyStatus': privacy_status,
        }
    }

    # Make the API request to upload the video
    request = youtube.videos().insert(
        part='snippet,status',
        body=body,
        media_body=video_file
    )
    response = request.execute()

    return response['id']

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

def main():
    folder_path = os.path.join(os.path.expanduser("~"), "Desktop", "Reddit_Videos")
    output_filename = "final_video.mp4"

    # Download videos from subreddit
    download_videos_from_subreddit("funny", max_total_duration=200, max_length_per_video=20)
    download_videos_from_subreddit("memes", max_total_duration=200, max_length_per_video=20)
    download_videos_from_subreddit("ContagiousLaughter", max_total_duration=60, max_length_per_video=20)
    download_videos_from_subreddit("AnimalsBeingDerps", max_total_duration=60, max_length_per_video=20)
    download_videos_from_subreddit("holdmybeer", max_total_duration=60, max_length_per_video=20)
    download_videos_from_subreddit("Instantregret", max_total_duration=60, max_length_per_video=20)

    # # Merge downloaded videos
    merge_videos_in_folder(folder_path)

    # Authenticate with OAuth 2.0 credentials
    credentials = authenticate()

    # Create a YouTube API client
    youtube = googleapiclient.discovery.build('youtube', 'v3', credentials=credentials)     

    # Path to the final video file
    video_file_path = os.path.join(folder_path, output_filename)

    # Title and description for the video
    video_title = 'Title'
    video_description = """
    Description
    """

    # Upload the video
    video_id = upload_video(youtube, video_file_path, video_title, video_description)

    print(f'Video uploaded successfully! Video ID: {video_id}')


if __name__ == "__main__":
    main()
