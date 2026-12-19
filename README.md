# PS5 13.60 · Y2JB 与 Payload Manager 安装笔记

这里记下一次 PS5 13.60 的实际安装：从已有的 WebKit Autoloader 和 Payload Manager
起步，补齐 YouTube、把启动入口换成 Y2JB，最后把 GTA6 跑起来。顺手整理了一份可以
复用的 Agent Skill。

> 只在自己的主机上操作。安装 ELF、加载内核补丁、改系统数据库都有风险，请先读
> [安全与已知风险](docs/FULL-WALKTHROUGH.md#安全与已知风险)。

## 最后是什么样

- 重启后打开主屏幕的 **YouTube**，Y2JB v1.2.0 会启动 Payload Manager 0.6.6，
  再按固定顺序拉起 5 个 payload
- 最近一次重启实测：`state=done, total=5, successful=5, failed=0, outcomes=sssss`
- YouTube 是 `PPSA01650` `v01.000.030`，YT-Blocker 拦住了更新
- 系统语言是简体中文（Syslang zh-Hans）
- PS4Mount v0.8.0 只上传，没自动启用。它的 README 写着休眠会损坏数据库
- GTA6 `PPSA38500` 01.002.001 已在本机跑起来，见
  [GTA6 13.60 安装与缓存排查](docs/GTA6-13.60.md)
- 事情的起点（机主补充）：主机在联网模式下从网线换成 Wi‑Fi，Wi‑Fi 没配好，
  Y2JB 随即报错。之后才出现 YouTube 状态不完整、重装和缓存异常等问题

运行状态记录见 [ps5-payloads/INSTALL-STATUS.md](ps5-payloads/INSTALL-STATUS.md)，
下载来源与 SHA-256 见 [ps5-payloads/manifest.json](ps5-payloads/manifest.json)。

## 流程概览

1. 从已有的 Payload Manager 开始（这台机器当时是通过 WebKit Autoloader 进来的）。先读版本、
   `get_config`、`list_payloads`、`processes_list`。
2. 主机当时解析不了域名。各项目的 release 文件在电脑上下载，SHA-256 校验后再传。
3. 用 Payload Manager 的 Upload 接口上传 ELF，按这个顺序运行：
   `kstuff-ng → Kraken Mount → PS5Upload → Web File Manager → Syslang`。
4. 用 Web File Manager 把 7zip helper 放到 `/data/wfm/wfm-7zip-helper.elf`。
5. 更新 WebKit Autoloader，重启让新版本生效。
6. 当时系统里还没有 YouTube。先安装索尼的 **PPSA01650 v01.000.030**，再把 Y2JB
   v1.2.0 的 `download0.dat` 放到 `/user/download/PPSA01650/`。
7. 备份 `app.db` / `appinfo.db` / 两个 `param.json` 后运行 YT-Blocker。
8. 把自动加载清单写入 Payload Manager 配置，重启并启动 YouTube 验证。
9. 如果要运行 GTA6：依次安装 **221 GB 本体 → `onix_patched` 752 MB 补丁 → DLC**。
   不要装 80 MB 的 9.xx 降级包；缓存异常时按
   [GTA6 追加文档](docs/GTA6-13.60.md) 清掉 GTA6 专属 Kraken 缓存。

每一步为什么这样做、接口怎么调、哪里踩过坑，见
[docs/FULL-WALKTHROUGH.md](docs/FULL-WALKTHROUGH.md)。

## 可复用 Agent Skill

[skills/ps5-y2jb-setup/SKILL.md](skills/ps5-y2jb-setup/SKILL.md)

这份 Skill 给后续的 agent 用：拿到一个能访问 Payload Manager 的局域网 PS5 后，
按它完成 Y2JB、插件和 YouTube 的安装或排查。里面有前置检查、上传顺序、autoload
格式、YouTube PKG 的来源、验证条件，以及哪些危险操作要先停下来问人。

## 仓库内容

| 路径 | 内容 |
| --- | --- |
| [docs/FULL-WALKTHROUGH.md](docs/FULL-WALKTHROUGH.md) | 全流程、接口说明、分支与故障排查 |
| [docs/API-NOTES.md](docs/API-NOTES.md) | Payload Manager / Web File Manager 的已用接口速查 |
| [docs/GTA6-13.60.md](docs/GTA6-13.60.md) | GTA6 的文件、正确安装顺序、80 MB 包误装排雷与缓存重建 |
| [skills/ps5-y2jb-setup/](skills/ps5-y2jb-setup/) | 可复用 Agent Skill 与 13.60 的锁定元数据 |
| [ps5-payloads/INSTALL-STATUS.md](ps5-payloads/INSTALL-STATUS.md) | 本次安装的最终状态 |
| [ps5-payloads/manifest.json](ps5-payloads/manifest.json) | 官方 release 下载 URL、tag、SHA-256、大小 |
| [tools/fetch_release_assets.py](tools/fetch_release_assets.py) | 下载并校验本次 release 资产 |
| [tools/wfm_client.py](tools/wfm_client.py) | Web File Manager HTTP API 小客户端 |

## 本地大文件与隐私

`ps5-payloads/` 下实际下载的 ELF、PKG、DMG、`download0.dat`、`app.db` 备份与
状态快照都留在本机，**没有提交到 Git**；`.gitignore` 已排除它们。
仓库只保留文档、脚本、manifest 与锁定版本元数据。

## 来源

- [Gezine/Y2JB](https://github.com/Gezine/Y2JB) — 原始 userland 漏洞链与安装说明
- [itsPLK/ps5-y2jb-autoloader](https://github.com/itsPLK/ps5-y2jb-autoloader) — 使用的 Y2JB Autoloader
- [itsPLK/ps5-webkit-autoloader](https://github.com/itsPLK/ps5-webkit-autoloader) — 原启动入口，更新到 v0.9.0
- [itsPLK/ps5-payload-manager](https://github.com/itsPLK/ps5-payload-manager) — 插件管理与 autoload
- 其余 payload 与版本链接见 [manifest.json](ps5-payloads/manifest.json)
- YouTube PKG 的 Sony CDN URL 与 pinned hashes 来自
  [jamesst20/ps5-y2jb-installer](https://github.com/jamesst20/ps5-y2jb-installer) 的
  `pkgs/youtube.json`；本仓库只保存 13.60 使用的锁定元数据。
