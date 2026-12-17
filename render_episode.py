"""Render Orchestrated Way podcast episodes from an edited source MP4."""
import argparse
from datetime import datetime, timezone
from bisect import bisect_right
from contextlib import contextmanager
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import tempfile
import traceback
from urllib.parse import urlsplit
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont, ImageSequence

HOME = Path(__file__).resolve().parent
DATABASE = HOME / "episodes.sqlite3"
DRIVE_CLI = HOME / "DriveTools" / "GoogleWorkspaceCLI" / "gwscli.exe"
DRIVE_MIME_TYPES = {"mp4": "video/mp4", "mp3": "audio/mpeg", "png": "image/png"}
FPS = 60
SIZE = (1920, 1080)
PROJECT = Path(os.environ.get("ORCHESTRATED_WAY_ASSETS", r"E:\Documents\Video Projects\Orchestraded-way"))
OPENER = PROJECT / "riverside_orchestrated_way_jarrett_bastow's st.mp4"
OUTRO = PROJECT / "Orchestrated Way outro1.mp4"
ART = PROJECT / "Intro"
LOGO = PROJECT / "orchestratedwaypodcastbrandresources" / "OW LOGO Vctr.png"
WINDOWS_FONTS = Path(os.environ["WINDIR"]) / "Fonts"
ANTON = Path(os.environ["LOCALAPPDATA"]) / "Microsoft/Windows/Fonts/Anton-Regular.ttf"
INTRO_LENGTH = Fraction(645, 24)
CARD_LENGTH = Fraction(4)
GUEST_LINES_START = Fraction(167, 24)
GUEST_LINES_LENGTH = Fraction(150, 24)
LOGO_START = Fraction(483, 24)
OUTRO_LENGTH = Fraction(411, 24)


def seconds(value):
    return f"{float(value):.9f}"


def timecode(value):
    try:
        fields = value.split(":")
        if not 1 <= len(fields) <= 3:
            raise ValueError
        result = Fraction(0)
        for field in fields:
            result = result * 60 + Fraction(field)
        if result < 0:
            raise ValueError
        return result
    except (ValueError, ZeroDivisionError):
        raise argparse.ArgumentTypeError("Use seconds or HH:MM:SS.sss.") from None


def media_duration(path):
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ]))
    streams = info["streams"]
    video = next((stream for stream in streams if stream["codec_type"] == "video"), None)
    if video is None or not any(stream["codec_type"] == "audio" for stream in streams):
        raise ValueError(f"Expected a video track and an audio track in {path}")
    if "duration_ts" in video:
        return video["duration_ts"] * Fraction(video["time_base"])
    return Fraction(video.get("duration") or info["format"]["duration"])


def wrapped_title(text, font_path, font_size, width):
    for size in range(font_size, 23, -1):
        font = ImageFont.truetype(str(font_path), size)
        lines = [""]
        for word in text.split():
            line = " ".join(part for part in (lines[-1], word) if part)
            if font.getlength(line) <= width:
                lines[-1] = line
            else:
                lines.append(word)
        if len(lines) <= 2 and all(font.getlength(line) <= width for line in lines):
            return "\n".join(lines), font, size
    raise ValueError("The heading is too long to fit. Shorten it for the video.")


def make_heading(path, episode, title, guest):
    canvas = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(canvas)
    regular = ImageFont.truetype(str(WINDOWS_FONTS / "segoeui.ttf"), 49)
    bold_path = WINDOWS_FONTS / "segoeuib.ttf"
    text, bold, size = wrapped_title(title, bold_path, 61, 1610)
    caption_x = 165
    lines = text.splitlines()
    draw.rectangle((100, 794, 140, 940), fill="red")
    draw.text((102, 735), f"EPISODE {episode}", font=regular, fill="white", anchor="lt")
    for index, line in enumerate(lines):
        draw.text((caption_x, 800 + index * (size + 8)), line, font=bold, fill="white",
                  anchor="lt", stroke_width=1, stroke_fill="#272727")
    if guest:
        tag = ImageFont.truetype(str(bold_path), 36)
        guest = guest.upper()
        while tag.getlength(guest) > 700 and tag.size > 24:
            tag = ImageFont.truetype(str(bold_path), tag.size - 1)
        if tag.getlength(guest) > 700:
            raise ValueError("The guest name is too long to fit.")
        caption_right = max(draw.textbbox((caption_x, 0), line, font=bold, anchor="lt", stroke_width=1)[2]
                            for line in lines)
        with_left, _, with_right, _ = draw.textbbox((0, 0), "WITH", font=tag, anchor="lt")
        guest_left, _, guest_right, _ = draw.textbbox((0, 0), guest, font=tag, anchor="lt", stroke_width=1)
        gap = 20
        with_x = max(caption_x - with_left, caption_right - (guest_right - guest_left) - gap - with_right)
        guest_x = with_x + with_right + gap - guest_left
        draw.text((with_x, 948), "WITH", font=tag, fill="white", anchor="lt")
        draw.text((guest_x, 948), guest, font=tag, fill="red", anchor="lt",
                  stroke_width=1, stroke_fill="#272727")
    canvas.save(path)


def gif_frames(path, max_seconds, size, rotation=0):
    frames, end_times = [], []
    elapsed = 0
    with Image.open(path) as gif:
        for frame in ImageSequence.Iterator(gif):
            if elapsed >= max_seconds:
                break
            picture = frame.convert("RGBA").resize(size, Image.Resampling.LANCZOS)
            frames.append(picture.rotate(rotation, expand=True))
            elapsed += frame.info.get("duration", 40) / 1000 or 1 / FPS
            end_times.append(elapsed)
    return frames, end_times


def make_card(path, episode, title, log):
    with Image.open(ART / "28dc0e33-33b2-467d-8c14-fd3cbcebef52.png") as source:
        texture = source.convert("RGBA").resize((2072, 2724), Image.Resampling.LANCZOS)
    texture.putalpha(texture.getchannel("A").point(lambda alpha: round(alpha * .152)))

    # Use the two decorative animations and the red title layout from Episode 25.
    stripe_path = ART / "b2e66821d8 (1).gif"
    stripes, stripe_times = gif_frames(stripe_path, 3.542, (1538, 776), 90)
    sweep, sweep_times = gif_frames(ART / "9e1658956cad329f02773c81fd9c8c03.gif",
                                   2.709, (912, 784))
    label_font = ImageFont.truetype(str(ANTON), 200)
    number_font = ImageFont.truetype(str(ANTON), min(200, 400 // len(episode) + 20))
    heading, title_font, size = wrapped_title(title, ANTON, 57, 1310)
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-f", "rawvideo",
        "-pixel_format", "rgb24", "-video_size", "1920x1080", "-framerate", str(FPS),
        "-i", "-", "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12",
        "-pix_fmt", "yuv420p", str(path)
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log) as process:
        for index in range(4 * FPS):
            t = index / FPS
            card = Image.new("RGB", SIZE, "#ff0000")
            card.paste(texture, (-156 + round(164 * t / 4), -810), texture)
            animated_time = t - 11 / 24
            if animated_time >= 0:
                frame = stripes[min(bisect_right(stripe_times, animated_time), len(stripes)-1)]
                slide = round(1080 * max(0, 1 - animated_time * 6))
                card.paste(frame, (-490, -420 - slide), frame)
                mirrored = frame.transpose(Image.Transpose.ROTATE_180)
                card.paste(mirrored, (1634, 20 + slide), mirrored)
            draw = ImageDraw.Draw(card)
            if t >= 14 / 24:
                draw.text((499, 260), "EPISODE", font=label_font, fill="black", anchor="lt")
            if t >= 18 / 24:
                draw.text((1169, 257), episode, font=number_font, fill="black", anchor="lt")
            if t >= 21 / 24:
                draw.rectangle((252, 575, 1667, 782), fill="white")
                lines = heading.splitlines()
                y = 679 - (len(lines) * (size + 12)) // 2
                for line in lines:
                    draw.text((960, y), line, font=title_font, fill="black", anchor="mt")
                    y += size + 12
            if 0 <= animated_time < 2.7084:
                frame = sweep[min(bisect_right(sweep_times, animated_time), len(sweep)-1)]
                card.paste(frame, (504, 144), frame)
            process.stdin.write(card.tobytes())
        process.stdin.close()
        if process.wait():
            raise ValueError("FFmpeg could not render the animated title card.")


def render(args, work, duration, video_file, audio_file, log):
    heading = work / "heading.png"
    card = work / "card.mp4"
    make_heading(heading, args.episode, args.title.upper(), args.guest)
    print("Rendering animated title card...", flush=True)
    make_card(card, args.episode, args.title.upper(), log)
    normalize = (
        f"fps={FPS},scale=1920:1080:force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p"
    )
    intro_video = (
        f"[0:v]setpts=PTS-STARTPTS,{normalize},trim=end={seconds(INTRO_LENGTH-CARD_LENGTH)},"
        "setpts=PTS-STARTPTS[open];[1:v]setsar=1,setpts=PTS-STARTPTS[card];"
        "[open][card]concat=n=2:v=1:a=0[intro]"
    )
    title_start = seconds(GUEST_LINES_START)
    title_end = seconds(GUEST_LINES_START + GUEST_LINES_LENGTH)
    logo_start = seconds(LOGO_START)
    main_video = (
        f"[2:v]{normalize},trim=start={seconds(args.start)}:duration={seconds(duration)},"
        "setpts=PTS-STARTPTS[body];"
        f"[body][4:v]overlay=x='min(0,-40+(t-{title_start})*100)':"
        f"enable='gte(t,{title_start})*lt(t,{title_end})'[headed];"
        "[5:v]scale=392:392,format=rgba[logo];"
        f"[headed][logo]overlay=x='min(60,-548+(t-{logo_start})*394)':y=-73:"
        f"enable='gte(t,{logo_start})'[episode]"
    )
    outro_video = (
        f"[3:v]setpts=PTS-STARTPTS,{normalize},trim=end={seconds(OUTRO_LENGTH)},"
        "setpts=PTS-STARTPTS[outro]"
    )
    audio_tracks = []
    for source, start, length, label in [
        (0, 0, INTRO_LENGTH, "introaudio"),
        (2, args.start, duration, "episodeaudio"),
        (3, 0, OUTRO_LENGTH, "outroaudio"),
    ]:
        audio_tracks.append(
            f"[{source}:a:0]aresample=48000,aformat=channel_layouts=stereo,"
            f"atrim=start={seconds(start)}:duration={seconds(length)},"
            f"asetpts=PTS-STARTPTS,apad,atrim=duration={seconds(length)}[{label}]"
        )
    graph = ";".join([
        intro_video, main_video, outro_video, *audio_tracks,
        "[intro][introaudio][episode][episodeaudio][outro][outroaudio]"
        "concat=n=3:v=1:a=1[video][audio]",
        "[audio]asplit=2[aac][mp3]"
    ])
    print("Rendering 1080p60 MP4 and MP3...", flush=True)
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "warning", "-stats", "-n",
        "-filter_complex_threads", "2",
        "-i", str(OPENER), "-i", str(card), "-i", str(args.source), "-i", str(OUTRO),
        "-i", str(heading), "-i", str(LOGO),
        "-filter_complex", graph,
        "-map", "[video]", "-map", "[aac]", "-r", str(FPS), "-c:v", "libx264",
        "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-threads", "8",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(video_file),
        "-map", "[mp3]", "-c:a", "libmp3lame", "-b:a", "192k",
        "-metadata", f"title={args.title}", "-metadata", "artist=Orchestrated Way",
        "-metadata", f"track={args.episode}", str(audio_file),
    ], check=True, stdout=log, stderr=log)




def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def open_database():
    database = sqlite3.connect(DATABASE, timeout=30)
    try:
        database.row_factory = sqlite3.Row
        database.execute("PRAGMA foreign_keys = ON")
        database.executescript("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                episode TEXT NOT NULL,
                title TEXT NOT NULL,
                guest TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                status TEXT NOT NULL CHECK (status IN ('rendering','rendered','failed')),
                trim_start REAL NOT NULL,
                trim_end REAL,
                error TEXT
            );
            CREATE TABLE IF NOT EXISTS files (
                job_id TEXT NOT NULL REFERENCES jobs(id),
                kind TEXT NOT NULL CHECK (kind IN ('source','mp4','mp3','log')),
                path TEXT NOT NULL,
                bytes INTEGER,
                drive_url TEXT,
                PRIMARY KEY (job_id, kind)
            );
            CREATE TABLE IF NOT EXISTS cover_runs (
            job_id TEXT PRIMARY KEY REFERENCES jobs(id),
            portrait TEXT, path TEXT, status TEXT, asset_id TEXT,
            design_id TEXT, bytes INTEGER, error TEXT
            );
            CREATE TABLE IF NOT EXISTS deliveries (
                id INTEGER PRIMARY KEY,
                job_id TEXT NOT NULL REFERENCES jobs(id),
                recorded_at TEXT NOT NULL,
                mp4_url TEXT,
                mp3_url TEXT,
                error TEXT
            );
            CREATE TABLE IF NOT EXISTS episode_folders (
                job_id TEXT PRIMARY KEY REFERENCES jobs(id),
                drive_url TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS drive_staging (
                job_id TEXT NOT NULL REFERENCES jobs(id),
                kind TEXT NOT NULL CHECK (kind IN ('mp4','mp3','png')),
                path TEXT NOT NULL,
                bytes INTEGER NOT NULL,
                drive_id TEXT,
                PRIMARY KEY (job_id, kind)
            );
            CREATE TABLE IF NOT EXISTS whatsapp_notifications (
                id INTEGER PRIMARY KEY,
                job_id TEXT NOT NULL REFERENCES jobs(id),
                recorded_at TEXT NOT NULL,
                error TEXT
            );
            CREATE UNIQUE INDEX IF NOT EXISTS one_sent_notification_per_job
            ON whatsapp_notifications(job_id) WHERE error IS NULL;
        """)
        with database:
            yield database
    finally:
        database.close()


def export_stem(episode, caption):
    caption = re.sub(r'[<>:"/\\|?*]', " ", caption)
    caption = " ".join(caption.split()).strip(". ")
    if not caption:
        raise ValueError("The caption needs at least one filename character.")
    return f"Ep{episode}-{caption}"


def run_job(args, *, job_id=None):
    job = job_id or uuid4().hex
    logs = HOME / "Logs"
    logs.mkdir(exist_ok=True)
    log_path = logs / f"episode-{args.episode}-{job[:12]}.log"
    stem = export_stem(args.episode, args.title)
    outputs = [args.output_dir.resolve() / f"{stem}.{ext}" for ext in ("mp4", "mp3")]
    source = args.source.resolve()
    with open_database() as db, log_path.open("w", encoding="utf-8", buffering=1) as log:
        db.execute(
            "INSERT INTO jobs (id,episode,title,guest,started_at,status,trim_start,trim_end)"
            " VALUES (?,?,?,?,?,'rendering',?,?)",
            (job, args.episode, args.title, args.guest, now(), float(args.start),
             None if args.end is None else float(args.end)),
        )
        db.executemany("INSERT INTO files (job_id,kind,path) VALUES (?,?,?)", [
            (job, "source", str(source)), (job, "mp4", str(outputs[0])),
            (job, "mp3", str(outputs[1])), (job, "log", str(log_path)),
        ])
        db.commit()
        print(f"Job {job}\nLog {log_path}", flush=True)
        print(f"{now()} Episode {args.episode}: {args.title}\n"
              f"Source: {source}\nIntro: {OPENER}\nOutro: {OUTRO}\nLogo: {LOGO}\n"
              f"Trim: {args.start} to {args.end if args.end is not None else 'source end'}\n"
              f"Outputs: {outputs[0]} and {outputs[1]}", file=log)
        try:
            args.source = source.resolve(strict=True)
            if args.source.suffix.lower() != ".mp4":
                raise ValueError("The source must be an MP4.")
            db.execute("UPDATE files SET bytes=? WHERE job_id=? AND kind='source'",
                       (source.stat().st_size, job))
            db.commit()
            source_duration = media_duration(args.source)
            end = source_duration if args.end is None else args.end
            if not args.start < end <= source_duration:
                raise ValueError(f"Trim points must fall inside the {float(source_duration):.3f}s source.")
            if end - args.start < Fraction(1, FPS):
                raise ValueError("The trimmed episode must have at least one frame.")
            if any(output.exists() for output in outputs):
                raise ValueError(f"An export already exists in {outputs[0].parent}. Choose another folder.")
            outputs[0].parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="ow-render-", dir=outputs[0].parent) as directory:
                work = Path(directory)
                staged = [work / output.name for output in outputs]
                render(args, work, end - args.start, *staged, log)
                staged[0].rename(outputs[0])
                try:
                    staged[1].rename(outputs[1])
                except OSError:
                    outputs[0].rename(staged[0])
                    raise
            db.executemany("UPDATE files SET bytes=? WHERE job_id=? AND kind=?", [
                (output.stat().st_size, job, kind) for kind, output in zip(("mp4", "mp3"), outputs)
            ])
            db.execute("UPDATE jobs SET status='rendered', finished_at=?, trim_end=? WHERE id=?",
                       (now(), float(end), job))
            print(f"{now()} Both exports completed.", file=log)
        except (Exception, KeyboardInterrupt) as error:
            message = str(error) if not isinstance(error, subprocess.CalledProcessError) else (
                f"FFmpeg or FFprobe exited with code {error.returncode}. See the job log."
            )
            message = message or type(error).__name__
            traceback.print_exc(file=log)
            db.execute("UPDATE jobs SET status='failed', finished_at=?, error=? WHERE id=?",
                       (now(), message, job))
            db.commit()
            raise SystemExit(f"Render failed: {message}\nLog: {log_path}") from None
    for output in outputs:
        print(output)
    return job


def show_jobs(args):
    with open_database() as db:
        rows = db.execute("""
            SELECT jobs.*, (SELECT count(*) FROM files WHERE job_id=jobs.id AND drive_url IS NOT NULL)
                   AS files_on_drive
            FROM jobs WHERE id LIKE ? ORDER BY started_at DESC, rowid DESC LIMIT 20
        """, ((args.job or "") + "%",)).fetchall()
        for job in rows:
            print(f"{job['id']}  Ep {job['episode']}  {job['status']}  "
                  f"Drive {job['files_on_drive']}/2  {job['started_at']}  {job['title']}")
            if job["error"]:
                print(f"  {job['error']}")
            if args.job:
                for row in db.execute("SELECT * FROM files WHERE job_id=? ORDER BY kind", (job["id"],)):
                    print(f"  {row['kind']}: {row['path']}")
                    if row["drive_url"]:
                        print(f"    {row['drive_url']}")
                cover = db.execute("SELECT path,status,error FROM cover_runs WHERE job_id=?", (job["id"],)).fetchone()
                if cover:
                    print(f"  Cover {cover['status']}: {cover['path']}")
                    if cover["error"]:
                        print(f"    {cover['error']}")
                folder = db.execute("SELECT drive_url FROM episode_folders WHERE job_id=?", (job["id"],)).fetchone()
                if folder:
                    print(f"  Drive folder: {folder['drive_url']}")
                for notice in db.execute("SELECT * FROM whatsapp_notifications WHERE job_id=? ORDER BY id", (job["id"],)):
                    result = notice["error"] or "sent"
                    print(f"  {notice['recorded_at']} WhatsApp to Imran: {result}")
                for delivery in db.execute("SELECT * FROM deliveries WHERE job_id=? ORDER BY id", (job["id"],)):
                    if delivery["error"]:
                        print(f"  {delivery['recorded_at']} Drive error: {delivery['error']}")
                for staged in db.execute("SELECT kind, drive_id FROM drive_staging WHERE job_id=?", (job["id"],)):
                    result = staged["drive_id"] or "upload result pending"
                    print(f"  Drive CLI {staged['kind']}: {result}")


def stage_drive_file(args):
    if (args.kind == "png") != (args.cover is not None):
        raise SystemExit("Supply --cover with the Canva export only when staging the PNG.")
    if not DRIVE_CLI.is_file():
        raise SystemExit(f"Google Workspace CLI is missing at {DRIVE_CLI}")
    with open_database() as db:
        job = db.execute("SELECT * FROM jobs WHERE id=? AND status='rendered'", (args.job,)).fetchone()
        if job is None:
            raise SystemExit("Use the full job ID of a completed render.")
        output = db.execute("SELECT * FROM files WHERE job_id=? AND kind=?", (args.job, args.kind)).fetchone()
        if output is not None and output["drive_url"]:
            print(f"Already delivered. {output['drive_url']}")
            return
        title = f"{export_stem(job['episode'], job['title'])}.{args.kind}"
        if args.cover is None:
            if output is None:
                raise SystemExit(f"The job has no recorded {args.kind.upper()} export.")
            source = Path(output["path"])
            title = source.name
        else:
            source = args.cover.resolve()
            with Image.open(source) as image:
                if image.format != "PNG":
                    raise SystemExit("Supply the exported Canva PNG.")
                image.verify()
        size = source.stat().st_size
        if size == 0 or (output is not None and size != output["bytes"]):
            raise SystemExit(f"File size does not match the completed export. {source}")
        if args.retry:
            db.execute("DELETE FROM drive_staging WHERE job_id=? AND kind=? AND drive_id IS NULL",
                       (args.job, args.kind))
        claimed = db.execute("INSERT OR IGNORE INTO drive_staging (job_id,kind,path,bytes) VALUES (?,?,?,?)",
                             (args.job, args.kind, str(source), size))
        if not claimed.rowcount:
            staged = db.execute("SELECT * FROM drive_staging WHERE job_id=? AND kind=?",
                                (args.job, args.kind)).fetchone()
            if staged["drive_id"] and (staged["path"], staged["bytes"]) == (str(source), size):
                print(json.dumps({"id": staged["drive_id"], "title": title, "fileSize": size}))
                return
            raise SystemExit("A staging attempt already exists. Check Drive and the upload log before retrying.")

    log_path = HOME / "Logs" / f"drive-{args.job}-{args.kind}.log"
    try:
        with log_path.open("ab") as log:
            result = subprocess.run([str(DRIVE_CLI), "drive", "create_file", "--filePath", str(source),
                                     "--title", title, "--contentMimeType", DRIVE_MIME_TYPES[args.kind],
                                     "--disableConversionToGoogleType"], stdout=subprocess.PIPE, stderr=log)
            log.write(result.stdout)
        result.check_returncode()
        uploaded = json.loads(result.stdout)
        drive_id = uploaded["id"]
        if not isinstance(drive_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", drive_id):
            raise ValueError("Missing Drive file ID")
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, TypeError) as error:
        with open_database() as db:
            db.execute("INSERT INTO deliveries (job_id,recorded_at,error) VALUES (?,?,?)",
                       (args.job, now(), f"{args.kind.upper()} CLI staging failed. See {log_path}"))
        raise SystemExit(f"Google Workspace CLI upload failed. See {log_path}") from error
    with open_database() as db:
        db.execute("UPDATE drive_staging SET drive_id=? WHERE job_id=? AND kind=?",
                   (drive_id, args.job, args.kind))
    print(json.dumps({"id": drive_id, "title": title, "fileSize": size}))


def record_delivery(args):
    with open_database() as db:
        row = db.execute("SELECT status FROM jobs WHERE id=?", (args.job,)).fetchone()
        if row is None or row["status"] != "rendered":
            raise SystemExit("Use the full job ID of a completed render.")
        updates = [(kind, url) for kind, url in (("mp4", args.mp4_url), ("mp3", args.mp3_url)) if url]
        if not updates and not args.error and not args.folder_url:
            raise SystemExit("Supply a verified Drive URL or an upload error.")
        if args.folder_url:
            parsed = urlsplit(args.folder_url)
            if (parsed.scheme != "https" or parsed.hostname != "drive.google.com"
                    or not re.fullmatch(r"/drive/(?:u/[0-9]+/)?folders/[A-Za-z0-9_-]+/?", parsed.path)):
                raise SystemExit("Supply the verified Google Drive episode folder URL.")
            folder_url = "https://drive.google.com" + parsed.path.rstrip("/")
            folder = db.execute("SELECT drive_url FROM episode_folders WHERE job_id=?", (args.job,)).fetchone()
            if folder and folder["drive_url"] != folder_url:
                raise SystemExit("This job already has a different episode folder.")
            db.execute("INSERT OR IGNORE INTO episode_folders VALUES (?,?)", (args.job, folder_url))
        for kind, url in updates:
            parsed = urlsplit(url)
            if parsed.scheme != "https" or parsed.hostname != "drive.google.com":
                raise SystemExit(f"Supply a Google Drive file URL for the {kind.upper()}.")
            db.execute("UPDATE files SET drive_url=? WHERE job_id=? AND kind=?",
                       (url, args.job, kind))
        if updates or args.error:
            db.execute("INSERT INTO deliveries (job_id,recorded_at,mp4_url,mp3_url,error) VALUES (?,?,?,?,?)",
                       (args.job, now(), args.mp4_url, args.mp3_url, args.error))


def record_whatsapp(args):
    with open_database() as db:
        completed = db.execute("""
            SELECT 1 FROM episode_folders WHERE job_id=?
            AND (SELECT count(*) FROM files WHERE job_id=? AND kind IN ('mp4','mp3')
                 AND drive_url IS NOT NULL)=2
        """, (args.job, args.job)).fetchone()
        if not completed:
            raise SystemExit("Record the verified episode folder and both Drive file links first.")
        sent = db.execute("SELECT 1 FROM whatsapp_notifications WHERE job_id=? AND error IS NULL",
                          (args.job,)).fetchone()
        if sent:
            print("WhatsApp notification to Imran was already recorded.")
            return
        db.execute("INSERT INTO whatsapp_notifications (job_id,recorded_at,error) VALUES (?,?,?)",
                   (args.job, now(), args.error))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    render_parser = commands.add_parser("render", help="create the MP4 and MP3")
    render_parser.add_argument("source", type=Path, help="Riverside/source MP4")
    render_parser.add_argument("--episode", required=True, help="episode number")
    render_parser.add_argument("--title", required=True, help="episode heading")
    render_parser.add_argument("--guest", default="", help="guest name for the lower third")
    render_parser.add_argument("--start", type=timecode, default=Fraction(0), help="source in point")
    render_parser.add_argument("--end", type=timecode, help="exclusive source out point")
    render_parser.add_argument("--output-dir", type=Path, default=HOME / "Exports",
                               help="local export folder")
    status = commands.add_parser("status", help="list recent jobs and delivery status")
    status.add_argument("--job", help="show file and error details for a matching job ID")
    staging = commands.add_parser("stage-drive", help="upload one episode file to My Drive with gwscli")
    staging.add_argument("--job", required=True, help="full ID of the rendered job")
    staging.add_argument("--kind", required=True, choices=DRIVE_MIME_TYPES)
    staging.add_argument("--cover", type=Path, help="path of the Canva PNG when uploading a cover")
    staging.add_argument("--retry", action="store_true",
                         help="retry after confirming the prior upload ended and created no Drive file")
    upload = commands.add_parser("record-upload", help="record a Google Drive delivery result")
    upload.add_argument("--job", required=True, help="full ID of the rendered job")
    upload.add_argument("--folder-url")
    upload.add_argument("--mp4-url")
    upload.add_argument("--mp3-url")
    upload.add_argument("--error", help="upload error to record")

    whatsapp = commands.add_parser("record-whatsapp", help="record the WhatsApp notification to Imran")
    whatsapp.add_argument("--job", required=True)
    whatsapp.add_argument("--error", help="record a failed WhatsApp attempt")

    args = parser.parse_args()
    if args.command == "status":
        return show_jobs(args)
    if args.command == "stage-drive":
        return stage_drive_file(args)
    if args.command == "record-upload":
        return record_delivery(args)
    if args.command == "record-whatsapp":
        return record_whatsapp(args)
    if not args.episode.isascii() or not args.episode.isdecimal() or len(args.episode) > 5:
        render_parser.error("Use an episode number with up to five digits.")
    args.title = " ".join(args.title.split())
    args.guest = " ".join(args.guest.split())
    if not args.title:
        render_parser.error("Enter an episode heading.")
    try:
        export_stem(args.episode, args.title)
    except ValueError as error:
        render_parser.error(str(error))
    run_job(args)


if __name__ == "__main__":
    main()
