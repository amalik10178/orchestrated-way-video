"""Render local MP4 and MP3 exports for Orchestrated Way."""
import argparse
import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
from threading import Thread
import tkinter as tk
from tkinter import filedialog, ttk
from types import SimpleNamespace
from uuid import uuid4

import render_episode as media

HOME = media.HOME
STAMP = re.compile(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)")


def prepare(data):
    source = Path(data.get("source", "")).resolve(strict=True)
    if not source.is_file() or source.suffix.lower() != ".mp4":
        raise ValueError("Select the source MP4.")
    episode = str(data.get("episode", "")).strip()
    title = " ".join(data.get("caption", "").split())
    guest = " ".join(data.get("guest", "").split())
    if not re.fullmatch(r"[0-9]{1,5}", episode) or not title or not guest:
        raise ValueError("Enter the episode number, caption, and participant name.")
    output = Path(data.get("output_dir") or HOME / "Exports").resolve()
    start = media.timecode(data.get("start") or "0")
    end = media.timecode(data["end"]) if data.get("end") else media.media_duration(source)
    if start >= end:
        raise ValueError("The end time must be after the start time.")
    return SimpleNamespace(source=source, episode=episode, title=title, guest=guest,
                           start=start, end=end, output_dir=output)


def run(data, active):
    args = prepare(data)
    job = uuid4().hex
    logfile = HOME / "Logs" / f"episode-{args.episode}-{job[:12]}.log"
    total = float(args.end - args.start + media.INTRO_LENGTH + media.OUTRO_LENGTH)
    active(logfile, total)
    media.run_job(args, job_id=job)
    return args.output_dir


def progress(logfile, duration):
    if not logfile.is_file():
        return 0, "Starting the render…"
    with logfile.open("rb") as stream:
        stream.seek(max(0, logfile.stat().st_size - 16384))
        tail = stream.read().decode("utf-8", errors="replace")
    stamps = STAMP.findall(tail)
    if not stamps:
        return 0, "Rendering the animated title card…"
    hour, minute, second = map(float, stamps[-1])
    done = hour * 3600 + minute * 60 + second
    percent = min(100, int(100 * done / duration))
    return percent, f"Media render {percent}%  •  {int(done) // 60}:{int(done) % 60:02} rendered"


def window():
    root = tk.Tk()
    root.title("Orchestrated Way · Episode Export")
    root.minsize(650, 400)
    root.columnconfigure(0, weight=1)
    panel = ttk.Frame(root, padding=22)
    panel.grid(sticky="nsew")
    panel.columnconfigure(1, weight=1)
    ttk.Label(panel, text="Export an episode", font=("Segoe UI", 18, "bold")).grid(
        row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))
    fields = {}
    rows = [
        ("source", "Source MP4", ("MP4 video", "*.mp4")),
        ("episode", "Episode number", None),
        ("guest", "Participant", None),
        ("caption", "Episode caption", None),
        ("start", "Start time (optional)", None),
        ("end", "End time (optional)", None),
        ("output_dir", "Save to", "folder"),
    ]

    def pick(key, options):
        value = (filedialog.askdirectory(parent=root) if options == "folder" else
                 filedialog.askopenfilename(parent=root, filetypes=[options]))
        if value:
            fields[key].set(value)

    for index, (key, label, browse) in enumerate(rows, 1):
        fields[key] = tk.StringVar(value=str(HOME / "Exports") if key == "output_dir" else "")
        ttk.Label(panel, text=label).grid(row=index, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(panel, textvariable=fields[key]).grid(row=index, column=1, sticky="ew", pady=4)
        if browse:
            ttk.Button(panel, text="Browse…", command=lambda k=key,b=browse: pick(k,b)).grid(
                row=index, column=2, padx=(8, 0))
    ticker = ttk.Progressbar(panel, maximum=100, mode="determinate")
    ticker.grid(row=8, column=0, columnspan=3, sticky="ew", pady=(14, 5))
    message = tk.StringVar(value="Ready. Files are saved locally.")
    ttk.Label(panel,textvariable=message,wraplength=580,justify="left").grid(
        row=9,column=0,columnspan=3,sticky="w",pady=(0,8))
    events = Queue()
    running = False
    active_render = None

    def submit():
        nonlocal running
        if running:
            return
        payload = {key: value.get().strip() for key,value in fields.items()}
        if not all(payload[key] for key in ("source", "episode", "guest", "caption")):
            message.set("Choose the source MP4 and enter the episode number, participant, and caption.")
            return
        running = True
        begin.state(["disabled"])
        ticker.configure(value=0)
        message.set("Checking episode inputs…")

        def worker():
            try:
                folder = run(payload, lambda path, total: events.put(("render", (path, total))))
                events.put(("done", folder))
            except (Exception, SystemExit) as error:
                events.put(("error", str(error)))
        Thread(target=worker, daemon=True).start()

    def poll():
        nonlocal running, active_render
        try:
            while True:
                kind, value = events.get_nowait()
                if kind == "render":
                    active_render = value
                    continue
                ticker.configure(value=100 if kind == "done" else 0)
                active_render = None
                running = False
                begin.state(["!disabled"])
                if kind == "done":
                    message.set(f"Complete. MP4 and MP3 saved in {value}")
                    folder_button.configure(command=lambda folder=value: os.startfile(folder))
                    folder_button.state(["!disabled"])
                else:
                    message.set(value)
        except Empty:
            pass
        if active_render:
            try:
                percent, label = progress(*active_render)
                ticker.configure(value=percent)
                message.set(label)
            except OSError:
                pass
        root.after(500,poll)

    begin = ttk.Button(panel,text="Start",command=submit)
    begin.grid(row=10,column=1,sticky="e")
    folder_button = ttk.Button(panel,text="Open exports",state="disabled")
    folder_button.grid(row=10,column=2,padx=(8,0))

    def close():
        if running:
            message.set("Leave this window open until the export finishes.")
        else:
            root.destroy()

    root.protocol("WM_DELETE_WINDOW",close)
    root.after(500,poll)
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job",type=Path,help="run the same workflow with a JSON submission")
    args = parser.parse_args()
    if args.job is None:
        window()
        return
    try:
        data=json.loads(args.job.read_text(encoding="utf-8-sig"))
        run(data, lambda path, total: None)
    except (Exception, SystemExit) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
