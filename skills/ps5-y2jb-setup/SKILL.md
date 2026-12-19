---
name: ps5-y2jb-setup
description: Install, repair, or verify a Y2JB Autoloader setup on a jailbroken PS5 on firmware 13.60 using Payload Manager over the LAN. Covers staging and checksum-verifying payloads, Web File Manager, kstuff-ng, Kraken Mount, PS5Upload, Syslang, WebKit Autoloader, installing the matching Sony YouTube PKG, writing download0.dat, YT-Blocker, boot autoload, and verification. Use when the user supplies a PS5 Payload Manager address or asks to install these PS5 plugins or fix a missing YouTube/Y2JB launch.
---

# PS5 13.60 · Y2JB + Payload Manager

## Scope and prerequisites

The tested baseline is **PS5 firmware 13.60**, already jailbroken, with an ELF loader
and **Payload Manager** reachable at `http://<PS5_IP>:8084`. Usually it is started by
**WebKit Autoloader** at the home screen. If no exploit / Payload Manager is available,
stop: this skill only handles the already-jailbroken path, not the destructive
non-jailbroken "restore a backup" route from Gezine's README.

Use only on the user's own console on a trusted LAN. Ask before rebooting the console
or changing persistent autoload. Never download and execute an artifact whose SHA-256
has not been checked against a pinned release manifest.

## Ground rules

- Do **not** use Gezine's restore-backup first-install route as a shortcut. It factory
  resets the console and erases user data.
- Do not enable **PS4Mount** in autoload by default. Its README warns that Rest Mode
  while it is running can corrupt the system; it has also reported database corruption.
  It is stage-only unless the user accepts the warning, disables automatic Rest Mode,
  and backs up saves.
- `YT-Blocker`, Syslang, WebKit installer, and the Y2JB installer are one-shot actions,
  not boot autoload entries.
- The PS5 may have no working DNS. If `/repository_payloads` shows `error=true` and
  `Could not resolve hostname`, download on the workstation and upload locally.
- Always read the current state first. Never infer success from a started request.
- If Y2JB worked before a network change and then failed, restore a known-good network
  first. In the recorded incident, switching from wired Ethernet to a misconfigured
  Wi-Fi while online made Y2JB error and led to a chain of missing-app / reinstall
  problems. Do not start by reinstalling payloads.

## 1. Read state first

```sh
PS5_IP=<PS5_IP>; PM=http://$PS5_IP:8084; WFM=http://$PS5_IP:8888
H='X-PLDMGR-Request: 1'
curl -sS -H "$H" "$PM/version"
curl -sS -H "$H" "$PM/get_config"
curl -sS -H "$H" "$PM/list_payloads"
curl -sS -H "$H" "$PM/processes_list"
curl -sS -H "$H" "$PM/autoload_status"
curl -sS "$PM/api/v1/info"   # 404 on old 0.6.3; works on 0.6.6
```

Confirm firmware 13.60 from Kraken Mount's `kraken.log` or ShadowMount's `debug.log`
(for example `firmware 13.60`). If the firmware is not 13.60, stop: the YouTube PKG,
hashes and version below are specifically pinned for 13.60.

`/list_payloads` items have a stable `slot` (for example `local/kstuff`) and a `filename`.
Prefer slot names in autoload.

## 2. Get local upload capability

Payload Manager's Upload accepts only `.elf`/`.bin`; it cannot place `.dat`, `.pkg`,
or app databases.

1. Download and verify the current release assets on the workstation. The repository's
   `tools/fetch_release_assets.py` and `ps5-payloads/manifest.json` show what was used
   in the tested run.
2. Upload `web-file-mgr-v1.17.elf` through
   `POST $PM/manage:upload?filename=web-file-mgr-v1.17.elf&mode=new` with the binary
   body and `X-PLDMGR-Request: 1`.
3. Launch its returned slot with
   `curl -sS -X POST -H "$H" "$PM/loadpayload:local/web-file-mgr"`
   (or on 0.6.6 `POST /api/v1/launch?slot=local/web-file-mgr`).
4. Verify TCP 8888 responds. Using WFM's API, create `/data/wfm` and upload
   `wfm-7zip-helper.elf` to `/data/wfm/wfm-7zip-helper.elf`.

For WFM uploads, use the two-stage `/api/upload/prepare` → `/api/upload-file` →
`/api/upload/finish` protocol; the helper
[`tools/wfm_client.py`](../../tools/wfm_client.py) implements it. Set
`wfm.BASE` to `http://<PS5_IP>:8888` or use `WFM_BASE`.

## 3. Install and launch the normal payloads

Upload the verified ELF files via `manage:upload`. Launch in this order:

1. **kstuff-ng** — one kstuff variant only. Verify a `kstuff.elf` process appears.
2. **Kraken Mount** — verify TCP 8097 and a line like `kstuff probe: answered` in
   `/data/krakenmount/kraken.log`.
3. **PS5Upload** — verify TCP 9120 and `ps5upload.elf` in `processes_list`. Its
   companion desktop app is needed for full use; the macOS DMG was downloaded but not
   installed in the tested run.
4. **Web File Manager** — verify TCP 8888 and `web-file-mgr.elf`.
5. **Syslang** — use the target language ELF. For Simplified Chinese:
   `syslang-zh-Hans-v0.3.elf`. Check `app.db` localized titles if available.

Upload **ps4mount.elf** and **YT-Blocker** but do not launch or autoload them until
their step below. Do not launch the installers for WebKit/Y2JB as boot entries.

`:8084` is PM, `:8888` WFM, `:8097` Kraken, `:9120` PS5Upload. Port `:9021` is normally
loopback-only on the console, so a failed `nc` from the workstation is not a failure.

## 4. Update WebKit Autoloader (if present and older)

Upload and launch `webkit-autoloader-installer_v0.9.0.elf` via PM. Check
`/user/app/WKAL00001/sce_sys/param.json` (visible through WFM) for
`WebKit Autoloader v0.9.0`. Reboot to make the new entrypoint/cached page effective.
After reboot, open **WebKit Autoloader** again; PM may now be 0.6.6.

Restarting kills all console payloads. After reboot a vulnerable app must be launched
again (WebKit Autoloader now; YouTube after Y2JB is installed).

## 5. If YouTube is missing, install the matching Sony PKG

Having `/user/download/PPSA01650/download0.dat` is **not** enough: an installed
YouTube app must exist. Check `/user/app/PPSA01650`, `/user/appmeta/PPSA01650`, and
the `PPSA01650` row in `/system_data/priv/mms/app.db`.

For **13.60**, use USA **PPSA01650 v01.000.030**. The pinned URLs and hashes are in
[references/youtube-1.000.030.json](references/youtube-1.000.030.json). Do not use
`v01.009.253` automatically on 13.60: v1.3.0 of jamesst20's installer notes that its
new onboarding can stop on the Welcome screen and skip the cached Y2JB splash.

1. Download both Sony parts; verify each against its pinned SHA-256. The base URL
   uses HTTP (hostname/cert mismatch); SC needs certificate validation relaxed.
   The pinned hash is the trust anchor.
2. Concatenate in order: `cat base.pkg sc.pkg > YouTube-PPSA01650-v01.000.030.pkg`.
   Assert size `101515264` and SHA-256
   `eaf0ba5c1063586ccbf76a5b7fbdfeaed45991176460baad87222ab6bf06bb80`.
3. Upload it via WFM to `/data/y2jb-installer/`, then
   `POST $WFM/api/install-pkg` with form `paths=/data/y2jb-installer/<file>.pkg`.
   Poll `/api/tasks` for `op=pkg_install, state=done`.
4. A task `done` means the install call was accepted. Still verify `/user/app/PPSA01650/`,
   `/user/appmeta/PPSA01650/param.json`, and the `app.db` row with
   `CONTENT_VERSION = 01.000.030`. Do this before proceeding.

Do not try the standalone `dakotadawolfe/Y2JB-installer` ELF in this environment: in
the tested 13.60 run it entered memory as `payload.elf` but created no
`/data/y2jb-installer`, installed nothing, and even resisted process termination until
reboot. The manual Sony-PKG method above was the successful path.

## 6. Place the Y2JB image and block updates

1. Upload the clean **itsPLK Y2JB Autoloader v1.2.0** `download0.dat` to
   `/user/download/PPSA01650/download0.dat` via WFM. Verify size 336789504 and SHA-256
   `1df344ca45c24b7116cb11f6fe7328e974e898667395c1008edf03dcd2557ba2`.
   Make sure YouTube is not running and `/mnt/sandbox/PPSA01650_000` does not exist.
2. Before running YT-Blocker, download and save:
   - `/system_data/priv/mms/app.db`
   - `/system_data/priv/mms/appinfo.db`
   - `/user/appmeta/PPSA01650/param.json`
   - `/system_data/priv/appmeta/PPSA01650/param.json`
3. Launch `local/yt-blocker` (v1.0.2). Read back the databases and verify:
   - `app.db.AppInfoJson.CONTENT_VERSION` and `appinfo.db.CONTENT_VERSION` are
     `99.999.999`
   - `VERSION_FILE_URI` is `http://127.0.0.2` in both databases and both param files
4. Do not let YouTube go online to update. The Y2JB release can be updated later with
   `y2jb_update.zip`, but replace `download0.dat` cleanly if a YouTube update overwrites
   it.

The first successful Y2JB launch rewrites some YouTube runtime data into
`download0.dat`; its hash is no longer the release hash but the image still contains
`v1.2.0-b8ac3b3` and `autoloader_version` markers. Do not mistake that for a missing
payload; if Y2JB stops working, copy the clean release image again.

## 7. Persist the boot chain

Write `AUTOLOAD_LIST` and `AUTOLOAD_ENABLED` via `POST $PM/set_config`; it takes effect
on the next Payload Manager start.

```sh
curl -sS -X POST -H "$H" -H 'Content-Type: application/json' \
  --data '{"AUTOLOAD_ENABLED":true,"AUTOLOAD_LIST":"local/kstuff,!2500,local/kraken-mount,!1500,local/ps5upload,!1000,local/web-file-mgr,!1500,local/syslang-zh-hans"}' \
  http://$PS5_IP:8084/set_config
```

`!N` is a delay in milliseconds. Prefer slot keys. Do not combine multiple kstuff
variants. Wake timing/browser flags belong to the user's setup; only change what is
needed. Enabling autoload does not start it immediately.

## 8. Reboot and verify

Ask the user to **fully restart** (not Rest Mode), then launch **YouTube** from the home
screen. Wait 20–30 s. On a successful Y2JB run:

- `GET $PM/version` responds `0.6.6` (or expected)
- `GET $PM/autoload_status` gives `state=done`, `total=5`, `successful=5`, `failed=0`,
  `outcomes=sssss`
- `kstuff.elf`, `kraken-mount.elf`, `ps5upload.elf`, `web-file-mgr.elf` are in
  `processes_list`; ports 8084/8888/8097/9120 are reachable
- `app.db` still has YouTube `CONTENT_VERSION=99.999.999`; Syslang result remains
- The next boot is triggered by launching YouTube again (or WebKit Autoloader as an
  alternative entrypoint).

If a payload fails: capture `autoload_status.outcomes`, `processes_list`, PM `/log`,
and the payload's own log before changing anything. Do not blindly rerun an installer.

## Optional: GTA6 (PPSA38500) on 13.60

The FPKG capability is already in kstuff-ng; do not look for a separate
"FPKG" plugin. The verified 13.60 configuration was kstuff-ng v1.05 with
Kraken Mount v0.5.1 running. Use the correct package order:

1. PS5 Package Installer: 221 GB base
   `Grand Theft Auto VI [PPSA38500] [v01.002].pkg`
2. `Grand Theft Auto VI [PPSA38500] [v01.002]_onix_patched.pkg`
   (788876452 bytes, the ~752 MB repair patch)
3. DLC packages last (optional for starting the game)

Do **not** install `[Grand Theft Auto VI]-[PPSA38500].pkg` (80685579 bytes) after
the base on 13.60: it is the 9.xx downgrade, has the same base content version, and
replaces the 220 GB record with the small package. The symptom is
`/user/app/PPSA38500/app.pkg` dropping from 220640968704 to 80543744 bytes and
`#_size` becoming ~713 MB. If that happened, delete the WHOLE title and redo base
→ onix_patched → DLC.

If the install is correct but Kraken has a stale GTA6 cache (`cache stale` or
`copy ... /user/app/PPSA38500/sce_sys: No such file or directory` after a botched
install), first make sure no `eboot.bin` is running, then stop Kraken gracefully
with `POST :8097/api/quit` body `shutdown`, delete ONLY
`/data/krakenmount/caches/PPSA38500` through WFM, relaunch `local/kraken-mount`
via PM, and wait for `kstuff probe: answered` / `cache built` in `kraken.log`.
Do not delete `/user/app/PPSA38500` or the game PKG as part of cache cleanup.

See [docs/GTA6-13.60.md](../../docs/GTA6-13.60.md) for the recorded verification
and the community reports (including kstuff-ng issue #56 / GTA6 01.002.002). The
locked file roles and sizes are in
[references/gta6-13.60-files.json](references/gta6-13.60-files.json).

## Handy references

- [Full walkthrough](../../docs/FULL-WALKTHROUGH.md)
- [GTA6 13.60 notes](../../docs/GTA6-13.60.md)
- [API notes](../../docs/API-NOTES.md)
- [13.60 YouTube metadata](references/youtube-1.000.030.json)
- [Release manifest](../../ps5-payloads/manifest.json)
- [WFM helper client](../../tools/wfm_client.py)
