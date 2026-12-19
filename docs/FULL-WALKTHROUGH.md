# 全流程：PS5 13.60 · Payload Manager → Y2JB

这是一份“当时实际发生了什么”的记录，同时也是可重复执行的流程说明。
环境是 **PS5 固件 13.60**，已经可以通过已有的 WebKit Autoloader 进入一个运行中的
Payload Manager。新机的非越狱路线（恢复备份、首次主机）不在这里展开。

## 事件最初诱因（机主复盘）

下面先区分“最初触发”和“后来处理中产生的次生问题”：

- **最初诱因**：机主回忆，主机当时处于联网模式，从有线连接切换到无线网络，但
  Wi‑Fi 没有设置好，随即 **Y2JB 报错**。后续才出现 YouTube 状态不完整、需要重装
  YouTube，以及后面的插件重装、缓存异常等问题。
- 这部分是机主事后补充的现场复盘，本次没有保留切换当时的原始报错截图或日志；
  文中其余 payload 版本、文件大小和命令结果来自主机接口的实测。
- **次生问题**：把 80 MB 的 9.xx 降级包误当 13.60 补丁安装，导致 220 GB 本体记录
  被覆盖；后经整款删除、按“本体 → 752 MB `onix_patched` → DLC”重装，并清掉
  GTA6 的旧 Kraken 缓存后才恢复。

因此，如果再遇到“先前好用、切换网络后 Y2JB 突然报错”，应先恢复 Y2JB 的正常
网络环境，再处理应用/插件；不要在未确认网络状态时连续重装 payload。按 Y2JB
说明，稳定使用时也应采用其建议的离线 DNS 配置。

## 起点

打开 `http://<PS5_IP>:8084/` 后确认：

- 页面是 **Payload Manager**，当时版本 `0.6.3`
- `GET /get_config`：
  - `AUTOLOAD_ENABLED=false`
  - `AUTO_BROWSER_OPEN=true`，`AUTOLOAD_DELAY=5`
- `GET /list_payloads`：一个插件都没有
- `GET /sources_list`：只有 Official Repository
- `GET /repository_payloads`：`error=true`，空列表
- PM 日志反复出现：
  `Verified download failed: ... (Could not resolve hostname)`

结论：**PS5 没有可用 DNS / 外网，不能依赖 PM 的在线仓库**。需要在电脑端下载，
SHA-256 校验后再上传到主机。

固件 13.60 可从 Kraken Mount 的日志或 ShadowMount 日志确认：

```text
register: firmware 13.60 (0x13600007)
```

还确认了旧 WebKit Autoloader 是 `v0.6.2`，而 `PPSA01650`（YouTube）在
`/user/app`、`/user/appmeta` 和 `app.db` 中都没有记录；`/user/download/PPSA01650/`
只有一个较早放入的 Y2JB v1.2.0 `download0.dat`。**只有 `download0.dat` 不等于
已经安装 Y2JB。**

## 1. 下载并校验发布文件

`tools/fetch_release_assets.py` 从各项目的 GitHub Releases 下载指定版本，
用 GitHub API 返回的 `digest`（`sha256:...`）核对每个文件，并写出
`ps5-payloads/manifest.json`。

本次关键版本：

| 项目 | 版本 / 文件 |
| --- | --- |
| Y2JB Autoloader | v1.2.0 · `download0.dat`、`y2jb_update.zip` |
| WebKit Autoloader | v0.9.0 · installer ELF |
| kstuff-ng | v1.05 · `kstuff.elf` |
| Kraken Mount | v0.5.1 · `kraken-mount.elf` |
| PS4Mount | v0.8.0 · `ps4mount.elf` |
| Syslang | v0.3 · `syslang-zh-Hans-v0.3.elf`（另存了 zh-Hant） |
| PS5Upload | v13.1.44 · `ps5upload-13.1.44.elf`、macOS arm64 DMG |
| Web File Manager | v1.17 · `web-file-mgr-v1.17.elf`、`wfm-7zip-helper.elf` |
| YT-Blocker | v1.0.2 · `YT-Blocker_v1.0.2.elf` |

**任何文件上传前先验证哈希。** 不要把“下载成功”当成“文件正确”。

## 2. 先装 Web File Manager，拿到文件上传能力

Payload Manager 的 Upload 只接受 `.elf` / `.bin`，不能上传 `.dat`、`.pkg`。
另外，当前系统没有 YouTube，单把 Y2JB 的 `download0.dat` 放到目录里不会触发任何东西。

1. 用 PM 的 `POST /manage:upload?filename=...&mode=new` 上传
   `web-file-mgr-v1.17.elf`，请求体是二进制，`Content-Type: application/octet-stream`，
   同时带 `X-PLDMGR-Request: 1`。
2. 用 `POST /loadpayload:local/web-file-mgr` 启动它。它开始监听 **TCP 8888**。
3. 用 WFM 建立 `/data/wfm` 并把 `wfm-7zip-helper.elf` 放进
   `/data/wfm/wfm-7zip-helper.elf`。这是压缩包解压 helper，按 WFM README 的约定放置。

WFM 的上传不是简单的 multipart：它先
`POST /api/upload/prepare` 拿 `task_id`，然后向 `/api/upload-file` 发送文件并带
`X-WFM-Task-ID`、`X-WFM-Index`、`X-WFM-Path`、`X-WFM-Rel`、`X-WFM-Size` 等头，
最后 `POST /api/upload/finish?task_id=...`。`tools/wfm_client.py` 已封装这套流程。

## 3. 上传并启动常规插件

通过 PM 依次上传：

```text
kstuff.elf
kraken-mount.elf
ps4mount.elf
ps5upload-13.1.44.elf
syslang-zh-Hans-v0.3.elf
syslang-zh-Hant-v0.3.elf
YT-Blocker_v1.0.2.elf
webkit-autoloader-installer_v0.9.0.elf
```

旧版 PM 用 `POST /loadpayload:<slot>` 启动；0.6.6 之后可以用
`POST /api/v1/launch?slot=...`。`/loadpayload:` 返回 `OK` 只表示 ELF 已经发给
elfldr，不表示 payload 的业务逻辑成功；需要看进程、端口、日志和目标状态。

实际启动顺序：

1. **kstuff-ng v1.05** — 为 FPKG / FSELF 打补丁。启动后进程列表出现
   `kstuff.elf`；Kraken 日志的 `kstuff probe: answered` 是后来的可用性确认。
2. **Kraken Mount v0.5.1** — 启动后监听 TCP 8097；扫描 `/data/homebrew` 中的图像，
   日志显示挂了 `PPSA03210` 的 exFAT 和 `PPSA99177` 的 ffpkg，并注册自己的主屏幕入口。
   它日志还会报 GitHub 更新失败，这是 DNS 问题，不影响本地挂载。
3. **PS5Upload v13.1.44** — 启动后监听 TCP 9120，并自动创建
   `PS5Upload Minion` 主屏幕入口。完整使用还需要电脑端 PS5Upload 客户端；
   本次只下载了 macOS arm64 DMG，没有安装到 `/Applications`。
4. **Web File Manager v1.17** — TCP 8888，WFM 还有自己的 `/api/list`、`/api/upload*`、
   `/api/install-pkg` 等接口。
5. **Syslang zh-Hans v0.3** — 运行后系统语言切到简体中文。验证方式是读回
   `app.db`，之前日文的 `すべてのアプリ` 变成了 `所有应用程序`。
6. **PS4Mount v0.8.0** — 只上传并保留，**没有启动、没有加入 autoload**：
   它的 README 明确警告：
   - 在它运行时进入 Rest Mode 可能损坏系统软件，严重时要重装并清数据；
   - 部分主机可能提示数据库损坏；
   - 使用前应关闭自动 Rest Mode，并把存档备份到 USB。
7. **YT-Blocker** 与 **WebKit installer** 都是一次性工具，没有放进开机 autoload。

## 4. 更新 WebKit Autoloader 并重启

用 PM 运行 `webkit-autoloader-installer_v0.9.0.elf`。它会重建主屏幕的 WebKit
Autoloader 应用并缓存页面。验证 `/user/app/WKAL00001/sce_sys/param.json`
里的 titleName 从 `WebKit Autoloader v0.6.2` 变成 `v0.9.0`。

随后重启。重启后打开 **WebKit Autoloader** 进入新壳；这次重启后 PM 已经从
0.6.3 变成 **0.6.6**，并且出现新的 `/api/v1/info`。

## 5. 安装 YouTube 与 Y2JB

### 5.1 为什么不能只上传 `download0.dat`

Gezine 的原始 [Y2JB README](https://github.com/Gezine/Y2JB) 对“已越狱 PS5”的要求是：

1. 安装对应固件版本的 YouTube PKG；
2. 把 `download0.dat` 放到 `/user/download/PPSA01650/`。

非越狱的 Y2JB 路线是还原预置系统备份；**它会恢复出厂设定、清空主机数据**，
这里没有采用。

本机一开始没有已安装的 YouTube 记录，也没有 `/user/app/PPSA01650`，所以
先把 Y2JB 的 `download0.dat` 上传进去没有任何作用。

### 5.2 13.60 选哪个 YouTube 版本

本次选择 **美国区 `PPSA01650`，版本 `v01.000.030`**。

- 13.60 支持 `v01.000.030`（最低要求 12.20）。
- `v01.009.253` 也是 Y2JB 支持的 Cobalt 版本，但上游
  [jamesst20/ps5-y2jb-installer](https://github.com/jamesst20/ps5-y2jb-installer)
  v1.3.0 的修复说明指出：在部分 13.40+ 主机上，它的新 onboarding 会直接停在
  Welcome 画面，跳过缓存 Y2JB splash，导致漏洞链不触发。
- 所以自动安装器在 12.60–13.60 使用 `v01.000.030`。本次以此为锁定版本。

索尼 PKG 的 URL、大小、SHA-256 与拼合后的 SHA-256 已锁定在
[skills/ps5-y2jb-setup/references/youtube-1.000.030.json](../skills/ps5-y2jb-setup/references/youtube-1.000.030.json)。
它来自上游 `pkgs/youtube.json`，其中 base 与 SC 两个部分都是索尼 CDN 的原始文件。

### 5.3 下载、校验、拼合

用锁定元数据里的两个 URL：

- base：`75,825,152` 字节，SHA-256
  `1bc7d74203db68011a267b81422394ff02218e389c35b979ae22690ab38bd3a0`
- SC（USA）：`25,690,112` 字节，SHA-256
  `65b9b067baae372ff4c043807382bd24824d43055fde03fe7ce6147b5c8deea0`

base 主机的证书 CN 与域名不一致，因此上游使用 HTTP 访问这一主机的 base；
SC 主机需要忽略证书校验。**真正信任锚点是已锁定的 SHA-256，而不是 TLS 状态。**
两个文件分别校验通过后，直接按顺序拼合：

```sh
cat base.pkg sc.pkg > YouTube-PPSA01650-v01.000.030.pkg
shasum -a 256 YouTube-PPSA01650-v01.000.030.pkg
# eaf0ba5c1063586ccbf76a5b7fbdfeaed45991176460baad87222ab6bf06bb80
```

大小是 `101,515,264` 字节。该哈希与独立 Y2JB 安装器
`dakotadawolfe/Y2JB-installer` v2.0.0 的 manifest 中的 `assets.package.sha256`
一致，说明拼合结果与社区使用的包相同。

### 5.4 用 WFM 安装 PKG

1. 通过 WFM 把拼合后的 `.pkg` 上传到 `/data/y2jb-installer/`。
2. `POST /api/install-pkg`，表单 `paths=/data/y2jb-installer/YouTube-PPSA01650-v01.000.030.pkg`。
3. 轮询 `GET /api/tasks`，看到 `op=pkg_install, state=done`。
4. 不要只看 task 状态，还要确认：
   - `/user/app/PPSA01650/app.pkg` 存在，大小 101515264
   - `/user/appmeta/PPSA01650/param.json` 存在
   - 读回 `app.db`：`PPSA01650 / YouTube`，
     `AppInfoJson.CONTENT_VERSION = "01.000.030"`

本次安装成功；装完后 `/user/download/PPSA01650/download0.dat` 仍保留着原来的
Y2JB v1.2.0 文件。随后重新计算 SHA-256，确认为
`1df344ca45c24b7116cb11f6fe7328e974e898667395c1008edf03dcd2557ba2`
（与 v1.2.0 release 一致）。

### 5.5 运行 YT-Blocker 前先备份

**不要跳过备份，也不要在 YouTube 正在运行时改数据库。**
此时先确认 `/mnt/sandbox/PPSA01650_000` 不存在，说明 YouTube 没有在运行。
然后通过 WFM 下载并保存：

```text
/system_data/priv/mms/app.db
/system_data/priv/mms/appinfo.db
/user/appmeta/PPSA01650/param.json
/system_data/priv/appmeta/PPSA01650/param.json
```

本地备份在 `ps5-payloads/backups/before-yt-blocker-youtube-installed/`，
**不提交到 Git**。之后运行已安装的 `local/yt-blocker`（v1.0.2）。
验证要读回数据库，不能只看“已启动”：

- `app.db` 的 `AppInfoJson.CONTENT_VERSION` → `99.999.999`
- `app.db` 的 `AppInfoJson.VERSION_FILE_URI` → `http://127.0.0.2`
- `appinfo.db` 的 `CONTENT_VERSION` → `99.999.999`
- `appinfo.db` 的 `VERSION_FILE_URI` → `http://127.0.0.2`
- 两个 `param.json` 中同样存在这两个修改

原始的 `appinfo_editor.py` 也能阻止更新；这次使用 YT-Blocker，不要同时再跑另一个
改库工具。

## 6. 写入 autoload

Payload Manager 的配置保存在 `/data/pldmgr/pldmgr_config.txt`。通过
`POST /set_config`（JSON，带 `X-PLDMGR-Request: 1`）写入：

```json
{
  "AUTOLOAD_ENABLED": true,
  "AUTOLOAD_LIST": "local/kstuff,!2500,local/kraken-mount,!1500,local/ps5upload,!1000,local/web-file-mgr,!1500,local/syslang-zh-hans"
}
```

格式要点：

- 逗号分隔；每一项优先用稳定的 `slot` 名（`local/...`），不要依赖易变的文件名
- `!<毫秒>` 是延迟项；这里给 kstuff 2.5 秒、Kraken 1.5 秒、PS5Upload 1 秒、WFM 1.5 秒
- `AUTO_BROWSER_OPEN=true` 时，PM 启动会开浏览器到 127.0.0.1:8084；
  autoload 等待前端连接后才开始 5 秒倒计时
- 打开 `AUTOLOAD_ENABLED` 不会立刻在当前进程内跑；下一次 **Payload Manager
  启动** 才执行（重启后由 Y2JB 或 WebKit Autoloader 再启动 PM）
- PM 自带“只允许一个 kstuff”的冲突提示；不要把 kstuff-lite 与 kstuff-ng 同时加

启用后通过 `GET /get_config` 和配置文件确认，重启后再用
`GET /autoload_status` 看 `outcomes`：

```text
state=done, total=5, done=5, successful=5, failed=0, outcomes=sssss
```

## 7. 什么导致了第一次 Y2JB 尝试失败

在手动安装 Sony PKG 之前，曾尝试过
[dakotadawolfe/Y2JB-installer v2.0.0](https://github.com/dakotadawolfe/Y2JB-installer)
的单文件 `Y2JB-installer.elf`：

- 文件大小 106,760,368 bytes，SHA-256 校验通过
- `POST /loadpayload:local/y2jb-installer` 返回 OK，PM 日志显示
  `Loader transfer complete (106760368 bytes sent)`
- 进程列表出现 `payload.elf`，内存约 104.6 MiB
- 轮询 7 分钟：`/data/y2jb-installer` 始终 404、`/user/app/PPSA01650` 未出现
- `POST /process_kill?pid=...` 返回 `{"ok":true,"message":"Killed"}` 但进程没有退出
- 重启后进程被清掉，没有留下安装文件

该安装器 release 自述 `console_tested: false`。所以在当前主机上**不要重复运行
这个 ELF**。它已经从 PM 的 payload 存储里删除，但本地 `ps5-payloads/y2jb-installer/`
仍保留用于审计。

后来改为直接走 Sony PKG 的手动流程，成功安装。在这台 13.60 上，优先使用手动流程。

## 8. 最终重启与验证

在 YouTube 安装和 YT-Blocker 完成后再次重启。重启后直接启动 **YouTube**：

1. YouTube 先运行缓存的 Y2JB splash / exploit 链；
2. Y2JB 启动 Payload Manager v0.6.6；
3. PM 读 autoload 配置，按顺序拉起 5 项；
4. 之后 8084、8888、8097、9120 均可访问，`autoload_status` 为 `done` 且 `sssss`。

第一次成功启动后，`download0.dat` 的 mtime 和哈希会变化（YouTube 会写运行数据）。
本次变成：

- 大小仍为 `336,789,504` 字节
- SHA-256：`d51d2c3f9bb88de097f267b7b87d9604891f37016bd7e96cd834de868f9d4cbc`
- 镜像内仍有 `v1.2.0-b8ac3b3`、`autoloader_version`、
  `ps5-unified-autoloader.elf`、`elfldr-ps5-v0.28-8e1af35.elf` 等 Y2JB 标记

因此**不要拿启动前的 release 哈希继续判断它是否坏了**。如果以后 YouTube 更新或
其他原因让它失效，把 v1.2.0 release 的干净 `download0.dat` 重新覆盖回
`/user/download/PPSA01650/` 即可。

## 9. 日常使用

- 每次重启后，打开主屏幕 **YouTube** → 等 Y2JB 跑完 → 自动恢复全部插件。
- 也可在重启后打开更新过的 **WebKit Autoloader**，它同样会启动 PM；二者任选其一。
- **不要让 YouTube 联网更新**；本次已经写入 `99.999.999` 并用 DNS 阻断作为防护。
- 主机 DNS 解析目前不可用（PM 的在线仓库更新失败），所以更新要按本文的电脑端下载、
  校验、上传流程。
- **不要在 PS4Mount 运行时进入 Rest Mode**，也不要在启用它之前忽略其 README。
- PS5Upload 需要电脑端客户端才能发挥完整功能，本次的 Mac 客户端 DMG 未安装。

## 安全与已知风险

- 本流程运行内核补丁、改动应用数据库，只有在自己的主机上使用。
- 修改 `app.db` / `appinfo.db` 前保留原始文件；文件在 `ps5-payloads/backups/`，
  不能带到别的固件或版本直接使用。
- 不要使用“恢复出厂备份”的 Y2JB 非越狱方案来绕过首次安装——它清空主机数据。
- 不要发布本地备份里的 app.db；其中可能有主机用户数据。`.gitignore` 已排除。
- PS4Mount 的 Rest Mode 数据库损坏、存档丢失风险仍适用。
- 任何 release 更新都可能改行为；重新执行前重新看 README 和 changelog。

## 相关文件

- [INSTALL-STATUS.md](../ps5-payloads/INSTALL-STATUS.md)
- [API-NOTES.md](API-NOTES.md)
- [GTA6 在 13.60 的安装与缓存排查](GTA6-13.60.md)
- [manifest.json](../ps5-payloads/manifest.json)
- [YouTube 锁定元数据](../skills/ps5-y2jb-setup/references/youtube-1.000.030.json)
- [Agent Skill](../skills/ps5-y2jb-setup/SKILL.md)
