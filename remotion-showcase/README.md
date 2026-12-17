# Episode 26 Remotion showcase

A 19.1-second, 1080p60 teaser for Orchestrated Way's interview with Rich Begel. The timeline has a red opening, a left-to-right wipe into the interview, an animated guest lower third, and a slide into the end card. The interview audio comes from the Episode 26 export.

## Open in Remotion Studio

Install Node.js and FFmpeg. In PowerShell, run these commands from `remotion-showcase` using your corrected Episode 26 MP4.

```powershell
npm ci
$source = 'D:\path\to\corrected-Episode-26.mp4'
ffmpeg -hide_banner -loglevel error -n -ss 60.45 -i $source -t 14.2 -map 0:v:0 -map 0:a:0 -vf scale=1280:-2 -c:v libx264 -preset veryfast -crf 19 -c:a aac -b:a 160k -movflags +faststart public/episode-26-excerpt.mp4
npm run dev
```

Open **Episode26Showcase** in Studio and scrub to about **0:04.7** for the guest nameplate. The opening copy, interview badge, nameplate text, and end card are editable Studio layers. The excerpt stays in your local `public` directory.

Run `npm run lint` to check the branch. To export the teaser from the command line, use `npx remotion render Episode26Showcase out/episode-26-showcase.mp4`.
