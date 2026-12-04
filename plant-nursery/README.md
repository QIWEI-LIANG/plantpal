# PlantPal 前端

React 19 + Vite 8，使用 JavaScript / JSX，保留中英文和响应式界面。目录为仓库下的 `plant-nursery/`。完整 macOS / Windows 环境配置见[根目录 README](../README.md)。

## 安装与启动

macOS 首次在仓库根目录执行 `pnpm setup:macos`，会一并安装前后端环境。已配置后端或使用 Windows 时，可以单独安装前端：

```sh
# 仓库根目录
pnpm install --frozen-lockfile
pnpm --dir plant-nursery install --frozen-lockfile
```

两个终端分别从仓库根目录运行：

```sh
# 终端 A
pnpm dev:backend
```

```sh
# 终端 B
pnpm dev
```

也可在 `plant-nursery/` 前端目录使用相同命令：一个终端运行 `pnpm dev:backend`，另一个运行 `pnpm dev`。该目录也支持 `pnpm backend`、`pnpm check:backend` 和 `pnpm test:backend`；首次安装的 `pnpm setup:macos` 仍在仓库根目录执行。

打开 http://127.0.0.1:5173/。Vite 将 `/api` 代理到 http://127.0.0.1:8000，前后端必须同时运行；统一使用 `127.0.0.1`，避免 Cookie 分离。无需前端 `.env`，不要混用 npm 锁文件。

启用植物识别时，从仓库根目录用 `PLANTPAL_RECOGNITION_ENABLED=true PLANTPAL_RECOGNITION_DEVICE=cpu pnpm dev:recognition` 启动终端 A。终端 B 仍运行 `pnpm dev`。识别环境与权重的准备步骤见[运行说明](../docs/phase9b_runtime_setup.md)。

新数据库没有普通用户，首次请在前端点击“注册”。登录成功后，右上角会显示账户昵称，才能进入花园、植物、提醒、论坛和好友等页面；未登录时，这些菜单都显示登录表单。Windows 旧账户不会随 Git 克隆迁入，需要复制旧数据库及对应上传文件，详见根目录数据迁移说明。

要求 Node.js `^20.19.0 || ^22.13.0 || >=24`、pnpm `12.9.1`。在 Mac 本机按锁文件安装依赖，不要复制 Windows 的 `node_modules`，因为 Vite / Rolldown 包含平台原生组件。

关闭时按 `Ctrl+C`，下次只需重新启动两个服务，无需安装或初始化。

## 检查和构建

仓库根目录或前端目录均可执行：

```sh
pnpm lint
pnpm build
pnpm preview
```

预览访问 http://127.0.0.1:4173/，也需要 Django；它不是生产部署方案。项目尚未配置独立的前端自动化测试脚本，lint/build 不代表所有页面都经过浏览器回归。`docs/preview-*.png` 为历史原型截图。

2026-11-15 已在 macOS arm64 / Node.js 26.13.1 / pnpm 12.9.1 上通过冻结安装、lint、build，以及首页、模块加载与 `/api` 代理的 HTTP 检查，详见[根目录验证记录](../README.md#macos-验证记录2026-11-15)。

## 源码入口

| 位置                               | 职责                                                       |
| ---------------------------------- | ---------------------------------------------------------- |
| `src/pages/HomePage.jsx`         | 首页；修改首页从这里开始                                   |
| `src/pages/`                     | 我的植物、指南、提醒、好友、论坛、设置、认证与站内提醒     |
| `src/components/`                | 布局、植物卡片、表单、详情、养护确认、逐盆授权、历史和分页 |
| `src/services/api.js`            | fetch、Session Cookie、CSRF、超时与错误                    |
| `src/hooks/`                     | 会话、异步请求、提交及植物数据                             |
| `src/data/`                      | 格式化与语言偏好；不再使用旧演示业务数据                   |
| `src/styles/`                    | global.css、app.css 和 fullstack.css                       |
| `src/App.jsx` / `src/main.jsx` | 页面、视图、弹窗状态及入口                                 |
| `vite.config.js`                 | 开发/预览端口与同源 `/api` 代理                          |

文案使用 `t('中文', 'English')`；格式沿用 `.prettierrc.json` 的无分号、单引号和尾随逗号。业务数据以 Django/SQLite 为准；localStorage 只保存 `plantpal-language`，旧 `plant-pal-v1` 数据不会自动导入账户。

根据 `improve.md`，首页识别入口整张卡片可点击；所有弹窗的标题和关闭按钮固定在顶部，内容独立滚动。植物详情右侧提供红色删除按钮与二次确认，下方可编辑下次检查时间（点击“保存植物资料”生效）；移除了个人盆栽详情中的光照和浇水提示框，指南页仍保留品种知识。

新增/编辑盆栽时可上传或更换 JPG/PNG/WebP 封面（最大 5 MB），也可恢复默认插画。`api.js` 自动区分 JSON 和 FormData；封面通过同源 `/api` 请求取得，并同步显示在首页、植物列表、详情和提醒中。注册增加确认密码，前后端都校验一致性。未来检查安排按时间排序，安排时间与养护结果用不同颜色、较醒目的文字显示。

品种数据位于 `../backend/plants/seed_data.json`。`PlantSpecies` 是品种，`UserPlant` 是具体盆栽；同品种的不同盆栽使用各自 UUID、历史与授权。已有指南应在 Django Admin 编辑，种子命令不会覆盖。

**植物识别**：`IdentifyPage.jsx` 支持预览 JPG、PNG 或 WebP 照片。启用本地识别后，点击“识别植物”提交照片并查看三个品种建议。确认匹配品种后可打开现有养护指南。关闭识别时可继续预览和手动查找品种。详见[植物识别使用说明](../docs/phase9c_user_guide.md)。站内提醒显示在应用内。`docs/preview-*.png` 为原型时期截图。
