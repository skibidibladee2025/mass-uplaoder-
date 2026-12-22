# mass-uploader

Automated TikTok to YouTube Shorts uploader powered by `yt-dlp`, YouTube Data API v3, and GitHub Actions.

## Required Repository Secrets

Add these under **Settings > Secrets and variables > Actions**:
- `YOUTUBE_CLIENT_ID`
- `YOUTUBE_CLIENT_SECRET`
- `YOUTUBE_REFRESH_TOKEN`

## Usage

1. **Queue mode (automatic every 4 hours):** Add TikTok URLs (one per line) to `queue.txt` and commit. Each run pops and uploads the oldest link, then removes it from `queue.txt`.
2. **Instant mode (from iPhone):** Open **Actions > TikTok to Youtube Shorts > Run workflow**, paste one or more TikTok URLs, choose visibility (`public`, `unlisted`, or `private`), and run.
