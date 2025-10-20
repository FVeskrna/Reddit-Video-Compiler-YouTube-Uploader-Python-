import os
import json
import shutil
import googleapiclient.discovery
from google.oauth2.credentials import Credentials
import google_auth_oauthlib.flow
import google.oauth2 
import google.auth.transport.requests
import googleapiclient.discovery
import googleapiclient.errors
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from pytube import YouTube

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

def main():
    folder_path = os.path.join(os.path.expanduser("~"), "Desktop", "YoutubeReupload")
    output_filename = "Galactic Giggles #3.mp4"


    # download_videos_from_subreddit("funnyvideos", max_total_duration=600, max_length_per_video=20)
    # merge_videos_in_folder(folder_path)

    # Authenticate with OAuth 2.0 credentials
    credentials = authenticate()

    # Create a YouTube API client
    youtube = googleapiclient.discovery.build('youtube', 'v3', credentials=credentials)

    # Path to the final video file
    video_file_path = os.path.join(folder_path, output_filename)

    # Title and description for the video
    video_title = 'title'
    video_description = """
    Description
    """

    video_id = upload_video(youtube, video_file_path, video_title, video_description)

    print(f'Video uploaded successfully! Video ID: {video_id}')


main()
