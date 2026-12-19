# PS5 插件与 Y2JB 安装状态

更新日期：2026-12-19（Asia/Shanghai）

主机：局域网中的 PS5（地址不写入 Git）

- 系统固件：`13.60`（Kraken Mount / ShadowMount 日志均报告 13.60）
- Payload Manager：已随重启升级到 `0.6.6`
- 自动加载：已启用，通过 YouTube 启动 Y2JB 后实测 5/5 成功
- 完整下载与校验清单：[manifest.json](manifest.json)

## 事件最初诱因（机主复盘）

机主补充：开始时主机在联网模式下从有线切换到 Wi‑Fi，但无线网络未设置好，
Y2JB 报错；之后才出现 YouTube 应用缺失、重装及缓存异常等一连串问题。
该起因来自机主回忆，未保留当时报错截图/文字；后续的 80 MB 降级包误装则是
排障过程中的次生问题。

## 启动时自动加载

`AUTOLOAD_ENABLED=true`，顺序：

```text
local/kstuff
!2500
local/kraken-mount
!1500
local/ps5upload
!1000
local/web-file-mgr
!1500
local/syslang-zh-hans
```

重启后 `/autoload_status` 曾报告：`total=5, done=5, successful=5, failed=0`。

## 插件状态

| 插件 | 版本 | 状态 |
| --- | --- | --- |
| kstuff-ng | v1.05 | 运行中；Kraken Mount 日志显示 kstuff probe answered |
| Kraken Mount | v0.5.1 | 运行中，Web UI `http://<PS5_IP>:8097`；已扫描并注册现有游戏 |
| PS5Upload | v13.1.44 | PS5 helper 运行中，端口 9120；已创建 PS5Upload Minion 主屏幕入口。macOS 客户端 DMG 已下载，但尚未安装到本机 |
| Web File Manager | v1.17 | 运行中，Web UI `http://<PS5_IP>:8888`；7zip helper 位于 `/data/wfm/wfm-7zip-helper.elf` |
| Syslang | v0.3 zh-Hans | 已运行，系统界面已切换为简体中文 |
| WebKit Autoloader | v0.9.0 | 已从 v0.6.2 更新；重启后用它进入了当前会话 |
| PS4Mount | v0.8.0 | 已安装，未运行、未加入自动加载。README 警告休眠可能损坏数据库，使用前必须确认已关闭自动休眠并备份存档 |
| YT-Blocker | v1.0.2 | 已在 YouTube 安装后运行；`app.db` 与 `appinfo.db` 中 CONTENT_VERSION 已改成 `99.999.999`，VERSION_FILE_URI 已改成 `http://127.0.0.2` |
| Y2JB Autoloader | v1.2.0 | 已通过 YouTube 启动成功，并拉起 Payload Manager 和自动加载。启动前 `download0.dat` 的 SHA-256 与 v1.2.0 发布文件一致 |

## YouTube 安装

最初本机没有 YouTube 应用记录。按 Y2JB 说明，在 13.60 上使用美国版 YouTube
`PPSA01650` `v01.000.030`：

- 从索尼 CDN 下载并 SHA-256 校验 base + SC，再将两段拼合。
- 拼合文件 SHA-256：`eaf0ba5c1063586ccbf76a5b7fbdfeaed45991176460baad87222ab6bf06bb80`
- 通过 Web File Manager 的 PKG 安装功能安装。
- `app.db` 已出现 `PPSA01650 / YouTube / 01.000.030`，`/user/app/PPSA01650` 已生成。

## 最终验证

2026-12-19 重启后从主屏幕启动 **YouTube**，Y2JB 成功执行。随后：

- Payload Manager v0.6.6 在 8084 启动
- `/autoload_status`：`state=done, total=5, successful=5, failed=0, outcomes=sssss`
- kstuff、Kraken Mount、PS5Upload、Web File Manager、Syslang 均已加载
- 自动加载完成后检查 `app.db`：YouTube 仍是 `CONTENT_VERSION=99.999.999`、`VERSION_FILE_URI=http://127.0.0.2`；中文界面正常
- Y2JB 启动过的 `download0.dat` 会被 YouTube 写回一些运行数据，哈希变为 `d51d2c3f9bb88de097f267b7b87d9604891f37016bd7e96cd834de868f9d4cbc`；镜像中仍能找到 `v1.2.0-b8ac3b3`、`autoloader_version`、`ps5-unified-autoloader.elf` 等 Y2JB 标记。以后若 Y2JB 因 YouTube 更新失效，把 release 里的干净 `download0.dat` 重新放回 `/user/download/PPSA01650/` 即可。

以后每次重启，进入主屏幕后直接启动 **YouTube** 即可触发 Y2JB；如果不使用 Y2JB，也可以启动更新后的 WebKit Autoloader。两者只要不启动，主机就只是普通未破解状态。

## 追加：GTA6（PPSA38500）

2026-12-19 后续验证，`Grand Theft Auto VI` 01.002.001 已在本机 13.60 上成功启动，
运行配置为 kstuff-ng v1.05 + Kraken Mount v0.5.1。需要按以下顺序安装：
**221 GB 本体 → `onix_patched` 752 MB 修复补丁 → DLC（可选）**。
80 MB 的 `[Grand Theft Auto VI]-[PPSA38500].pkg` 是 9.xx 降级包，13.60 不装。
装错后曾把 220 GB 本体覆盖成 80 MB；整款删除并重装正确组合后恢复。
之后停止 Kraken、删除 `/data/krakenmount/caches/PPSA38500`、重启 Kraken 让它
从 `/user/app/PPSA38500` 重建缓存（1.7 秒）→ 启动成功。
详细记录见 [docs/GTA6-13.60.md](../docs/GTA6-13.60.md)。

## 本机备份

以下文件只保存在操作电脑的本地工作目录中，**没有提交到 Git**（数据库与状态快照可能含主机数据）：

- `backups/before-yt-blocker-youtube-installed/app.db`
- `backups/before-yt-blocker-youtube-installed/appinfo.db`
- `backups/before-yt-blocker-youtube-installed/user-appmeta-param.json`
- `backups/before-yt-blocker-youtube-installed/system-appmeta-param.json`
- `console-state/`（本次操作前后的运行状态快照）

## 说明

曾尝试直接运行 dakota 的独立 `Y2JB-installer.elf` v2.0.0，但进程启动后未创建
`/data/y2jb-installer` 且未安装任何内容；重启后已清除并删掉该安装器。随后改用
上面的 Sony PKG 手动安装流程。

主机当前无法解析外网域名，所以 Payload Manager 不能在线刷新仓库。所有文件都在
电脑端下载、校验后，通过 Payload Manager / Web File Manager 上传。
