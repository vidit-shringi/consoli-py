# VISUTE console installation

Target Raspberry Pi OS Lite Trixie, ARM64 and one local player (UID 1000). Use Ethernet during provisioning. The public images are small first-boot installers. The 32-bit image omits ARM64-only downloads. Hardware compatibility, FPS and individual games have not been certified. Use a spare card or a verified backup.

## Existing VISUTE

From Preview 7–9, quit your game and press **4**, then **U**. On the new launcher press **U** from Home. Review the version, confirm and enter your local account password on the console if prompted. Stay online through package installation. Use **P** to reconnect the phone. On the current release U can reinstall the framework and rerun setup. No disk format or automatic deletion of personal data takes place.

The release replaces /opt/visute by an atomic directory exchange. The old launcher is kept under /opt/visute.backup-* for recovery. Home directories, game data, saves and existing custom PPSSPP settings remain. APT, Flatpak and player downloads run separately after the exchange, and are outside rollback. The updater trusts this GitHub repository and HTTPS. Checksums are not independent signatures.

If setup is interrupted, press **4**, then **A** to repair missing files. From the console shell you can also run:

~~~bash
bash /opt/visute/setup.sh repair
~~~

To restore the previous launcher, quit with Q and run:

~~~bash
sudo python3 -I /opt/visute/updater.py rollback
sudo reboot
~~~

## Build a custom image

Use the whole release framework or a trusted checkout. The Bash entry point needs games.json, gaming.py, run-game.sh and the rest of the framework. It must not be run from an untrusted writable directory as root.

Inside the ARM target chroot with an apt network and /proc mounted, from the checkout or extracted framework:

~~~bash
bash install-games.sh --image
~~~

The image stage installs packages, console files, the first-login hook, device rules and /opt/gaming helpers. It skips live hardware checks. Configure account creation and networking through Pi OS as usual. The login hook starts VISUTE on tty1, and the first user setup can enable console autologin. Select that only on a physically trusted Pi. No SSH server, kiosk lockout or default player password is added.

For pi-gen, source the helper from a 00-run.sh step after user creation. Run the build in a disposable builder with Python 3 on the host. Use the checkout from the desired release and set GITHUB_RUN_NUMBER and GITHUB_RUN_ATTEMPT to its numbers if building locally for the online update channel.

~~~bash
export VISUTE_SRC=/absolute/path/to/consoli-py
export VISUTE_PRELOAD=1
source "$VISUTE_SRC/pi-gen-stage.sh"
~~~

Preload is optional. It requests downloads as UID 1000 in the chroot for personal images. Some Flatpak operations require a live session and will be retried on first setup. Check redistribution terms before sharing preloaded software. The standard GitHub images use normal first-boot downloads.

## Modes and diagnostics

| Command from the framework directory | Purpose |
| --- | --- |
| sudo bash install-games.sh --system | Install Trixie packages and uinput rules on a live board |
| bash install-games.sh --first-boot | Run system setup if needed and configure the current player |
| bash install-games.sh --user | Download and configure missing per-user components |
| bash install-games.sh --configure | Generate player directories, launchers and configs without network |
| bash install-games.sh --verify | Report missing components and test graphics when DISPLAY is set |

Press **D** to read the graphical session report, then Esc to return. The report is saved to ~/.config/visute/verification.txt. Check ~/.config/visute/deferred.txt for failed downloads and last-port.log for port errors. Without X, GPU checks are deferred. A direct GL renderer and no software fallback are expected. The Vulkan summary is an additional diagnostic, not a performance test.

Edit games.json before building to change package lists, systems, core URLs and the PSP profile. Existing PPSSPP settings are preserved. New profiles use OpenGL at 1×. Select Vulkan only after checking the Pi driver. Set VISUTE_PSP_BACKEND=VULKAN for a fresh configuration. Use Enhanced HD for 2× or Original to return to 1×. GPU speed depends on each game and driver.

## Content and runtimes

Place files in the following directories under your home. Existing ~/Games titles remain visible. Keep multi-file discs with their tracks and descriptors. Use the system folder for ambiguous extensions such as CHD and PBP. The phone importer targets ~/Games and cannot install scripts.

| Directory | Files and runtime |
| --- | --- |
| roms/gba | .gba • mGBA |
| roms/nds | .nds • melonDS |
| roms/psx | .cue, .chd, .m3u, .pbp • SwanStation or PCSX ReARMed. Press 4 then K to opt into the standalone DuckStation AppImage if present |
| roms/dreamcast | .gdi, .cdi, .m3u, .chd • Flycast |
| roms/n64 | .n64, .v64, .z64 • Mupen64Plus-Next |
| roms/psp | .iso, .cso, .pbp • standalone PPSSPP from Flathub |
| roms/bios | Supply your own appropriate firmware. PS1 region BIOS, optional bios7.bin, bios9.bin, firmware.bin and dc/dc_boot.bin plus dc/dc_flash.bin. Standalone DuckStation uses its own BIOS settings |
| roms/ports | Local shell launchers. Only use files you trust. PortMaster's target path is linked when /roms is unused |

Distro cores take priority. Missing cores use the upstream Libretro ARM64 nightly feed. These are moving downloads with HTTPS and a basic architecture check, not reproducible pinned binaries. DuckStation uses a GitHub release digest. PortMaster is pinned by SHA-256 and the three runtime SquashFS files by upstream revision and Git blob IDs. Game packages use Luanti ContentDB or a versioned upstream archive. Network errors and unsupported packages appear in the report. Existing downloaded engines are kept on reinstallation. Third-party licenses apply.

The managed RetroArch overlay and ES XML are in ~/.config/visute. EmulationStation gets an initial ~/.emulationstation/es_systems.cfg if absent. Merge the managed file manually if you already have a customized frontend. VISUTE remains the default interface.

### Playable content and hooks

- **Mineclonia** is a free Luanti game. Select Mineclonia in Library to create a local world. Use the phone dual-stick layout with the supplied gptokeyb profile or use a keyboard and mouse. Use Luanti's Content browser if the package host is unavailable.
- **PortMaster** and gptokeyb are installed per player in ~/.local/share/PortMaster. Runtime images go in libs. Handheld-specific launch scripts, mount permissions and firmware integrations may need adaptation on Pi OS. No broad passwordless sudo or automatic privileged mounts are configured.
- **Minecraft** hooks look for an executable launch.sh in roms/ports/java-1.7.10, java-1.12.2 or bedrock-arm64. Supply a compatible launcher, account and licensed game. The wrapper exports VISUTE_EDITION and VISUTE_RUNTIME_DIR. It does not bypass sign-in or install proprietary assets.
- **Classic GTA III and Vice City** require trusted compatible ARM64 re3 or reVC executables and original game folders in roms/ports/gta3 and roms/ports/gtavc respectively. Keep data, models, audio and other files together. Use C to import either game. No commercial game is supplied. A Windows installer is insufficient.
- **PSP** runs PSP editions such as Liberty City Stories, Vice City Stories and Brian Lara 2007 Pressure Play. Cricket 07 for PC/PS2 is not a PSP game. No GTA VI runtime is available for this Pi.


## Classic GTA setup

**reVC** is an engine executable that runs the original Vice City data. **re3** plays the corresponding role for GTA III. Neither is a mission or an emulator core. You must supply your own original game data. The framework includes no GTA game or engine binaries.

On **ARM64**, press **C**, select a title with the arrows and press **A**. Select a separate source folder containing your classic files. After confirmation, VISUTE downloads the third-party binary and support archives from [Jai-JAP/RPi-GTA-re](https://github.com/Jai-JAP/RPi-GTA-re/tree/2aed01f80121b45e4521288d86d857a2707174a9), checks their pinned Git blob IDs and ARM executable header, then stages a copy under ~/roms/ports. Only continue if you trust the publisher. These checks do not certify that a binary is safe or compatible. The staged copy uses lowercase paths for assets. Name collisions stop installation and your original directory stays unchanged. Existing installations are not overwritten. Press Enter after installation to launch.

For your own engine or a 32-bit OS, use manual installation.

1. Connect your drive and press **C**. Switch titles with **←** or **→**.
2. Press **Enter**. Pick the extracted classic game directory, one level above data and models. Keep audio, text, animations, engine support files and other game files together.
3. If the engine is missing, select your compatible Linux ARM executable in the second dialog. Use a trusted build matching the OS bitness. Windows EXEs, archives, the Definitive Edition and PSP games cannot serve as this engine.
4. Confirm the local copy. Leave at least 1 GiB free. Press Enter again to launch.

| Game | Required markers | Engine | New installation |
| --- | --- | --- | --- |
| GTA III | data/gta3.dat and models/gta3.img | re3 | ~/roms/ports/gta3 |
| Vice City | data/gta_vc.dat and models/gta3.img | reVC | ~/roms/ports/gtavc |

The importer checks markers and ARM ELF headers. It cannot verify the source of the binary, all game data or every engine-specific library. If the destination already contains game data, select that same directory to attach a missing engine. Back up incomplete folders before moving them aside. Old ~/Games/ViceCity installations are recognized. Missing asset paths appear on the setup screen. Check **D** and ~/.config/visute/last-port.log for additional details. A missing shared library requires a matching distribution package or compatible engine build. Avoid renaming unrelated libraries to satisfy a version check.

For PSP editions, use **5 → GTA • PSP**. The default PPSSPP profile uses OpenGL at 1× on fresh setups. On Player 1's phone, choose PixelBoost → Enhanced HD for 2× internal resolution, then launch again. Try Original for 1× if performance falls. No specific frame rate is guaranteed.

## GBA

The GBA selection requests mGBA and the VBA-M libretro core on ARM64. Press **3 → J** to toggle the launcher preference. If the extra core is unavailable, mGBA stays usable.

## Red Blood

Open **E** on Home or select **5 → Red Blood**. Use a trusted direct HTTPS link to a file you have permission to download. Paste it in the field, choose Install, check the host and filename and confirm. For a mounted drive choose Local file / ZIP / Torrent. Wait for the installation message. **Esc → L** opens the Library. Use **B** on Home for free homebrew downloads.

- Supported files include GBA, GB, GBC, NES and PSP ISO, CSO or PBP. Simple ZIP archives may contain one supported game plus optional text or images. Archive comments, encrypted files, nested archives, linked paths and executable installers are unsupported. A compressed game needs room for the archive and extracted file during installation.
- Maximum transfer size is 2 GiB with a 1 GiB storage reserve. Smaller cartridge formats have lower limits. Existing files are never replaced. Imported games are placed in ~/Games. The checks cover format markers and size only. They cannot verify trust, compatibility or ownership. Games are never launched automatically.
- Use the direct link including its filename extension. Only Internet Archive downloads permit redirects, and only to HTTPS on archive.org or its subdomains. Login pages, peer-only torrents, magnet links and Windows installers do not work. A Windows Vice City executable cannot be converted into a PSP game by renaming or zipping it. For a PSP title use your own [PSP dump](https://www.ppsspp.org/docs/getting-started/dumping-games/) of Vice City Stories or Liberty City Stories. For classic Vice City use **C** with original game assets and a compatible reVC engine.
- Red Blood is a text reader and game downloader. It does not run page scripts, fetch ads from embedded resources, store cookies or keep a browser history. Reference sites are read only. A game listing does not establish redistribution rights. Servers still receive request details including your IP. DNS and operating system logs are outside the browser.
- Press Esc to cancel an active transfer. A pending network read may need to time out first. Press Esc again to close.

### Archive metadata and local installation

For content you have permission to download, open **E → Local file / ZIP / Torrent**, choose a local .torrent file, and check the filename and size before confirming. The Pi reads the small metadata file and requests one supported game or ZIP over HTTPS. No torrent client is needed. The console does not contact trackers, connect to peers or seed files. The file must describe a multi-file Internet Archive item with an HTTPS web seed and exactly one supported game or ZIP. The metadata stays on the Pi.

The archive server may refuse a download or require a login. The transfer checks the size against the metadata and applies normal file checks. It does not verify torrent piece hashes or prove authenticity. A matching archive name alone does not establish its contents. Allow about 5 GiB free for a 1.8 GB ZIP with a PSP disc image. If the download fails, use a local copy of your own PSP game.

A PC is optional for file transfer. On a trusted private network, press **P** and open the complete QR link in a browser, including its private fragment. Up to four controllers can connect. Use Games → Import your own ROM or cover for an unpacked supported game up to 2 GiB. The connection uses local HTTP. Do not share the QR link. Use Red Blood on the Pi for ZIP and torrent files.
