# Orchestrated Way episode workflow

The workflow lives at `D:\OrchestratedWayVideo`. It uses Python, Pillow, FFmpeg, FFprobe, the project's brand assets, and the installed Anton and Segoe UI fonts.

## Setup

Install Python 3.10 or later with Tkinter and put `ffmpeg` and `ffprobe` on `PATH`. Run `python -m pip install -r requirements.txt` from the repository root. Install Anton for the current Windows user. The renderer uses the Segoe UI fonts that ship with Windows.

Put the existing brand assets under the default `E:\Documents\Video Projects\Orchestraded-way` directory or set `ORCHESTRATED_WAY_ASSETS` to their directory. Keep the original filenames and subdirectories.

```text
riverside_orchestrated_way_jarrett_bastow's st.mp4
Orchestrated Way outro1.mp4
Intro/28dc0e33-33b2-467d-8c14-fd3cbcebef52.png
Intro/b2e66821d8 (1).gif
Intro/9e1658956cad329f02773c81fd9c8c03.gif
orchestratedwaypodcastbrandresources/OW LOGO Vctr.png
```

For Drive and WhatsApp delivery, create `delivery.local.md` with the shared Drive folder URL and the recipient's WhatsApp name and number. Keep the Google Workspace CLI installation and its local authorization in `DriveTools`. The repository keeps these local settings, episode media, and job history out of Git.

## Render an episode

```powershell
cd D:\OrchestratedWayVideo
python .\render_episode.py render "E:\Downloads\Source episode.mp4" --episode 26 --title "The episode caption" --guest "Participant Name"
python .\render_episode.py status --job JOB_ID
```

Use the interview participant's name for `--guest` and the approved episode caption for `--title`. The files will be named `Ep26-The episode caption.mp4` and `Ep26-The episode caption.mp3`. The rendered graphics use uppercase. The filenames preserve caption case and replace characters Windows disallows with spaces.

The script exports 1920 × 1080 H.264 at 60 fps and a 192 kbps MP3. Both exports include the recorded opener, episode and outro. The MP4 adds the animated title card, lower third, and logo. Pass `--start` or `--end` in seconds or as `HH:MM:SS.sss` if the episode needs trims. The end time is exclusive. Exports, working files, and logs use D: by default.


## Episode Export app

Open **Start Episode Export.cmd** to render the MP4 and MP3 yourself. Choose the source MP4, then enter the episode number, participant, and caption. Enter trim points if needed and choose **Start**. The progress bar follows the FFmpeg render. The default export folder is `D:\OrchestratedWayVideo\Exports`.

When you submit an episode in chat, Codex can run the renderer directly with those same inputs. The launcher handles local MP4 and MP3 rendering. The Canva cover steps below are separate.

## Canva cover and Google Drive delivery

The episode submission includes the source MP4, episode number, interview participant, exact caption, and the already exported Canva PNG. If there are source trims, include the start or end timecodes. The user supplies the finished Canva cover. Check that it opens and is 1280 × 720, then use it as supplied.

After completing the MP4 and MP3, find or create `Ep26 - Participant Name` in the shared Orchestrated Way folder listed in `delivery.local.md`, substituting the episode number and participant. Reuse the exact matching episode folder and check which of the required files are already there. A job expressly marked for local review stays local.

Use Google Workspace CLI for every file transfer. The executable is `D:\OrchestratedWayVideo\DriveTools\GoogleWorkspaceCLI\gwscli.exe`. Its data goes to the `Data` directory next to the executable through the `%APPDATA%\gwscli` junction. Authorization and uploads reuse this installation.

```powershell
python .\render_episode.py stage-drive --job JOB_ID --kind mp4
python .\render_episode.py stage-drive --job JOB_ID --kind mp3
python .\render_episode.py stage-drive --job JOB_ID --kind png --cover 'D:\path\to\Canva export.png'
```

Run these commands for missing deliverables. Skip the PNG when the submission explicitly waives the cover. The current `drive.file` authorization lets `gwscli` upload to My Drive. The connected Drive tool then moves each uploaded file into the episode folder by Drive ID. Read the staged file's current parent and use that parent in the move. Verify the final parent, name, and byte size for every required file before recording the delivery or notifying Imran. The names are `Ep26-Caption.mp4`, `Ep26-Caption.mp3`, and `Ep26-Caption.png`.

The staging command records Drive IDs in the job database and writes the CLI output to `Logs\drive-JOB_ID-EXT.log`. Rerunning a completed staging command returns the same file ID. If a transfer is interrupted, check My Drive for the exact filename and verify its size before retrying. Use `--retry` only after the prior process has ended and you have confirmed that no file was created.

```powershell
python .\render_episode.py record-upload --job JOB_ID --folder-url "VERIFIED_FOLDER_URL" --mp4-url "VERIFIED_MP4_URL" --mp3-url "VERIFIED_MP3_URL"
```

## WhatsApp notification

Once all required uploads are verified, check the job history for an existing notification. On the PC, bring WhatsApp for Windows to the foreground, open the direct chat for the recipient listed in `delivery.local.md`, and verify the recipient before sending. Send one message with the episode folder link and verify that WhatsApp shows it as sent.

> Hi Imran, Ep26 with Participant Name is Done and Processed ✅. The MP4, MP3, and cover image are in this Google Drive folder: VERIFIED_FOLDER_URL

Use the actual episode number, participant and folder URL in the message. Record it against the job once WhatsApp shows a sent tick. If the message is still pending, record the status with `--error "reason"` and check the existing message before retrying.

```powershell
python .\render_episode.py record-whatsapp --job JOB_ID
```

Codex handles Google Drive and WhatsApp when you submit an episode in chat. `episodes.sqlite3` tracks source paths, both exports, errors, Drive links, and notification attempts. `Logs` contains the render and CLI upload logs.
