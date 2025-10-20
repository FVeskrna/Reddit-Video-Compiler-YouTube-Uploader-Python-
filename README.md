# Reddit Video Compilation Bot

This repository automates the process of downloading videos from Reddit, merging them into a compilation, and uploading the result to YouTube.

It combines the Reddit API, MoviePy video editing, and the YouTube Data API into a single Python-based pipeline.  
All API keys and credentials are handled securely via environment variables.

---

## Overview

The application supports three modes:

1. **Download only** – fetch and merge Reddit videos.  
2. **Upload only** – upload a prepared `.mp4` file to YouTube.  
3. **Full pipeline** – download, compile, and upload automatically.

---

## Features

- Reddit video scraping using `praw` and `redvid`.
- Automatic filtering by duration and orientation (vertical/landscape).
- Concatenation of clips into one 1080p compilation using MoviePy.
- Archiving of previous videos.
- OAuth2-based YouTube uploads (automatic token refresh).
- Modular design for flexible automation setups.

---

## Project Structure

| File | Description |
|------|--------------|
| `TikTokBot=Download_sanitized.py` | Downloads Reddit videos, filters, merges, and archives old output. |
| `TiktoBot - Reupload_sanitized.py` | Uploads any `.mp4` file to YouTube using OAuth2. |
| `TiktokBot - Download and upload_sanitized.py` | End-to-end process: download → merge → upload. |

---

## Requirements

- **Python** 3.9 or higher  
- **FFmpeg** installed and added to your system PATH  
- **Google Cloud project** with YouTube Data API v3 enabled  
- **Reddit Developer App** (type “script”) for API access


