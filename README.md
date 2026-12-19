# 安农校园网模型网关 · 本机转发器（AHAU model-router）

把学校 WebVPN 里的模型平台（`myvpn.ahau.edu.cn` → 学校 LLM 网关）包装成一个**只在本机 `127.0.0.1` 上**的 OpenAI 兼容接口，方便 Cherry Studio / ChatBox / 自己的脚本等客户端直接调用。

> 本项目只做「本机转发」：不存储、不上传数据，也不代理到任何第三方服务器。登录使用**你自己的**学号、密码和学校 API Key，全部只保存在你本机的 `.env` 与 `state/` 里。

---

## ⚠️ 使用倡议书（请先读完再用）

使用本项目即表示你同意并遵守：

1. **请不要浪费 TOKEN。** 学校算力是全体师生的公共财产，每一次调用都有成本。只用于本人的正当学习与科研；请合理控制上下文长度，必要时设置 `max_tokens`，不要拿它跑无意义的批量任务、刷量、爬虫，或替别人转发请求。
2. **一切解释权归学校所有。** 本工具只是本地网络转发程序；学校对模型平台的使用规定、额度、限制及处理决定具有最终解释权，一切以学校的规章制度为准。
3. **未经作者允许，不得擅自转发、分发本程序及其配置。** 请不要把打包文件、`.env` 或 `state/` 里的登录缓存传到网盘、群聊或其它公开位置。
4. **严禁把学校账号或本工具用于任何第三方中转站、代充、倒卖、共享账号。** 如发现有人滥用——尤其是把学校额度接入中转站牟利——本人坚决反对，并向学校有关部门举报。

本人尊重学校领导与学校管理规定，也依法维护自身的合法权利。请各位同学共同维护良好的使用环境。

---

## 仓库内容

```
src/              核心代码（Node.js 转发 + Python 登录），三平台共用
windows/          Windows 启动/停止/自检 .bat 与配置模板
linux/            Linux 启动/停止/自检 .sh 与配置模板
macos/            macOS 启动/停止/自检 .command 与配置模板
```

下载：到本仓库 **Releases** 页面，按你的系统下载对应的 zip：

| 系统 | 发布包 |
|---|---|
| Windows 10 (1803+) / 11 | `ahau-model-router-windows.zip` |
| Linux（任意常见发行版） | `ahau-model-router-linux.zip` |
| macOS（Intel / Apple Silicon） | `ahau-model-router-macos.zip` |

解压后得到 `ahau-model-router-<平台>/` 目录，里面已经有 `src/`、启动脚本、`env.template.txt` 和 `chat_test.json`。

### 运行环境（三平台都需要）

- **Node.js 18 或更新**：<https://nodejs.org/>（Windows/macOS 装 LTS 版即可；Linux 用发行版包或 nvm）
- **Python 3.9 或更新**（不需要安装任何 pip 包）：
  - Windows：<https://www.python.org/downloads/>，安装时**务必勾选 “Add python.exe to PATH”**
  - macOS：终端执行 `xcode-select --install`（自带 python3），或装 python.org 的安装包
  - Linux：一般系统自带 `python3`

检查：`node -v`、`python --version`（Windows）或 `python3 --version`（Linux/macOS）能打印版本号即可。

---

## 第一步：准备 3 个属于你自己的值

| 配置项 | 说明 |
|---|---|
| `AHAU_USERNAME` | 你的学号（学校统一身份认证账号） |
| `AHAU_PASSWORD` | 你的学校统一身份认证密码 |
| `AHAU_API_KEY`  | 你在学校模型平台（个人中心 / API Key）申请的 Key（**不是**下面的本地口令） |

`AHAU_VPN_CIPHER`（WebVPN 加密串）**不用你填**：路由器登录成功后会自动调用学校 WebVPN 的应用列表接口，找到「大模型调用侧」并把加密串取出来。`.env` 里这一行留空即可。
只有自动获取失败时，才需要手动填：浏览器登录 <https://myvpn.ahau.edu.cn:10443> → 打开学校模型平台 → 复制地址栏里 `/https/webvpn` 后面、下一个 `/` 之前的那一段（64 位十六进制）。

另外 `.env` 里的 `HARVESTER_API_KEYS` 是**本机访问口令**（默认 `local-only`），只要你的客户端和 `.env` 填的一致就行，可自改。

## 第二步：填 `.env`

把平台目录里的 `env.template.txt` 复制为 `.env`，把 3 个 `REPLACE_ME_...` 换成上面的值（`AHAU_VPN_CIPHER` 留空）。

- 如果密码或 WebVPN 串含 `$`、`#`、空格等特殊字符，请用英文单引号把整个值括起来：`AHAU_PASSWORD='你的密码'`
- 想换端口就改 `MODEL_ROUTER_PORT`（默认 `8790`，只绑定 `127.0.0.1`）

### Windows

1. 双击 `启动模型路由器.bat`。第一次运行时，脚本会自动生成 `.env` 并用记事本打开，请填写这 4 个值，保存并关闭；
2. 再次双击 `启动模型路由器.bat`。它会启动路由器（最小化窗口）并自动调用 `检测本机路由器.bat` 自检 3 项；
3. 停止：双击 `停止模型路由器.bat`（或直接关掉那个最小化窗口）。`state/` 里的登录缓存会保留，下次启动直接复用。

### Linux

```bash
cd ahau-model-router-linux
cp env.template.txt .env      # 然后编辑 .env，填 4 个值
bash start.sh                 # 前台运行，Ctrl+C 停止（或另开终端 bash stop.sh）
bash check.sh                 # 打开另一个终端：自检 3 项（health / 模型列表 / 真实对话）
```

### macOS

把 `macos/` 里的 3 个 `.command` 文件放到与 `src/`、`.env` 同一目录后来回操作：

```bash
cp env.template.txt .env      # 编辑 .env，填 4 个值
./start.command               # 或在 Finder 里双击；首次若提示“无法打开”，请右键 → 打开
./check.command               # 或双击
./stop.command
```

> 说明：三个平台的脚本共用同一份 `src/` 代码，Linux 与 Windows 流程已实际跑通；macOS 的 `.command` 脚本与 Linux 版逻辑相同，但未在真机 macOS 上验证过，遇到问题请提 Issue。
> 从浏览器下载的文件在 macOS 上会被打上隔离标记，可执行 `xattr -d com.apple.quarantine *.command` 解除。

## 第三步：配置客户端

- 需要 **Base URL** 的客户端：`http://127.0.0.1:8790/v1`
- 直接填完整地址的客户端：`http://127.0.0.1:8790/v1/chat/completions`
- 模型名（大小写敏感）：`DeepSeek-V4.1-Flash`
- API Key：`.env` 里 `HARVESTER_API_KEYS` 的值（默认 `local-only`）
- 上下文上限 1000000，最大输出 393216（日常建议 32768 或 65536）
- 只支持 `GET /v1/models` 与 `POST /v1/chat/completions`（支持 SSE 流式）

自检通过时应当看到：

```
[1/3] GET  /health             本机路由器在线
[2/3] GET  /v1/models          本机口令校验成功
[3/3] POST /v1/chat/completions 上游模型返回正常
```

## 二次认证（短信验证码）

全新登录时，学校 CAS 会要求二次认证。此时路由器会：

1. 在**本机**起一个临时认证页 `http://127.0.0.1:8897/?k=…`，并尝试用默认浏览器自动打开；
2. 页面里点「发送验证码」→ 收到手机短信后填码 → 提交；
3. 认证成功后路由器自动完成登录、保存会话（`state/ahau_cookies.txt`），不需要重启。

如果浏览器没有自动弹出：看路由器窗口里的 `[auth] 2FA required: open http://…` 那行地址，手动粘贴到浏览器打开。页面默认 5 分钟有效（`AHAU_AUTH_TIMEOUT` 可调），超时后再请求一次会重新弹出。

## 常见问题

1. **「找不到 node / python」**：没装，或安装时没勾 PATH。装好后重新运行脚本。
2. **`missing config: AHAU_…`**：`.env` 没填好或仍是 `REPLACE_ME_…`。
3. **自检第 2 项 401**：`HARVESTER_API_KEYS` 与客户端里填的不一致；改完 `.env` 必须重启路由器。
4. **自检第 3 项 502 / 503**：
   - `502` = 连不上学校网关（网络 / DNS 问题）；
   - `503` = 上游登录失败（学号 / 密码 / API Key 有误，或需要完成上文的二次认证）；
   - 若自动获取 WebVPN 串失败（窗口报 `bad_cipher` / 503），请按第一步手动把 `AHAU_VPN_CIPHER` 填上再试；
   - 若 `myvpn.ahau.edu.cn` / `ids.ahau.edu.cn` 解析失败，可向同学或网络中心确认当前 IP 后写入本机 hosts。
5. **端口被占用**：改 `.env` 的 `MODEL_ROUTER_PORT`，重启，客户端地址同步改。
6. **清掉登录缓存**：停止后删除 `state/ahau_cookies.txt`，下次启动会重新登录（会再次触发二次认证）。

## 安全与隐私

- `.env` 里有你的学号、密码和学校 API Key：**不要发给任何人**，不要传网盘、群聊或提交到 Git。
- 路由器默认只绑定 `127.0.0.1`，不要改成 `0.0.0.0` 暴露到公共网络。
- `state/ahau_cookies.txt` 里是登录会话，同样请勿外传。
- 遇到问题请把**脱敏后**的报错截图发出来，别直接把 `.env` 发出来。

## 声明

- 本项目仅供安农师生个人学习、科研使用，**未经作者允许不得再分发**。
- 本工具与学校官方无关；请遵守学校对模型平台的管理规定，合理、节约地使用公共算力。
