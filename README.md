# FRCAutoScout

[Open FRCAutoScout](https://leoshrotri.github.io/FRCAutoScout/) · [Q12](https://leoshrotri.github.io/FRCAutoScout/Mirage-Q12.html) · [Q25](https://leoshrotri.github.io/FRCAutoScout/Mirage-Q25.html) · [Q47](https://leoshrotri.github.io/FRCAutoScout/Mirage-Q47.html)

A static scouting tool for FRC REBUILT. Serve the repository root over HTTPS or localhost with a server supporting byte ranges for video seeking. GitHub Pages serves the main branch. The site has no application backend.

## New sessions

Enter a team number and select a local file, a CORS-enabled direct video URL, or a YouTube link. For YouTube, use a desktop browser that supports video tab sharing. Share only the video tab and keep both windows visible. The tab clock measures elapsed capture time, so pauses and seeking in YouTube will affect timestamps. Files and direct video use media time.

Click the robot to initialize a local RGB patch tracker. It searches nearby pixels for a similar appearance and updates the template. The number labels your selection. There is no bumper OCR. Correct drift by clicking again, particularly after occlusions or camera cuts. Mark each scored shot with S and each miss with M. Export the event log before leaving. Video frames and shot logs stay in the browser.

## Reviewed footage

The three Mirage replays include manually reviewed tracks, fitted fuel paths and precomputed estimates. Links to the original Tidal Tumble broadcasts and official TBA results are on each replay page. Counts are scouting estimates. Individual robot outcomes cannot be established from the alliance total. Each HTML file includes the reviewed coordinates and scoring logic. Its matching silent video must remain beside it.

The analysis directory preserves the offline Python research scripts, path annotations and candidate data for Q12 (root and red), Q47 (blue) and Q25 (q25). These match-specific scripts used Python 3.11, NumPy, OpenCV, SciPy and FFmpeg. They rely on original camera coordinates, local source videos and intermediate files. They are separate from the deployed site. To inspect the Q25 count without regenerating video, run python events.py inside analysis/q25 with the included v*.txt files. The fitted trajectory test uses an estimated hub center of x=640 with a 45 pixel margin and y=549 at the rim. The model cannot distinguish front and back rim misses reliably.

Original broadcasts are credited to the event video producers. FRCAutoScout is an independent scouting project.
