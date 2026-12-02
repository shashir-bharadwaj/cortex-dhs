CORTEX DHS - RUN FROM THIS FOLDER
=================================

This folder holds ready-to-run Docker images of the Cortex DHS app.
No source code, build tools or internet access are needed.

START
  1. Start Docker Desktop and wait for "Engine running".
  2. Double-click start.bat.
  3. Open http://localhost:8080 (others on the network: http://<this VM's IP>:8080).
     Logins: admin@cortex.com / admin   doctor@cortex.com / doctor   nurse@cortex.com / nurse

STOP / CHECK
  stop.bat    - stops the app (data is kept)
  status.bat  - shows container status and recent backend logs

THINGS TO KNOW
  * Only ONE person's Docker Desktop can run on this VM at a time. If Docker
    Desktop says another user is running it, that user must quit Docker Desktop
    (tray whale icon > Quit) before you can start yours.
  * Each person's Docker has its OWN copy of the database. If you start the app,
    colleagues see the data in your copy, not in someone else's.
  * The app keeps running only while your Docker Desktop is running. Disconnect
    from RDP instead of signing out.
  * You need to be in the "docker-users" group, or run start.bat from a terminal
    opened with "Run as administrator".
  * images\VERSION.txt shows which code version the images were built from.
    start.bat loads the new images automatically after the folder is updated
    (and restarts the app on them; data is kept).

UPDATING THE IMAGES (maintainers)
  From the repo, run:  powershell -File deploy\export-shared-bundle.ps1 -Build
  This rebuilds the images and refreshes this folder.
