# API 速查：本次实际使用的接口

这里不是完整的官方 API 文档，只记录这次在 PS5 13.60 上真正调通的接口。
都在可信局域网里用，别把端口开到公网。

```sh
PS5_IP=<PS5_IP>
PM=http://$PS5_IP:8084
WFM=http://$PS5_IP:8888
```

## Payload Manager

### 鉴权约定

- 读接口：`GET`
- 修改接口：`POST`，并带 `X-PLDMGR-Request: 1`
- 上传二进制：`Content-Type: application/octet-stream`，请求体是文件本体
- 返回 `OK` / HTTP 200 只表示请求被接受了，有没有成功还要另看状态

```sh
H='X-PLDMGR-Request: 1'
curl -sS -H "$H" http://$PS5_IP:8084/version
```

### 读状态

| 接口 | 说明 |
| --- | --- |
| `GET /version` | 纯文本版本，如 `0.6.6` |
| `GET /api/v1/info` | PM 0.6.5+：`{ok,version,api,enabled}`；0.6.3 会 404 |
| `GET /get_config` | autoload 开关、列表、延迟、浏览器行为等配置 |
| `GET /list_payloads` | `self`、`items[]`（带 `slot`/文件名/路径/版本）、`usb[]`、`payloads[]` |
| `GET /processes_list` | 进程名、PID、内存、`is_daemon` |
| `GET /autoload_status` | `state`, `total`, `done`, `successful`, `failed`, `outcomes`, `current` |
| `GET /sources_list` | 当前 payload 仓库源 |
| `GET /repository_payloads` | 仓库缓存；离线环境可能 `error=true` |
| `GET /log` | 最近 PM 日志数组 |
| `GET /events` | SSE 日志流 |

```sh
curl -sS -H "$H" http://$PS5_IP:8084/get_config
curl -sS -H "$H" http://$PS5_IP:8084/list_payloads
curl -sS -H "$H" http://$PS5_IP:8084/processes_list
curl -sS -H "$H" http://$PS5_IP:8084/autoload_status
```

### 上传、删除和启动

```sh
# 查重，返回 existing / folder_exists 等
curl -sS -H "$H" \
  --get --data-urlencode 'filename=kstuff.elf' \
  http://$PS5_IP:8084/manage:check

# 上传，slot 由 PM 生成（通常在 local/<slug>）
curl -sS -X POST -H "$H" -H 'Content-Type: application/octet-stream' \
  --data-binary @kstuff.elf \
  'http://$PS5_IP:8084/manage:upload?filename=kstuff.elf&mode=new'

# 旧接口（0.6.3 已可用；参数是 slot 或唯一的裸文件名）
curl -sS -X POST -H "$H" \
  'http://$PS5_IP:8084/loadpayload:local/kstuff'

# 0.6.6 的 JSON API
curl -sS -X POST -H "$H" \
  'http://$PS5_IP:8084/api/v1/launch?slot=local/kstuff'

# 删除已上传的 slot；验证返回 OK 后再看 list_payloads
curl -sS -X POST -H "$H" \
  'http://$PS5_IP:8084/manage:delete?slot=local%2Fsomething'
```

`mode` 可以填 `new`、`replace`、`keep_both`，这次只用了 `new`。
PM 的 Upload 只收 `.elf`/`.bin`，别拿它传 ZIP、PKG 或 app.db。

### 写配置

```sh
curl -sS -X POST -H "$H" -H 'Content-Type: application/json' \
  --data '{"AUTOLOAD_ENABLED":true,"AUTOLOAD_LIST":"local/kstuff,!2500,local/kraken-mount,!1500,local/ps5upload,!1000,local/web-file-mgr,!1500,local/syslang-zh-hans"}' \
  http://$PS5_IP:8084/set_config
```

几个说明：

- `AUTOLOAD_LIST` 是逗号分隔；`!<毫秒>` 是延迟项。
- 最好写 `slot`，别写文件名，例如 `local/kstuff`；`slot_resolve` 也接受唯一的裸文件名。
- 开关会写进当前配置，但 autoload 的工作线程只在 **PM 进程启动时**启动。
  要等下一次启动（重启后重新进入漏洞链）才会真的跑。
- 同一时间只应有一个 kstuff 类 payload。
- 0.6.6 的 `get_config` 会多出 `AUTOLOAD_RETURN_HOME`、`PAYLOAD_API_ENABLED` 等字段。
  写 `set_config` 时不用回写全部字段，只提交要改的键。这次只提交了
  `AUTOLOAD_LIST` 与 `AUTOLOAD_ENABLED`。

### 其它用过的动作

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/process_kill?pid=<n>` | POST | 对普通进程发终止请求；可能返回成功但进程短暂未退 |
| `/autoload_clear` | POST | 清掉本轮 autoload 界面状态，不改配置 |
| `/abort` | POST | 中止正在跑的 autoload 序列 |
| `/sources_add?url=<encoded>` | POST | 添加仓库源，本次未用 |

## Web File Manager (WFM)

WFM 是普通的 HTTP 服务，这次用到的接口没有鉴权。**只在可信局域网里用。**
除了特别说明的以外，POST 表单都按 `application/x-www-form-urlencoded` 发送。

### 读目录、文本、空间和任务

```sh
curl -sS --get --data-urlencode 'path=/data' \
  http://$PS5_IP:8888/api/list

curl -sS --get --data-urlencode 'path=/data/pldmgr/pldmgr_config.txt' \
  http://$PS5_IP:8888/api/text

curl -sS --get --data-urlencode 'path=/user' \
  http://$PS5_IP:8888/api/space

curl -sS http://$PS5_IP:8888/api/tasks
```

`/api/list` 返回 `{ok,path,parent,entries:[{name,path,type,mode,size,mtime}]}`；
目录 `type` 为 `d`，文件为 `-`。`/api/text` 只能读可编辑的文本类型，
不能读 `/proc/...` 或 `.db` 二进制；在 1.17 上会返回 400。

### 上传：prepare → 上传文件 → finish

1. `POST /api/upload/prepare`，表单：

```text
path=/data/y2jb-installer
src=YouTube-PPSA01650-v01.000.030.pkg
total=<bytes>
count=1
rels=<same filename>
sizes=<bytes>:<mtime_ms>
```

返回 `{"ok":true,"task_id":N,"offsets":{}}`。如果之前留了半截文件，可能返回
`resume_pending:true`；这时先决定续传还是重来，再继续。

2. `POST /api/upload-file`，请求体是文件的原始字节，带这些头：

```text
Content-Type: application/octet-stream
X-WFM-Task-ID: <task_id>
X-WFM-Index: 1
X-WFM-Path: <urlencoded directory>
X-WFM-Rel: <urlencoded filename>
X-WFM-Size: <bytes>
X-WFM-Modified: <mtime_ms>
X-WFM-Overwrite: 0|1
```

3. 轮询 `GET /api/tasks` 到该 task 的 state 为 `done`。
4. `POST /api/upload/finish?task_id=<id>`。

可用 [../tools/wfm_client.py](../tools/wfm_client.py) 的 `upload()`：

```python
import sys
import pathlib
sys.path.insert(0, "tools")
import wfm_client as wfm
wfm.BASE = "http://<PS5_IP>:8888"
wfm.upload(pathlib.Path("file.elf"), "/data/wfm")
```

### 下载一个文件

1. `POST /api/download/prepare`，表单 `paths=/absolute/path`（多个路径则用换行，得到 tar 流）。
2. 用返回的 `task_id`（和可选的 `version`）发：

```sh
curl -sS \
  "http://$PS5_IP:8888/api/download?id=$TASK&v=$VERSION&path=$(python3 -c 'import urllib.parse; print(urllib.parse.quote("/path/to/file"))')" \
  -o local-file
```

3. `/api/tasks` 的 `state=done` 后再继续。

### 安装 PKG

```sh
curl -sS -X POST -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode 'paths=/data/y2jb-installer/YouTube-PPSA01650-v01.000.030.pkg' \
  http://$PS5_IP:8888/api/install-pkg

# 返回 {"ok":true,"task_ids":[N]}
# 轮询 /api/tasks；本机看到 op=pkg_install, state=done
```

`done` 只说明 `sceAppInstUtilInstallByPackage` 的调用返回了 0。
**还得自己看** `/user/app/PPSA01650/`、`app.db` 里的标题和版本，以及两处
`appmeta/param.json`。

### 目录 / 删除

```sh
# 创建目录，参数在 query
curl -sS -X POST \
  "http://$PS5_IP:8888/api/mkdir?path=%2Fdata&name=y2jb-installer"

# 删除，多路径用换行分隔；返回 task_id
curl -sS -X POST -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode 'paths=/data/y2jb-installer/old.pkg' \
  http://$PS5_IP:8888/api/delete
```

## 验证时看这些

- Payload Manager 版本：`GET /version`；0.6.5+ 的 `GET /api/v1/info` 会返回 `ok:true`
- autoload：`GET /autoload_status` 的 `state=done, failed=0, outcomes=sssss`
- 进程：`kstuff.elf`、`kraken-mount.elf`、`ps5upload.elf`、`web-file-mgr.elf`、`pldmgr.elf`、`elfldr.elf`
- 端口：8084 (PM)、8888 (WFM)、8097 (Kraken)、9120 (PS5Upload)。9021 只在主机的
  loopback 上监听，Mac 上 `nc` 被拒绝不一定有问题
- WebKit Autoloader：`/user/app/WKAL00001/sce_sys/param.json` 的 `titleName`
- YT-Blocker：读回 `app.db`/`appinfo.db` 的 `CONTENT_VERSION=99.999.999` 与 `VERSION_FILE_URI=http://127.0.0.2`
- 最终 Y2JB：重启后从主屏幕启动 YouTube，PM 重新出现且 `/autoload_status` 再次 `done/sssss`
