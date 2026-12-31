# 静态站点模板

一个**零依赖、双语、纯静态**的站点模板：七个示例页面加一个双语 404 页，一套 `site.css`，一条 GitHub Actions 工作流直接发布到 GitHub Pages。在 GitHub 上点 **Use this template** 就能创建属于你自己的站点。

## 特性

- **纯静态**：所有页面都是生成好的 HTML，资源全部使用相对路径，可部署在任意静态托管或子路径下。
- **双语**：中文页面在仓库根目录，英文页面在 `en/`，页头可一键切换；按文档再加一行就能扩展新语言。
- **零第三方依赖**：`tools/build.py` 只用 Python 3 标准库，不装任何包；页面不加载外部字体、图片或统计脚本。
- **布局统一**：页头、导航、正文、侧栏、页脚共用一套骨架和样式。
- **进度看板**：一份 JSON 描述任务、依赖与状态，自动生成首页进度条、依赖图和任务表。
- **自动发布**：推送到默认分支后由 GitHub Actions 构建并发布到 GitHub Pages。

## 快速开始

1. 在 GitHub 仓库页点 **Use this template** → **Create a new repository**（或直接克隆本仓库后删掉 `.git`）。
2. 克隆你的新仓库：

   ```bash
   git clone git@github.com:your-name/your-repo.git
   cd your-repo
   ```

3. 改站点信息：编辑 `i18n/zh-CN.json` 与 `i18n/en.json` 里的 `site_name`、`tagline`、`masthead_desc`、`titles`、`sidebar`、`footer`。
4. 改正文：编辑 `content/zh-CN/` 与 `content/en/` 下各页片段；改进度：编辑 `progress/interfaces.json`。
5. 重新生成页面并预览：

   ```bash
   python3 tools/build.py
   ```

   然后直接打开 `index.html`（中文首页）或 `en/index.html`（英文首页）。
6. 提交并推送，在仓库 **Settings → Pages → Source** 选择 **GitHub Actions**，工作流会自动发布。

> **404 页链接**：`notfound.home_href` 与 `notfound.en_href` 默认是 `/` 和 `/en/`；如果部署在 `https://<用户名>.github.io/<仓库名>/` 这样的项目页下，请把它们改成 `/<仓库名>/` 和 `/<仓库名>/en/`。本模板仓库已按自身地址预填为 `/blogTemplate/` 与 `/blogTemplate/en/`，用模板新建仓库后记得改成你的仓库名。

## 目录结构

| 路径 | 说明 |
| --- | --- |
| `site.css` | 全站公共样式（配色、排版、响应式布局） |
| `tools/build.py` | 静态站点生成脚本，只用 Python 3 标准库 |
| `content/zh-CN/`、`content/en/` | 各页正文片段（`index`、`features`、`download`、`docs`、`roadmap`、`development`、`404`） |
| `i18n/zh-CN.json`、`i18n/en.json` | 站点名称、标语、导航、页头、侧栏、页脚、进度页与 404 链接等公共文字 |
| `progress/interfaces.json` | 进度数据：任务、依赖、状态与子模块 |
| `index.html` 等、`en/` | 构建产物（已提交，克隆后可直接预览） |
| `404.html` | 中英双语 404 页（构建产物） |
| `.github/workflows/build.yml` | GitHub Pages 部署工作流（监听 `main` 与 `sources` 分支） |

## 定制说明

### 改站点名称、标语和页脚

都在 `i18n/<语言>.json` 里，改完重新构建即可：

- `site_name`：页头和 404 页显示的站点名称。
- `tagline`：站点名称旁的标语。
- `masthead_desc`：页头下方的一句话说明。
- `titles`：各页 `<title>`，其中 `{site}` 会自动替换成 `site_name`。
- `sidebar`、`footer`：右侧卡片与页脚，支持直接写 HTML，`{site}` 同样会被替换。
- `notfound.home_href`、`notfound.en_href`：404 页的返回链接；项目页部署填 `/<仓库名>/` 与 `/<仓库名>/en/`（本仓库预填 `/blogTemplate/` 与 `/blogTemplate/en/`）。

### 改页面正文

直接编辑 `content/zh-CN/<页面>.html` 和 `content/en/<页面>.html`，片段里只写正文 HTML，不要写 `<html>`、`<head>` 或导航。主页片段里的 `<!--HOME_PROGRESS-->` 会被替换为进度概览。

### 改进度数据

`progress/interfaces.json` 中每个任务包含：

- `id`：唯一标识，同时用作页面锚点；
- `source`、`target`：进度表里“参考位置”“产出位置”两列；
- `status`：`todo` / `active` / `done`；
- `depends`：依赖的任务 `id` 列表，顺序会自动拓扑排序；
- `name`、`summary`：按语言代码存放的标题和说明；
- `submodules`：子模块列表，每项有 `id` 和按语言存放的 `name`；默认按顺序连边，可用 `depends` 显式指定依赖。

### 增加一种语言

1. 复制 `i18n/zh-CN.json` 为目标语言并翻译；
2. 复制 `content/zh-CN/` 到 `content/<语言代码>/` 并翻译各页片段；
3. 在 `tools/build.py` 的 `LANGS` 表里加一行 `{"code": "<语言代码>", "out": "<语言代码>", "root": "../"}`；
4. 运行 `python3 tools/build.py`。

> 修改 `content/`、`i18n/` 或 `progress/` 后，务必重新运行 `python3 tools/build.py` 并把生成的 HTML 一并提交。工作流在部署前也会自动构建一次。

## English quick start

A dependency-free, bilingual static site template (7 pages + bilingual 404) built with Python 3's standard library and deployed to GitHub Pages by GitHub Actions.

1. Click **Use this template** → **Create a new repository**, then clone your new repository.
2. Edit `i18n/zh-CN.json` / `i18n/en.json` for the site name, tagline, navigation, sidebar and footer.
3. Edit the page bodies in `content/zh-CN/` and `content/en/`, and replace the sample tasks in `progress/interfaces.json`.
4. Run `python3 tools/build.py`, preview `index.html` / `en/index.html`, then commit and push.
5. Set **Settings → Pages → Source** to **GitHub Actions** to publish.
6. The 404 page links default to `/` and `/en/`; for a project page at `https://<user>.github.io/<repo>/`, set `notfound.home_href` / `notfound.en_href` to `/<repo>/` and `/<repo>/en/`. This repository is pre-filled with `/blogTemplate/` and `/blogTemplate/en/`.

## License

本模板仓库以 **CC0 1.0 Universal** 发布，详见 [LICENSE](LICENSE)。基于模板创建的站点内容可自行选择许可。  
This template repository is released under **CC0 1.0 Universal**; see [LICENSE](LICENSE).
