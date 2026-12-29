# VISUTE Pi Game Console

[Download & setup](https://vidit-shringi.github.io/consoli-py/) · [Images & hashes](https://github.com/vidit-shringi/consoli-py/releases/latest) · [Touch demo](https://vidit-shringi.github.io/consoli-py/pad.html#demo)

Developer preview based on Raspberry Pi OS Lite (Trixie). Primary target Raspberry Pi 4B 8 GB with HDMI, keyboard and networking. No physical board validation yet. The first release has local imports only. Later images include the Games button on the paired phone. No proprietary ROMs, firmware for emulated consoles or BIOS downloads are supplied.

## Preview 15 · Four-phone Ludo

[TV board](https://github.com/vidit-shringi/consoli-py/releases/latest/download/VISUTE-Ludo.png) · [Home](https://github.com/vidit-shringi/consoli-py/releases/latest/download/VISUTE-Home.png)

1. Update with **U**. Connect four phones to the same trusted Wi-Fi network as the Pi, or use **W** to start a local hotspot. No internet is needed for Ludo.
2. Press **6** on Home or tap Start on the first paired phone. Scan the same TV code on each phone. Phones that are already paired count towards the four. Keep the tabs open.
3. The fourth connection starts the game. Each player controls four numbered tokens. The active player taps the die, then picks a highlighted number. Watch the board on the TV. The Pi validates each roll and move.
4. Roll six to enter. A six or capture grants another turn. Stars are safe, shared spaces do not block movement, and landing on opponents outside safety returns them to base. Finish all four tokens by exact count to win.
5. If someone disconnects, the game pauses. Reopen the same browser tab or rescan the TV code to take a vacant seat. Use **R** on the Pi to restart, **Esc** to leave. A match lasts only while the table is open.

For other games, press **P** once per additional phone. Four virtual gamepads are available when Linux input permissions allow. Player 1 controls launcher navigation, touchpad, graphics settings and Exit. Multiplayer depends on the game and emulator. Only Ludo uses the synchronized dice view.

## Play now

VISUTE runs games on the Pi. No PC pairing is needed. Press **U** to update from Preview 10–14. Older supported releases use **4 → U**. This replaces the streaming controls and stops installing Moonlight. Already installed applications and personal settings are left in place.

[Red Blood screenshot](https://github.com/vidit-shringi/consoli-py/releases/latest/download/VISUTE-Red-Blood.png) · [Game import guide](INSTALL.md#red-blood)

Press **E** on the Pi. Paste a direct HTTPS file URL into Red Blood and choose **Install**, or select **Local file / ZIP / Torrent**. Confirm the source. After installation, use **Esc → L** to play from Library. To download a curated game without typing a link, press **B** from Home.

For a local Internet Archive .torrent with one supported game, choose **E → Local file / ZIP / Torrent**. Check the source and size before confirming. This uses HTTPS without peers. [Requirements and limitations](INSTALL.md#archive-metadata-and-local-installation)

Press **5** from Home or tap **X** on a paired phone from Home. Move with the arrow keys or D-pad, press **Enter / A** to choose a game and again to start, and **Esc / B** to go back. The first two games run without internet or extra emulators. Use the phone's classic D-pad for precise inputs.

| Tile | What to do |
| --- | --- |
| Dusk Circuit | Change lanes with left and right. Tap A or Space repeatedly to accelerate. Down brakes. Beat the rival over 1.5 km while avoiding traffic. |
| Chase 30 | Score 30 in 12 balls before losing three wickets. Time your stroke to the green band. A or Space plays a drive, right attempts a riskier six. |
| GTA • PSP | Use PPSSPP on ARM64 with a PSP ISO, CSO or PBP you own. Try Liberty City Stories or Vice City Stories. No reVC required. |
| GTA III / Vice City | Open the classic ARM port setup. See [engine requirements](INSTALL.md#classic-gta-setup). |
| Red Blood | Install a supported file or single-game ZIP from a trusted source. |
| Free games | Select a homebrew game, then press Enter to download it. |

### PSP import

On a new installation include PSP in the emulator selection. If you previously skipped it, see the manual command below. The GTA tile looks in ~/Games and ~/roms/psp for a PSP filename containing GTA or Grand Theft Auto. It opens the first match. For a second title use Library. With no match, pick a game from local storage or a mounted USB drive. Keep at least 1 GiB free beyond the file size. Let the copy finish before removing your drive. A matching filename does not verify game contents.

If Flathub is configured but PPSSPP is missing, exit with Q from Home and run as your normal user, then reboot.

~~~bash
flatpak install --user flathub org.ppsspp.PPSSPP
sudo reboot
~~~

The Pi does not include commercial games, bypass sign-in or run Windows games locally. Both offline games are original VISUTE titles. Hardware performance and individual controller mappings need testing on a real Pi.

## Obsidian · Preview 11

![VISUTE Home captured on a virtual display](https://github.com/vidit-shringi/consoli-py/releases/latest/download/VISUTE-Home.png)

Press **U** from Home on Preview 10. On older supported versions press **4 → U**. Keep the Pi online for downloads. The pre-rendered glass V is cached for the TV screen.

| Key | Action |
| --- | --- |
| C then ← or → | Choose classic GTA III or Vice City. Press A for optional ARM64 engine setup or Enter to use a local engine. |
| E | Open Red Blood for direct links, ZIPs and text-only reference listings. |
| B | Install from the curated homebrew list. Page Down shows more GBA titles. |
| 3 then J | Switch between mGBA and VBA-M when installed. |
| D | Check packages, game files and GPU status. |

[Local GTA requirements, setup and troubleshooting](INSTALL.md#classic-gta-setup)

## Installer

[Install and build guide](INSTALL.md) · [Bash installer](install-games.sh) · [Manifest](games.json) · [pi-gen stage](pi-gen-stage.sh) · [Home screen capture](https://github.com/vidit-shringi/consoli-py/releases/latest/download/VISUTE-Home.png)

The console uses a cached glass background and an extruded ASCII mark. Press U from Home to check for updates, D for diagnostics, or 4 then A to retry installation. Previous releases use 4 then U. The first upgrade may download several large packages. Use a stable connection and keep the power on.

ROM directories under ~/roms are scanned alongside ~/Games. Launch Mineclonia, PortMaster and local game hooks from Library. A launcher entry can exist before the matching game is supplied. See INSTALL.md for the complete list of engines, files and restrictions.

## Preview 9 · Game drive, local Vice City and phone controls

Press **4** or **B** to see usable, used and free GiB on the filesystem containing ~/Games. Usable means space already used plus space available to the current account. System files count towards used space. The phone shows a snapshot when opening Games and after a transfer. The demo cannot read a Pi.

Preview 11 can still launch a prepared ~/Games/ViceCity folder. Keep a backup before moving game files.

On your paired phone choose **Layout → GTA • Dual sticks** in landscape. The left stick moves or steers and the right stick is for the camera. Digital LT/RT send full trigger values. L/R are shoulders. L3/R3 are separate buttons. The face buttons use Xbox positions in this mode. Select gamepad in the game and bind actions if necessary. Switch back to Pro for retro games. Save before Exit.

## Preview 8 · Exit and GBA

Save your progress in-game first. Tap **⌂ Exit** on the paired gamepad and confirm. RetroArch uses the virtual pad's tenth button. The keyboard fallback is Esc. PPSSPP uses Alt+F4 in Openbox. Check the TV for prompts. VISUTE returns Home when the emulator closes. This does not force-kill a frozen emulator or create save states.

Press **B** and **Page Down** for nine more GBA games. These download on demand from [Homebrew Hub](https://github.com/gbadev-org/games/tree/5959586dbc2faf0e4e60351bc5761242ebccae2d/entries). Each developer retains their own license. No commercial game downloads are included. Press I to import your own supported game files.


## Framework updates

On Preview 7 and later, close your game and connect to the internet. Press **4** for Settings and **U** for Check for updates. Confirm the offered version. Enter your password at the console if prompted. VISUTE restarts after installation. Press P to pair your phone again. The base OS remains in place. New frameworks can request system packages at the next launch.

### Install the updater once on older VISUTE previews

Back up games and saves first. This requires an existing VISUTE installation on Raspberry Pi OS Trixie. Press Q from the launcher to reach the shell, then run these commands.

~~~bash
cd ~
curl -fsSL https://vidit-shringi.github.io/consoli-py/updater.py -o visute-update.py && sudo python3 -I visute-update.py
~~~

Confirm with y. After installation succeeds, run `sudo reboot`. If dependencies are missing, follow the printed package instructions and retry. The older update6.sh installs only Preview 6 and should no longer be used.

### Recovery

The installer keeps the previous launcher in a directory named /opt/visute.backup-* and leaves home directories alone. To swap back to the latest backup, quit with Q or sign in on Ctrl+Alt+F2 if the launcher has stopped. Run `sudo python3 -I /opt/visute/updater.py rollback`, confirm the backup, then run `sudo reboot`. A rollback to a legacy version removes the Settings update button until you reinstall the updater. Backups consume space and are kept until manually removed.

### Publishing a framework release

Commit approved changes to main. In [Build VISUTE](https://github.com/vidit-shringi/consoli-py/actions/workflows/image.yml), select Run workflow on main. Changes to build.sh or the workflow itself also trigger publishing on main. Let the current build finish before starting another. Use a fresh run for each release. The action tests the launcher and packages the same files into both SD images and VISUTE-framework.zip. It publishes the archive and visute.json with the latest GitHub release. Users see only a higher preview number or attempt. A normal source edit alone does not ship a framework update.

Keep package.py's file list current. This channel supports flat launcher files for Trixie on both architectures. Preview 10 adds versioned package provisioning through install-games.sh. The updater trusts this repository and GitHub HTTPS. SHA-256 detects corrupted downloads but is not an independent signature. Protect main and release permissions.

## Prepare a spare card

1. Download VISUTE-arm64.img.xz for the Pi 4B. The armhf image, when listed, is experimental for 32-bit Pi computers. Low memory, missing Wi-Fi, older CPUs and package availability can limit features. No Pico support.
2. Match the SHA256SUMS entry using PowerShell (example below). These are checksums, not independent signatures.
3. Back up the card. Writing erases everything. Use Raspberry Pi Imager → Use custom → select the compressed image → select the correct spare card (16 GB or larger) → write and verify. Keep your Recalbox card intact.
4. Plug in HDMI and keyboard. Use Ethernet on first boot if possible. Follow Raspberry Pi OS account creation and sign in as the first user on the local console. Standard Pi startup, resizing, localization and account prompts may appear before VISUTE.
5. The VISUTE Gaming Console banner appears at console login. Check network status. If Wi-Fi is blocked, set the correct WLAN country under raspi-config localization options, then open Network settings to activate a connection. DNS, accurate time and outgoing HTTPS are needed for setup.
6. Accept GUI installation. After dependencies install, confirm network and display, then use arrows and Space to choose cores in the graphical wizard. Enter advances and confirms. Scroll down for Mega Drive. To repair a download press 3, then Enter. Allow time for APT and optionally Flathub. Enable automatic local login only on a trusted device. Without it, log in each boot. Do not unplug during installation.

~~~powershell
Get-FileHash .\VISUTE-arm64.img.xz -Algorithm SHA256
~~~

## Preview 6 • PixelBoost and hold-to-fast-forward

Open PixelBoost on the paired controller, or press 4 to open Pi Settings. G cycles graphics, T cycles RetroArch fast-forward limits (2×, 3×, 4×), and V toggles the RetroArch FPS counter. Changes are saved globally and applied on the next launch. Hold ▶▶ on the gamepad during play to accelerate. Release for normal speed. Actual speed depends on the core and available CPU/GPU performance.

| Mode | RetroArch | PPSSPP |
|---|---|---|
| Original | Nearest-neighbor pixels | 1× |
| Balanced (default) | Bilinear smoothing | Keep current resolution |
| Enhanced HD | Sharp bilinear scaling | 2× |
| Ultra | Directional smoothing | 2× |
| Cinematic | Soft CRT scanlines and vignette | 2× |

Try Enhanced HD for GBA. Use Balanced if the display driver or core cannot load the GLSL preset, or if performance suffers. The launcher offers a Balanced retry on a reported launch error. Filters operate at the display resolution and preserve aspect ratio. They cannot recover missing artwork. No forced HDMI mode or automatic FPS-based switching. RetroArch launch settings are temporary and saving config on exit is disabled for these launches.

The phone sends a dedicated R2 input for fast-forward. If PPSSPP needs binding, open Settings → Controls → Control mapping → Fast-forward and hold ▶▶. PSP speed uses PPSSPP's settings. PPSSPP resolution changes target the default Linux Flatpak PSP/SYSTEM/ppsspp.ini. The first existing file is backed up next to it as ppsspp.ini.before-visute. Balanced leaves the current PSP resolution unchanged. Core or game-specific overrides may take precedence. Actual Pi performance is unverified.

## Preview 5 • Phone touchpad and free game browser

Press P on the Pi and scan the code on a trusted local network. Once paired, tap Touchpad to move the Pi pointer. Tap to click, scroll with two fingers or use the separate left and right buttons. Gamepad switches back. The TV remains the display. Games with exclusive input can ignore the pointer. If Touchpad is absent, check the active user's uinput permissions and reconnect. A paired phone can control the local mouse. Keep the QR private, and exit the launcher to end the session.

Choose Games on the phone or press B on the Pi keyboard to browse 18 homebrew titles and demos from Homebrew Hub and the [Libretro content directory](https://buildbot.libretro.com/assets/cores/). This built-in catalog loads no advertising scripts or external web pages. The Pi downloads only the selected fixed HTTPS path, checks size and ROM headers, and imports without replacing existing files. ZIP contents are read in memory without using archive paths. There are no publisher signatures or pinned content hashes. Availability depends on upstream files. Install the corresponding emulator via setup first. Download while the Pi has internet, then play offline. No files are downloaded from the public demo.

## Preview 4 • Arcade Pro and Aurora

After pairing, tap X to open Library, B to return home, Y to favorite and A to play. Flick the stick or tap directions to browse. Use the keyboard for system settings and emulator exit. Layout offers mirrored controls, classic digital mode, a PSP / N64 layout and vibration when supported. Controls use a single pair of axes. Individual emulators may need mapping.

Library displays recently launched titles first and automatically matches local covers. Send a same-stem JPG, PNG or WebP from Games after uploading the ROM, up to 8 MiB and 8 megapixels. Example: Orbit.gba and Orbit.jpg. No external artwork service is required. If a cover is missing, VISUTE uses system art. The illustrated example games are not included.

## Play

- Use arrows and Enter in the library. Tab cycles between Home, Library, Emulators and Settings. Press H to favorite, F to filter, P to pair, I to import, W for hotspot, B for homebrew or Q to exit. Place a same-name .jpg or .png next to a ROM for its cover. The racing artwork is a stock background. Play starts the emulator, with save behavior governed by that emulator. Esc closes a QR dialog. Exit returns to the shell. Shut down with sudo poweroff.
- Choose Phone, select the Pi's LAN address if prompted and scan the code with your camera. Allow access to your local network. Keep the controller tab open. Up to four phones can join. Use the keyboard to start a game and leave the emulator (RetroArch may require Esc twice).
- For offline play after setup, choose Hotspot. This replaces the Wi-Fi connection and may share Ethernet. Scan the Wi-Fi QR first, stay connected without internet, press Esc and then choose Phone for the second QR. Choose Hotspot again to stop it. Requires NetworkManager privileges and an AP-capable radio. Use a trusted router if AP mode is unavailable.
- The paired browser uses local HTTP and WebSocket on TCP 8787. The QR fragment contains a session secret. Anyone who sees it or observes unencrypted traffic could control the pad or upload files. Only use trusted networks. Never port-forward this service. Restart the console to rotate pairing. The Linux uinput interface is powerful and is granted to the active local seat. Keep untrusted applications off the Pi.
- With internet, use Games on the phone or Free games on the Pi. Choose a game licensed for your use that has a downloadable ROM. Extract archives first. Use Games to transfer over local Wi-Fi (up to 2 GiB, 1 GiB must remain free), or Import from mounted storage. The receiver rejects duplicates and executable extensions, but cannot validate content. Use trusted sources. Games are stored in ~/Games. If a USB drive is not mounted, use a phone or mount it from the shell.
- The public demo does not connect to a Pi. To pair, use only the QR shown on the TV. If connection fails, check client isolation, phone Wi-Fi, and whether your VPN blocks local access.

| Format | Requested emulator |
| --- | --- |
| gba | mGBA |
| gb, gbc | Gambatte |
| nes | Nestopia |
| sfc, smc | bsnes Mercury |
| md, gen | Genesis Plus GX |
| z64, n64, v64 | Mupen64Plus Next |
| iso, cso, pbp | PPSSPP, ARM64 Flatpak |

Cores use distribution repositories first and the Libretro feed on ARM64. Some packages may be unavailable. PPSSPP requires a compatible Flathub build and may require Settings → Controls → Control mapping. The phone exposes a digital pad, four face buttons, shoulders, Start and Select. Preview 4 adds a variable analog stick on the same X/Y axes as the D-pad. Some games require additional controls. If RetroArch picks another pad, choose VISUTE Pad on port 1. Use a keyboard for menus.

## Troubleshooting and build

At the local shell run the following to repeat provisioning after network or package errors.

~~~sh
bash /opt/visute/setup.sh repair
~~~

If the receiver reports a permission issue, reboot and check /dev/uinput and the active local login. For a failed install inspect /var/log/apt/term.log. If the GUI cannot start, log in on another virtual console with Ctrl+Alt+F2. For GUI testing run xvfb-run -a python3 test_ui.py with Pillow, ImageTk and Tk installed. To disable automatic setup, move /etc/profile.d/visute.sh outside that directory with sudo. Restore your prior SD card for rollback.

GitHub Actions runs build.sh using an Ubuntu runner with loop-device privileges. It checks upstream SHA256, installs the launcher and profile hook into the Linux partition, checks the filesystem, compresses and tests the archive. Launch manually with Actions → Build VISUTE → Run workflow. Local builds require Bash, curl, xz, Python 3, sudo, udev, util-linux and e2fsprogs on a disposable Linux host. Run bash build.sh arm64 or bash build.sh armhf in a clean checkout. The latest upstream base changes over time. See SHA256SUMS for the exact source URL. Each image embeds the application, compares it with the matching GitHub revision during setup and installs dependencies from package repositories. It does not run a moving remote script as root.

Run python3 test_receiver.py with aiohttp installed to test the WebSocket and upload endpoints with a mock device. This does not exercise the kernel input driver, Tk display, audio, Wi-Fi, emulators or physical boot.

[Upstream Raspberry Pi OS, archives and source information](https://www.raspberrypi.com/software/operating-systems/) · [Debian package sources](https://sources.debian.org/) · [PPSSPP](https://www.ppsspp.org/). Upstream software retains its own licenses. This is an independent project.

