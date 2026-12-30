# FRCAutoScout

[Local app](http://127.0.0.1:8765/) · [Pages address](https://leoshrotri.github.io/FRCAutoScout/) · [Deployment status](https://github.com/Leoshrotri/FRCAutoScout/actions)

## Local engine

Paste a public, single-match YouTube link, type the number printed on the bumper and select **Analyze**. The app produces an estimated count of attempts, likely makes and shooting accuracy, a synchronized overlay and a downloadable shot log. The reviewed Mirage cards open the original human-reviewed replays. Entering those same links in the form runs the automatic estimator separately.

The website needs the local Python engine for automatic analysis. GitHub Pages serves the interface and reviewed examples. It cannot run the models itself. Use the local address after startup if the hosted page is unavailable or your browser blocks local connections.

On macOS with Python 3.11, FFmpeg and Node 22+ installed, open **Start FRCAutoScout.command** from the repository. The first run installs dependencies and verified model weights. Leave the terminal open while using the app. Alternatively run these commands from the repository root on a computer with those prerequisites.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r auto/requirements.txt
.venv/bin/python auto/prepare.py
.venv/bin/python auto/server.py --open
```

This service listens only on 127.0.0.1 port 8765. It processes one job at a time. Video, model weights, detections and fitted arcs are cached locally under .cache. Remove a video's cache files to reprocess it after changing the models. Use only material you are authorized to analyze. Public clips must be available to yt-dlp, under ten minutes and below the size cap of 450 MB. Private, live, restricted and multi-match streams are unsupported.

## Scope of automatic results

Designed for a fixed wide field view of 2026 REBUILT. Camera cuts, low resolution, unexpected frame layouts, overlapping partners, concealed bumpers, dumpers and a blocked view of the hub can all cause significant errors. Use the coverage and bumper read counts to decide whether to inspect the replay. Coverage measures time with a track and cannot certify identity. Missing intervals are not counted. The model may decline a clip with too few clear reads.

The estimator fits parabolic curves to moving yellow regions. It tests the projected release against nearby robot tracks and uses the projected distance from the center of the hub to estimate a make. It cannot observe depth or sensor credit and does not check hub activity. The result is a shooting estimate, not an official score. The reviewed examples use additional human judgment and alliance score checks. A successful automatic run does not perform those checks.

## Dependencies and credits

The local engine uses [Team Paradox’s Parallax det_v5 main detector](https://huggingface.co/TeamParadox/parallax-det-v5) with Ultralytics (AGPL-3.0) and [Jonathan Norris’s small bumper reader](https://huggingface.co/jonathannorris/frc-vision-scout). The network and decoding functions in auto/reader.py are adapted from [FRC Vision Scout](https://github.com/jonathannorris/frc-vision-scout/blob/main/src/frc_vision_scout/identity_small.py) with the MIT notice in auto/READER-LICENSE.txt. Model weights are retrieved separately, checked against pinned SHA-256 values and excluded from git. Python dependencies include OpenCV, SciPy, NumPy, PyTorch and yt-dlp. The clip decoder uses FFmpeg.

## Manual review

Select **Manual review**. Enter a team number and select a local file, a CORS-enabled direct video URL, or a YouTube link. For YouTube, use a desktop browser that supports video tab sharing. Share only the video tab and keep both windows visible. The tab clock measures elapsed capture time, so pauses and seeking in YouTube will affect timestamps. Files and direct video use media time.

Click the robot to initialize a local RGB patch tracker. It searches nearby pixels for a similar appearance and updates the template. The number labels your selection. There is no bumper OCR. Correct drift by clicking again, particularly after occlusions or camera cuts. Mark each scored shot with S and each miss with M. Export the event log before leaving. Video frames and shot logs stay in the browser.

## Reviewed footage

The three Mirage replays include manually reviewed tracks, fitted fuel paths and precomputed estimates. Links to the original Tidal Tumble broadcasts and official TBA results are on each replay page. Counts are scouting estimates. Individual robot outcomes cannot be established from the alliance total. Each HTML file includes the reviewed coordinates and scoring logic. Its matching silent video must remain beside it.

The analysis directory preserves the offline Python research scripts, path annotations and candidate data for Q12 (root and red), Q47 (blue) and Q25 (q25). These match-specific scripts used Python 3.11, NumPy, OpenCV, SciPy and FFmpeg. They rely on original camera coordinates, local source videos and intermediate files. They are separate from the deployed site. To inspect the Q25 count without regenerating video, run python events.py inside analysis/q25 with the included v*.txt files. The fitted trajectory test uses an estimated hub center of x=640 with a 45 pixel margin and y=549 at the rim. The model cannot distinguish front and back rim misses reliably.

Original broadcasts are credited to the event video producers. FRCAutoScout is an independent scouting project.

## Cloud deployment

The site is hosted on GitHub Pages. The Python service can run separately on Modal. The public frontend defaults to the local engine until a deployment URL is configured. Before making a worker public, enforce a workspace spending limit. A single T4 container is allowed and the worker scales to zero. This limits concurrency, not total cost. Polling, video playback and waiting for idle shutdown can consume compute credits too.

With a signed-in Modal CLI, run `modal deploy cloud.py` from the repository root and set `remoteEngine` in automatic.js to the returned HTTPS endpoint without a trailing slash. Verify a fresh clip with the hosted service before relying on it. Some YouTube videos may be blocked from datacenter networks. The worker keeps a temporary cache of video and detections. Session links expire when the container shuts down.

The camera preflight samples up to twelve frames after the video is available. The analysis chooses a consistent hub position and pads missing pixels outside the frame. Padding preserves coordinates but cannot restore occluded shots. The projection model still assumes a wide broadcast camera.
