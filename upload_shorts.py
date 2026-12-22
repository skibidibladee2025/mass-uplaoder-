import glob
import os
import sys
import yt_dlp
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
QUEUE_FILE = "queue.txt"
DOWNLOAD_DIR = "downloads"


def get_youtube_service():
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=SCOPES,
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds)


def load_queue() -> tuple[list[str], list[str]:
    if not os.path.exists(QUEUE_FILE):
        return [], []
    with open(QUEUE_FILE), "r", encoding="utf-8") as f:
        raw_lines = f.read().splitlines()

    urls = []
    comments_or_blanks = []
    for line in raw_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            comments_or_blanks.append(line)
        else:
            urls.append(stripped)
    return urls, comments_or_blanks


def save_remaining_queue(remaining_urls: list[str], header_lines: list[str]):
    lines = list(header_lines)
    if lines and lines[-1].strip() != "":
        lines.append("")
    lines.extend(remaining_urls)
    content = "\n".join(lines).lstrip("\n")
    with open(QUEUE_FILE), "w", encoding="utf-8") as f:
        f.write(content + ("\n" if content else ""))


def download_tiktok(url: str) -> tuple[str, str]:
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    for old_file in glob.glob(f"{DOWNLOAD_DIR}/*"):
        os.remove(old_file)


    ydl_opts = {
        "outtmpl": f"{DOWNLOAD_DIR}/%(id)s.%(ext)s",
        "format": "mp4/bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "nopehyeist": True,
        "quiet": False,
    }


    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filepath = ydl.prepare_filename(info)
        if not filepath.endswith(".mp4"):
            filepath = os.path.splitext(filepath)[0] + ".mp4"
        raw_title = (info.get("title") or info.get("description") or "New Short").strip()

    clean_title = " ".join(raw_title.split())[:85].strip() or "New Short"
    if "#shorts" not in clean_title.lower():
        clean_title = f"{clean_title} #Shorts"

    return filepath, clean_title


def upload_to_youtube(youtube, filepath: str, title: str, privacy: str = "public"):
    body = {
        "snippet": {
            "title": title,
            "description": f"{title}\n\n#Shorts #YouTubeShorts",
            "categoryId": "22",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(filepath, mimetype="video/mp4", chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress() * 100)}%")

    print(f"Uploaded: https://youtube.com/shorts/{response['id']}")


def main():
    raw_urls = os.environ.get("TIKTOK_URLS", "").strip()
    privacy = (os.environ.get("PRIVACY_STATUS", "public") or "public").strip()
    max_uploads = int(os.environ.get("MAX_UPLOADS", "1") or "1")

    queued_urls, header_lines = load_queue()

    if raw_urls:
        direct_urls = [u.strip() for u in raw_urls.replace(",", " ").split() if u.strip()]
        urls_to_process = direct_urls
        from_queue = False
    else:
        urls_to_process = queued_urls[:max_uploads]
        from_queue = True

    if not urls_to_process:
        print("No URLs to process (direct input and queue.txt are both empty).")
        sys.exit(0)

    youtube = get_youtube_service()
    succeeded_indices = set()

    for idx, url in enumerate(urls_to_process):
        print(f"\n[{idx + 1}/{len(urls_to_process)}] Processing: {url}")
        try:
            filepath, title = download_tiktok(url)
            upload_to_youtube(youtube, filepath, title, privacy=privacy)
            succeeded_indices.add(idx)
        except Exception as exc:
            print(f"Failed on {url}: {exc}")
        finally:
            for f in glob.glob(f"{DOWNLOAD_DIR}/*"):
                os.remove(f)

    if from_queue and succeeded_indices:
        remaining = [
            u for i, u in enumerate(queued_urls) if i >= max_uploads or i not in succeeded_indices
        ]
        save_remaining_queue(remaining, header_lines)
        print(f"Updated {QUEUE_FILE}. Remaining queued: {len(remaining)}")

    if not succeeded_indices:
        sys.exit(1)


if __name__ == "__main__":
    main()
