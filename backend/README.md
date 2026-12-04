# PlantPal 后端

Django 5.2.18 + Django REST Framework 3.18.3 + SQLite，使用 Python 3.11。目录为仓库下的 `backend/`，支持 macOS 与 Windows。完整安装、环境变量、功能限制和数据维护见[根目录 README](../README.md)。

## macOS 首次安装

从仓库根目录执行一键配置：

```sh
cd ~/Documents/GitHub/plantpal
pnpm setup:macos
```

脚本下载项目专用 Python 3.11，创建 `backend/.venv`，安装锁定依赖，创建缺失的 `.env`、生成缺失密钥，并执行迁移和品种初始化。系统 Python 3.9 只用于安装引导工具，不运行 Django。已有非空密钥、配置和业务数据会保留；不创建管理员。

已有自己安装的 Python 3.11 时，可以手动安装后端：

```sh
# 仓库根目录；仅在 .venv 不存在时创建
python3.11 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements-lock.txt
pnpm init:backend
```

Windows 使用 `py -3.11 -m venv backend/.venv` 和 `.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-lock.txt`，随后同样执行 `pnpm init:backend`。跨系统或移动目录后重建环境，不复用 Windows 的虚拟环境；保留 `.env`、数据库和 `media/`。

## 启动与管理

以下命令均在仓库根目录执行，macOS / Windows 相同，无需激活环境：

```sh
pnpm dev:backend
# 可选：另开终端，交互创建自己的管理员
pnpm backend createsuperuser
```

API：http://127.0.0.1:8000/api/species/；Admin：http://127.0.0.1:8000/admin/。前端通过 Vite 的 `/api` 同源代理访问，另一个终端运行 `pnpm dev`。按 `Ctrl+C` 停止，下次只需重新启动。

`pnpm backend` 将参数传给 Django `manage.py`，自动选择 macOS 的 `.venv/bin/python` 或 Windows 的 `.venv/Scripts/python.exe`，并固定工作目录为 backend。

## Django 管理员登录

当前 Mac 上手动创建的**本地开发管理员**：

| 项目 | 信息 |
| --- | --- |
| 登录地址 | http://127.0.0.1:8000/admin/ |
| 用户名 | `admin` |
| 密码 | `123456` |

登录步骤：

1. 在项目根目录执行 `pnpm dev:backend`，保持终端运行；服务已启动时无需重复执行。
2. 浏览器打开 http://127.0.0.1:8000/admin/。
3. 输入上述账号密码，点击 **Log in**。进入 **Users** 管理用户，或选择植物、论坛等数据表。

只打开后台无需启动 Vite。上述账号不是项目自动生成的默认账号，更换数据库后使用该数据库中的实际管理员。普通前端账户不会自动拥有后台权限。

如尚未创建管理员，在项目根目录执行 `pnpm backend createsuperuser`；如已有 admin 但忘记密码，执行 `pnpm backend changepassword admin`，按提示输入新密码。终端不会显示密码字符。

完整启动说明和数据库迁移区别见[根目录后台文档](../README.md#django-管理后台)。Windows 旧账号需要迁移旧数据库才会显示，执行 `migrate` 不会自动导入旧账号。

## 数据库与配置

用户、品种、个人盆栽、养护记录、授权、好友、帖子、点赞、提醒和反馈通过 Django ORM 持久化到 SQLite，无需独立数据库服务。

- 默认数据库：`backend/db.sqlite3`；配置见 [`config/settings.py`](config/settings.py)。
- `backend/.env` 的 `DJANGO_DB_NAME` 可覆盖路径，相对路径以 backend 为基准；复制 Windows 配置后应去掉旧盘符路径。
- `pnpm init:backend` 自动创建缺失配置并初始化数据库；已有数据库更新代码后执行 `pnpm backend migrate`，不要删除数据库。
- `.env` 不提交，已有 `DJANGO_SECRET_KEY` 保持稳定；进程环境变量优先于文件。
- 备份与恢复时停止服务，将实际数据库、`media/` 和单独保管的 `.env` 一起保留。仅克隆 Git 不包含旧机器的本地数据。

业务表、实际路径查询、完整性检查及恢复步骤见[数据库文档](../README.md#数据库已接入-sqlite)。

## 文件职责

- `accounts/`：自定义用户、注册/登录、资料与 Session/CSRF；匿名写请求也验证 CSRF。
- `plants/`：品种、盆栽 UUID、养护记录、逐盆授权和撤销，含测试与种子命令。
- `community/`：好友、帖子、点赞、站内提醒和反馈。
- `config/`：环境加载、数据库、路由、分页和统一错误响应。
- 各应用 `migrations/`：必须提交的模型历史；`requirements-lock.txt` 固定直接及间接依赖。

`seed_plants` 读取 `plants/seed_data.json`，按唯一 slug 仅补充缺失品种，不覆盖管理员编辑，不生成用户业务数据。已有指南在 Admin 中编辑。养护记录和下次检查时间在同一事务保存。好友关系不自动赋予植物权限，授权撤销在下一次 API 请求时生效。

注册需要 `password_confirm` 与 `password` 一致。主人可修改盆栽 `next_check_at`（带时区的 ISO 时间），提醒按该时间计算；下次记录养护后仍按 2/24 小时规则重新安排。

盆栽创建/编辑接口支持 multipart 的 `cover` 图片字段，JSON `cover: null` 可移除。Pillow 13.0.0 校验 JPG/PNG/WebP（最大 5 MB、2500 万像素），统一方向、去除元数据并保存为最长边不超过 2000 像素的 JPEG。文件保存在 `media/plant-covers/`，备份时需与数据库一起保存。`GET /api/plants/{id}/cover/` 检查主人/有效代管权限，不公开媒体目录；更换、移除或删除盆栽后清理旧封面。

## 检查与测试

在仓库根目录执行：

```sh
pnpm check:backend
pnpm backend makemigrations --check --dry-run
pnpm backend migrate --check
pnpm test:backend --verbosity 2
```

macOS 依赖检查：

```sh
backend/.venv/bin/python -m pip check
```

也可在 backend 目录直接用 `.venv/bin/python manage.py <命令>`；Windows 则使用 `.venv\Scripts\python.exe`。

测试使用独立测试数据库和临时媒体目录，覆盖账户、植物、养护、授权、封面上传及格式/大小限制、读取与修改权限、撤权、文件清理、检查时间与时区、注册确认密码。

2026-11-15 在 macOS arm64 / Python 3.11.18 上通过全部 30 项测试、迁移与依赖检查，以及实际 HTTP 会话和植物持久化验证；完整环境见[根目录验证记录](../README.md#macos-验证记录2026-11-15)。

当前支持植物封面上传和可选的本地植物识别 API。识别默认关闭，使用独立 Python 环境，启动和验证步骤见[识别后端运行说明](../docs/phase9b_runtime_setup.md)。虚拟环境、实际环境变量、数据库、用户文件和迁移备份不提交 Git。
