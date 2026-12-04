# PlantPal 植物养护应用

React + Vite 前端、Django REST Framework 后端的本地全栈项目。业务数据保存在 SQLite；认证使用 Django Session + CSRF，localStorage 只保存界面语言。

支持 macOS（Apple Silicon / Intel）与 Windows。前端位于 `plant-nursery/`，后端位于 `backend/`。根目录启动命令自动选择当前系统的虚拟环境 Python，无需激活环境，也不依赖 Windows 盘符。

## macOS 快速开始

在终端（默认 zsh）中进入仓库。当前 Mac 的 Node.js 和 pnpm 已安装；首次配置执行：

```sh
cd ~/Documents/GitHub/plantpal
pnpm setup:macos
```

安装脚本会下载项目专用 Python 3.11，创建 `backend/.venv`，按现有锁文件安装前后端依赖，创建 `backend/.env` 并生成随机密钥，执行数据库迁移并补充 6 个共享品种。下载的 Python、uv 和缓存都保存在忽略的 `.tools/` 下；不会修改系统 Python 或 shell 配置，无需 Homebrew。Python 下载机制见 [uv 官方说明](https://docs.astral.sh/uv/guides/install-python/)。

脚本可重复执行：保留已有非空密钥、环境配置、数据库和用户数据；`seed_plants` 只补充缺失品种，不覆盖已有指南。已有 Windows 虚拟环境或失效环境时，脚本会停止并提示先重命名备份，避免覆盖。管理员账户需自行创建。

安装后，打开两个终端，分别进入仓库并运行：

```sh
# 终端 A：后端
cd ~/Documents/GitHub/plantpal
pnpm dev:backend
```

```sh
# 终端 B：前端
cd ~/Documents/GitHub/plantpal
pnpm dev
```

打开 **http://127.0.0.1:5173/**。API 品种列表为 http://127.0.0.1:8000/api/species/，管理后台为 http://127.0.0.1:8000/admin/。两个终端分别按 `Ctrl+C` 停止；下次只需重复上述启动命令，无需再次安装或初始化。

**首次使用新数据库时，请先点击前端的“注册”创建账户，再访问我的花园、我的植物、养护提醒、论坛、站内提醒和好友。** 未登录时，这些菜单都会显示同一个登录表单。仅从 Git 克隆项目不会包含 Windows 的账户、植物或论坛数据；旧账户需要随旧数据库一起迁移，不能直接在新数据库中登录。注册普通账户即可使用前端，不必创建管理员。

如果已经进入 `plant-nursery/` 前端目录，也可以直接运行 `pnpm dev:backend` 和 `pnpm dev`，分别占用两个终端；无需先切回根目录。首次安装命令 `pnpm setup:macos` 仍需在根目录运行。

Vite 将 `/api` 同源代理到 Django，前后端必须同时运行。统一使用 `127.0.0.1`，避免与 `localhost` 混用导致 Cookie 分离；无需前端 `.env` 或额外 CORS 配置。

### 启用本地植物识别

在 Apple Silicon Mac 上准备好识别环境和本地模型后，在仓库根目录用以下命令启动终端 A。终端 B 仍运行 `pnpm dev`。

```sh
PLANTPAL_RECOGNITION_ENABLED=true PLANTPAL_RECOGNITION_DEVICE=cpu pnpm dev:recognition
```

在网页打开“查找 / 识别”。选择照片、点击“识别植物”，再从三个建议中明确确认。游客也可查看已匹配的养护指南，添加植物需要登录。默认启动方式 `pnpm dev:backend` 保留本地预览和手动查找。详见[使用指南](docs/phase9c_user_guide.md)和[识别环境安装](docs/phase9b_runtime_setup.md)。

### 新 Mac 的前置工具

- Node.js：要求 `^20.19.0 || ^22.13.0 || >=24`，可从 [Node.js 官网](https://nodejs.org/) 安装 Node 24 或更新的兼容版本。
- pnpm：固定为 `12.9.1`。已安装时无需重复安装。没有时可安装到用户目录：

  ```sh
  npm install --global --prefix "$HOME/.local" pnpm@12.9.1
  export PATH="$HOME/.local/bin:$PATH"
  ```

  如需新终端也能使用，将上面的 `export PATH=...` 加入 `~/.zshrc`。
- `python3`：仅用于引导 uv；系统 Python 3.9 可以完成这一步，实际 Django 使用独立的 Python 3.11。若系统提示缺少命令行开发工具，执行 `xcode-select --install` 并完成安装。
- 首次安装需要访问 PyPI、npm registry 和 GitHub（Python 下载源）。依赖目录和虚拟环境需在 Mac 上重建，不能直接复用 Windows 的 `node_modules` 或 `.venv`。

### 已有 Python 3.11 时手动安装

也可以跳过一键脚本，使用自己安装的 Python 3.11：

```sh
# 仓库根目录；仅在 .venv 不存在时创建
python3.11 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements-lock.txt
pnpm install --frozen-lockfile
pnpm --dir plant-nursery install --frozen-lockfile
pnpm init:backend
```

移动仓库后需重新创建虚拟环境；若使用一键脚本，也需要重建项目内 `.tools/uv`（依赖原路径）。先保留或重命名旧环境，再执行安装。`.env`、SQLite 数据库和 `backend/media/` 应保留。

## Django 管理后台

管理后台用于查看和管理当前数据库中的用户、植物品种、个人盆栽、养护记录、授权、好友、论坛、站内提醒和反馈。

### 当前 Mac 的本地开发管理员

| 项目 | 信息 |
| --- | --- |
| 后台地址 | http://127.0.0.1:8000/admin/ |
| 用户名 | `admin` |
| 密码 | `123456` |

以上是当前 Mac 上手动创建的本地开发账号，不是安装脚本自动生成的默认账号。重新初始化空数据库或更换数据库后，应以该数据库中实际存在的管理员账号为准。

### 如何登录

1. 打开终端，在项目根目录启动 Django：

   ```sh
   cd ~/Documents/GitHub/plantpal
   pnpm dev:backend
   ```

   保持终端运行；如果后端已启动，无需再启动一次。在 `plant-nursery/` 目录也可执行 `pnpm dev:backend`。

2. 在浏览器打开 http://127.0.0.1:8000/admin/，输入上表中的用户名和密码，点击 **Log in**。
3. 登录后进入 **Users** 查看或管理账户，也可进入其他数据表管理植物及业务记录。只访问后台时，启动 Django 即可；访问前端 http://127.0.0.1:5173/ 时还需在另一个终端运行 `pnpm dev`。

普通前端注册账户不会自动获得后台权限；后台账户需要处于启用状态并具有 staff 权限。`createsuperuser` 创建的管理员具备这些权限。

### 首次创建管理员或忘记密码

以下命令在项目根目录执行，并按终端提示操作：

```sh
# 仅在目标管理员尚不存在时创建
pnpm backend createsuperuser

# admin 已存在但忘记密码时，交互设置新密码
pnpm backend changepassword admin
```

终端输入密码时不会显示字符。修改密码后，请同步更新自己的本地账号记录。

后台只显示当前配置数据库中的账户。Windows 的旧账号不会随 Git 克隆迁入；需要恢复旧数据库才能继续使用。`pnpm backend migrate` 只更新表结构；输出 `No migrations to apply` 表示结构已是最新，不会自动导入 Windows 的账号或数据。

## 技术栈与目录

- 前端：React 19、Vite 8、JavaScript / JSX；使用 pnpm 和现有 `pnpm-lock.yaml`，不要混用 npm 生成另一份项目锁文件。
- 后端：Python 3.11、Django 5.2.18、Django REST Framework 3.18.3、python-dotenv 1.2.4、Pillow 13.0.0。`requirements.txt` 固定直接依赖，`requirements-lock.txt` 同时固定间接依赖，安装使用后者。
- 数据库：Python 内置 SQLite 驱动，无需另外安装 MySQL、PostgreSQL 或数据库服务。

```text
plantpal/
├── package.json                # 跨平台启动、检查和构建入口
├── pnpm-lock.yaml              # 根目录锁文件
├── .python-version             # 后端使用 Python 3.11
├── scripts/
│   ├── setup-macos.sh          # macOS 环境安装
│   ├── backend.cjs             # 按系统选择虚拟环境 Python
│   └── init-backend.py         # 保留配置，生成缺失密钥，迁移和初始化品种
├── .tools/                     # 本地 Python、uv、下载缓存，不提交
├── backend/
│   ├── manage.py / .env.example
│   ├── requirements.txt / requirements-lock.txt
│   ├── config/                 # 环境、数据库、路由、分页与错误格式
│   ├── accounts/               # 账户、Session、CSRF 与测试
│   ├── plants/                 # 品种、盆栽、养护、授权、封面与测试
│   ├── community/              # 好友、论坛、提醒与反馈
│   ├── .venv/                  # 当前系统专用虚拟环境，不提交
│   ├── db.sqlite3              # 默认数据库，不提交
│   └── media/                  # 用户封面，不提交
└── plant-nursery/
    ├── package.json / pnpm-lock.yaml
    ├── vite.config.js          # 开发与预览的 /api 代理
    ├── public/ / docs/         # 静态文件 / 历史原型截图
    └── src/
        ├── pages/              # 页面；首页从 HomePage.jsx 开始修改
        ├── components/         # 布局、表单、弹窗、详情与授权
        ├── services/api.js     # fetch、Session Cookie、CSRF 与超时
        ├── hooks/ / data/ / styles/
        └── App.jsx / main.jsx
```

## 环境变量

`backend/.env` 由 python-dotenv 加载，进程环境变量优先；真实配置不提交 Git。`pnpm init:backend` 会从 `.env.example` 创建缺失文件，并只为缺失或空的密钥生成随机值。

| 变量 | 用途 |
| --- | --- |
| `DJANGO_SECRET_KEY` | 必填，首次生成后保持稳定，不提交 Git |
| `DJANGO_DEBUG` | 本地 HTTP 开发使用 `True`，也影响 Cookie Secure 设置 |
| `DJANGO_ALLOWED_HOSTS` | 默认 `127.0.0.1,localhost` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | 开发端口 5173、预览端口 4173 的 Origin，逗号分隔 |
| `DJANGO_DB_NAME` | 默认 `db.sqlite3`，相对路径以 `backend/` 为基准，也支持当前系统绝对路径 |

若从 Windows 复制 `.env`，将 `DJANGO_DB_NAME=D:\...` 这类旧绝对路径改为 `db.sqlite3` 或 Mac 上的实际路径，再执行初始化。需要保留旧业务数据时，从 Windows 复制实际 SQLite 文件和对应 `media/`，保留原密钥；仅克隆 Git 仓库不会带回这些被忽略的本地文件。

## 常用命令与检查

以下命令在仓库根目录执行，macOS / Windows 相同：

```sh
pnpm dev:backend                 # Django，127.0.0.1:8000
pnpm dev                         # Vite，127.0.0.1:5173
pnpm check:backend
pnpm test:backend
pnpm backend makemigrations --check --dry-run
pnpm backend migrate --check
pnpm lint
pnpm build
pnpm preview                     # 构建预览，127.0.0.1:4173，仍需 Django
```

`pnpm backend` 可转发任意 Django 管理命令，例如：

```sh
pnpm backend createsuperuser     # 可选：交互创建自己的管理员
pnpm backend migrate            # 更新代码后应用已有迁移
pnpm backend seed_plants         # 只补充缺失品种
```

macOS 后端依赖检查：`backend/.venv/bin/python -m pip check`；Windows 使用 `backend\.venv\Scripts\python.exe -m pip check`。Django 测试使用独立测试数据库。前端目前没有独立自动化测试脚本，以 lint、build 和启动联通检查为主。预览不是生产部署方案。

## Windows PowerShell 安装

安装 Python 3.11、符合要求的 Node.js 和 pnpm 12.9.1 后，在仓库根目录执行：

```powershell
# 仅在没有可用 .venv 时创建
py -3.11 -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-lock.txt
pnpm install --frozen-lockfile
pnpm --dir plant-nursery install --frozen-lockfile
pnpm init:backend
```

之后与 macOS 一样，在两个终端运行 `pnpm dev:backend` 和 `pnpm dev`。启动脚本自动选择 Windows 的 `Scripts/python.exe` 或 macOS 的 `bin/python`，不需要修改 PowerShell 执行策略。跨系统迁移时重建虚拟环境与前端依赖，保留配置、数据库和上传文件。

## macOS 验证记录（2026-11-15）

实机环境：macOS 27.0 / Apple Silicon arm64、Python 3.11.18、Node.js 26.13.1、pnpm 12.9.1。沿用原有前后端依赖版本和锁文件。

- 前端冻结安装、lint、生产构建通过；Django 系统检查、迁移一致性、已应用迁移检查、全部 30 项测试和 pip 依赖检查通过。
- 实际 HTTP 验证首页与前端模块、品种 API、Vite `/api` 代理、CSRF、注册、登录/退出、创建植物及重新登录后读取；临时测试账户、植物和会话已清理。
- 补充使用 Safari 实际登录并逐一切换我的花园、我的植物、养护提醒、养护论坛、站内提醒和我的好友，六个页面正常显示，刷新后会话保留；临时账户已退出并清理。
- 重复初始化保留 `.env` 内容及已有品种；启动器验证了含空格的路径、独立工作目录和缺失环境提示。
- SQLite 完整性和外键检查通过，6 个共享品种已初始化。本机首次配置前没有旧数据库或 `.env`；Windows 的历史业务数据需要另行复制。

本次实机验证使用 Apple Silicon；Windows 和 Intel Mac 未进行本轮实机回归。

## 当前功能与限制

- 注册（含确认密码）、登录、退出、当前账户及昵称/邮箱编辑。
- 中英文品种搜索和养护指南；每盆植物独立新增、编辑、删除，拥有自己的 UUID、位置、主人说明和历史。植物详情右上侧提供红色删除按钮，删除前再次确认。
- 支持上传 JPG/PNG/WebP 作为盆栽封面（最大 5 MB、2500 万像素），可更换或恢复默认插画；封面只向主人及当前获授权的代管者提供。所有弹窗的关闭按钮固定在顶部，内容独立滚动。
- 可在植物详情的删除按钮下方修改“下次检查”时间，点击“保存植物资料”生效；提醒按保存的时间分类，未来安排按时间排序。首页识别入口整张卡片可点击。
- 首页统计、待检查/逾期/未来安排；观察土壤并确认后记录养护，服务端原子更新历史和下次检查时间。
- 好友申请与处理、逐盆代管授权和撤销；好友关系本身不共享植物。代管者可查看和记录养护，不能编辑、删除或再次授权。
- 站内提醒与已读状态、纯文本论坛帖子、点赞和反馈；中英文界面。
- **本地植物识别**可选启用，支持十个目标品种。用户可以预览照片、查看三个建议、确认选择、选“都不是”或重拍。现有六个已核对品种可打开养护指南。[植物识别使用说明](docs/phase9c_user_guide.md)
- 未实现邮件/短信、后台推送、实时聊天或生产部署；SQLite 用于本地开发，尚未进行生产并发压力验证。页面关闭后不会继续发送提醒。

## 数据库：已接入 SQLite

前端通过 `/api` 调用 Django，后端通过 ORM 读写 SQLite。刷新页面或重启后，业务数据仍然保留。配置位于 [`backend/config/settings.py`](backend/config/settings.py) 的 `DATABASES`；默认文件为 `backend/db.sqlite3`。提交模型、迁移与种子数据，不提交实际数据库。

### 业务表与用途

| 数据表 | 对应模型 | 保存内容 |
| --- | --- | --- |
| `accounts_user` | `User` | 账户、密码哈希、昵称、邮箱 |
| `plants_plantspecies` | `PlantSpecies` | 中英文品种信息和养护指南 |
| `plants_userplant` | `UserPlant` | 每盆植物的 UUID、主人、昵称、位置、说明、封面文件路径和下次检查时间 |
| `plants_plantaccess` | `PlantAccess` | 逐盆代管授权及有效状态 |
| `plants_carelog` | `CareLog` | 养护人、身份、土壤观察、处理结果和服务端时间 |
| `community_friendship` | `Friendship` | 好友申请、发起人和处理状态 |
| `community_post` | `Post` | 帖子作者、标题、正文和发布时间 |
| `community_like` | `Like` | 用户对帖子的点赞关系 |
| `community_notification` | `Notification` | 收发人、关联植物、提醒内容及已读状态 |
| `community_feedback` | `Feedback` | 用户反馈及提交时间 |

Django 另建 Session、权限、管理日志和迁移记录等系统表。盆栽通过外键关联主人和品种，养护记录与代管授权关联具体盆栽；用户名、品种 slug、代管关系、好友用户对及点赞关系设有唯一约束。养护记录还通过数据库约束限制观察/处理结果，并禁止对非干燥土壤记录“已浇水”。

### 检查与日常维护

以下命令在仓库根目录执行：

```sh
# 显示当前配置实际使用的数据库路径
pnpm backend shell -c "from django.conf import settings; print(settings.DATABASES['default']['NAME'])"
pnpm backend showmigrations
pnpm backend migrate --check
# 完整性检查应返回 [('ok',)]；外键检查应返回 []
pnpm backend shell -c "from django.db import connection; c = connection.cursor(); c.execute('PRAGMA integrity_check'); print(c.fetchall()); c.execute('PRAGMA foreign_key_check'); print(c.fetchall())"
```

模型变更后先执行 `pnpm backend makemigrations` 并提交迁移，再执行 `pnpm backend migrate`。更新代码后应用已有迁移，不要删除数据库重建。已有品种指南通过 Django Admin 修改，`seed_plants` 不覆盖。

备份时先停止 Django 及其他访问数据库的进程，将**实际配置路径**下的 SQLite 文件和 `backend/media/` 一起复制到仓库外。恢复前也应停止进程并备份当前数据，恢复数据库与对应封面，再执行迁移和完整性检查。`.env` 单独保管，保持 `DJANGO_SECRET_KEY` 稳定。

## 数据与权限说明

`PlantSpecies` 是共享品种，`UserPlant` 是具体盆栽；同品种可以拥有多盆，操作时使用盆栽 UUID。旧 `plant-pal-v1` localStorage 演示数据不会自动导入账户。

养护需要 `observation`、`outcome` 和 `confirmed=true`。只有干土观察可提交已浇水；稍后检查延后 2 小时，其余结果延后 24 小时。时间由服务端记录，界面按浏览器时区显示。代管授权在每次 API 请求中检查，撤销后后续请求立即受限；页面通过轮询和重新聚焦刷新。

注册接口 `POST /api/auth/register/` 必须提交与 `password` 一致的 `password_confirm`。主人可通过 `PATCH /api/plants/{id}/` 修改 `next_check_at`（带时区的 ISO 8601 时间）；界面的时间输入按浏览器本地时区转换后提交。手动安排仅设置下一次检查，之后记录养护仍按上面的 2/24 小时规则生成新安排；没有后台通知。

创建或编辑盆栽时可通过 `multipart/form-data` 的 `cover` 字段上传图片，通过 JSON `cover: null` 恢复插画。封面重新编码为最长边 2000 像素以内的 JPEG，保存于 `backend/media/plant-covers/`，数据库仅保存文件路径。读取使用带 Session 的 `GET /api/plants/{id}/cover/`，每次检查植物权限；更换或删除封面、删除植物后清理旧文件。识别页面的本地预览与封面上传是独立功能。

若需人工验证两个账户，使用独立浏览器配置或普通窗口加隐私窗口，避免共享 Cookie。先建立好友关系，再由主人对某一盆明确授权；代管者应只能看到被授权的盆栽。

## 常见问题

| 问题 | 处理 |
| --- | --- |
| 系统 `python3` 显示 3.9 | 正常；运行 `pnpm setup:macos`，Django 使用独立的 `backend/.venv` |
| 提示找不到虚拟环境 Python | 先安装环境；Windows 的 `.venv` 不能用于 Mac |
| 移动项目后环境失效 | 备份并重命名 `backend/.venv` 与 `.tools/uv`，在新位置重新安装；保留 `.env`、数据库和 `media/` |
| 提示缺少 pnpm | 安装固定版本，并将用户工具目录加入 PATH，见前置工具说明 |
| Mac 报原生绑定 / 架构错误 | 不复用 Windows 的 `node_modules`；在本机按锁文件重新安装 |
| 根目录安装后前端缺依赖 | 还需执行 `pnpm --dir plant-nursery install --frozen-lockfile` |
| 缺少 Django / Pillow | 确认使用 `backend/.venv`，按后端锁文件安装依赖 |
| 缺少密钥 | 执行 `pnpm init:backend`；不要公开真实 `.env` |
| 数据库路径仍是 Windows 盘符 | 修改 `.env` 的 `DJANGO_DB_NAME`，迁移前核对实际文件位置 |
| 403 CSRF | 统一使用 `127.0.0.1:5173` 并刷新，写请求需 CSRF Cookie 和请求头 |
| API 502 / 服务不可用 | 确认 Django 在 `127.0.0.1:8000` 运行 |
| 数据库缺表 / 品种列表为空 | 执行 `pnpm backend migrate` / `pnpm backend seed_plants` |
| 端口被占用 | 停止已有服务；Vite 启用 strictPort，不自动换端口。macOS 可用 `lsof -nP -iTCP:5173 -sTCP:LISTEN` 查看进程 |

源码、配置、依赖清单、锁文件、迁移和 `.env.example` 应提交。`.tools/`、依赖目录、dist、虚拟环境、缓存、日志、真实环境配置、密钥、SQLite、用户上传和 `.qa/` 均由 Git 忽略。
