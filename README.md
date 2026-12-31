# 静态站点模板

一个**零依赖、双语、纯静态**的站点模板。只内置两个页面：**首页**和一个展示全部内置样式的 **「CSS效果」** 页；顶部导航、页面列表、站点名称、侧栏卡片、页脚和语言都可以完全自定义。在 GitHub 上点 **Use this template** 就能创建属于你自己的站点。

## 特性

- **纯静态**：所有页面都是生成好的 HTML，资源全部使用相对路径，可部署在任意静态托管或子路径下。
- **顶部导航完全自定义**：`i18n/<语言>.json` 的 `nav` 是一个数组，可任意增删、改名、排序，支持站内页面和任意链接（包括外链和锚点）。
- **页面自由增删**：`site.json` 的 `pages` 列表决定生成哪些页面，支持普通两栏和 `wide` 宽栏（无侧栏）两种布局。
- **侧栏自由配置**：`sidebar` 数组里每张卡片都是 `{ "title", "html" }`，可以增删改，也可以清空隐藏侧栏。
- **多语言自由扩展**：`languages` 列表配置语言代码、显示名称和输出目录，相对路径自动计算。
- **零第三方依赖**：`tools/build.py` 只用 Python 3 标准库；页面不加载外部字体、图片或统计脚本。
- **自动发布**：推送到默认分支后由 GitHub Actions 构建并发布到 GitHub Pages。

## 快速开始

1. 在 GitHub 仓库页点 **Use this template** → **Create a new repository**。
2. 克隆你的新仓库：

   ```bash
   git clone git@github.com:your-name/your-repo.git
   cd your-repo
   ```

3. 改站点信息：编辑 `i18n/zh-CN.json` 与 `i18n/en.json` 里的 `site_name`、`tagline`、`masthead_desc`、`titles`、`nav`、`sidebar`、`footer`。
4. 改正文：编辑 `content/zh-CN/index.html` 与 `content/en/index.html`（模板自带的 `css.html` 是样式展示页，可以保留也可以删除）。
5. 重新生成页面并预览：

   ```bash
   python3 tools/build.py
   ```

   然后直接打开 `index.html`（中文首页）或 `en/index.html`（英文首页）。
6. 提交并推送，在仓库 **Settings → Pages → Source** 选择 **GitHub Actions**，工作流会自动发布。

> **404 页链接**：`notfound.home_href` 与 `notfound.en_href` 默认是 `/` 和 `/en/`，适合部署在用户主页根路径（本仓库部署在 `https://cream-cn.github.io/`）；如果部署在 `https://<用户名>.github.io/<仓库名>/` 这样的项目页下，请改成 `/<仓库名>/` 和 `/<仓库名>/en/`。

## 目录结构

| 路径 | 说明 |
| --- | --- |
| `site.json` | 站点配置：`languages` 语言列表、`pages` 页面列表（含 `wide` 布局开关） |
| `i18n/zh-CN.json`、`i18n/en.json` | 站点名称、标语、页面标题、顶部导航、侧栏卡片、页脚、404 链接 |
| `content/zh-CN/`、`content/en/` | 各页正文片段：`index.html`、`css.html`、`404.html` |
| `tools/build.py` | 静态站点生成脚本，只用 Python 3 标准库 |
| `site.css` | 全站公共样式（配色、排版、响应式布局） |
| `index.html`、`css.html`、`en/` | 构建产物（已提交，克隆后可直接预览） |
| `404.html` | 中英双语 404 页（构建产物） |
| `.github/workflows/build.yml` | GitHub Pages 部署工作流（监听 `main` 与 `sources` 分支） |

## 自定义指南

### 顶部导航

顶部导航来自 `i18n/<语言>.json` 里的 `nav` 数组，每个语言单独配置、互不影响：

```json
"nav": [
  { "title": "首页", "page": "index" },
  { "title": "CSS效果", "page": "css" },
  { "title": "GitHub", "href": "https://github.com/your-name/your-repo" }
]
```

- `title`：菜单显示文字（必填）。
- `page`：站内页面 id，链接到 `<page>.html`，会自动加上当前语言的路径前缀。
- `href`：任意链接。站内相对路径会自动加上当前语言的路径前缀；`http://`、`https://`、`//`、`/`、`#`、`mailto:` 开头的地址原样输出。
- 当前页面对应的菜单项会自动高亮；列表的项数、顺序和文字可以任意修改。

### 添加或删除页面

`site.json` 的 `pages` 列表决定生成哪些页面：

```json
"pages": [
  { "id": "index", "wide": false },
  { "id": "css", "wide": true },
  { "id": "about", "wide": false }
]
```

新增页面 `about` 需要四步：

1. 在 `site.json` 的 `pages` 里加上 `{ "id": "about", "wide": false }`；
2. 在每个 `content/<语言>/` 下新建 `about.html` 写正文片段；
3. 在每个 `i18n/<语言>.json` 的 `titles` 里加上 `"about": "关于 - {site}"`；
4. 在需要显示它的语言的 `nav` 里加上导航项，然后重新构建。

删除页面时把以上几处删掉，并手动删除旧的生成文件（例如 `about.html`、`en/about.html`）。  
`wide: true` 的页面使用宽栏布局、不显示侧栏；`wide: false` 的页面显示侧栏（侧栏为空时自动变为宽栏）。

### 侧栏卡片

侧栏来自 `i18n/<语言>.json` 的 `sidebar` 数组，每一项是一张卡片：

```json
"sidebar": [
  { "title": "站点信息", "html": "<p>这里写你的介绍。</p>" },
  { "title": "友情链接", "html": "<ul><li><a href=\"https://example.com/\">示例</a></li></ul>" }
]
```

- `title` 是卡片标题，`html` 是卡片正文（支持直接写 HTML）。
- 可以增加、删除、调整顺序；把 `sidebar` 设为 `[]` 会隐藏侧栏，正文自动使用宽栏布局。
- 侧栏只出现在 `wide: false` 的页面上。

### 站点名称、标题和页脚

都在 `i18n/<语言>.json` 里，改完重新构建即可：

- `site_name`：页头和 404 页显示的站点名称。
- `tagline`：站点名称旁的标语。
- `masthead_desc`：页头下方的一句话说明。
- `titles`：各页 `<title>`，其中 `{site}` 会自动替换成 `site_name`。
- `footer`：页脚的 `copy`、`disclaimer`、`credit` 三段文字，支持 HTML，`{site}` 同样会被替换。
- `notfound.home_href`、`notfound.en_href`：404 页的返回链接。

### 添加一种语言

1. 在 `site.json` 的 `languages` 里加一项，例如 `{ "code": "ja", "name": "日本語", "out": "ja" }`。

   - `out` 为空字符串时页面写到仓库根目录（默认语言）；
   - 其他值写到对应子目录，脚本会自动计算相对路径前缀；
   - `name` 是页头语言切换栏里显示的名称。

2. 复制 `i18n/zh-CN.json` 为 `i18n/ja.json` 并翻译；
3. 复制 `content/zh-CN/` 到 `content/ja/` 并翻译各页片段（包括可选的 `404.html`）；
4. 运行 `python3 tools/build.py`。

`.html` 页面里用到的样式都来自 `site.css`，新增页面不需要额外 CSS。所有内置样式和组件的示例都在「CSS效果」页（`content/zh-CN/css.html`）里。

> 修改 `site.json`、`i18n/` 或 `content/` 后，务必重新运行 `python3 tools/build.py` 并把生成的 HTML 一并提交。工作流在部署前也会自动构建一次；构建脚本不会自动删除已移除页面留下的旧 HTML，需要手动清理。

## English quick start

A dependency-free, bilingual static site template. Built in: a **Home** page and a **CSS Demo** page that showcases every built-in style. The top navigation, page list, site name, sidebar cards, footer and languages are all editable in config files.

1. Click **Use this template** → **Create a new repository**, then clone your new repository.
2. Edit `i18n/zh-CN.json` / `i18n/en.json` for the site name, tagline, page titles, `nav` array, `sidebar` cards and footer.
3. Edit the page bodies in `content/zh-CN/` and `content/en/` (`index.html`, plus the optional `css.html` showcase page).
4. Add or remove pages in `site.json` (`pages`: `{"id": "...", "wide": false}`); add a fragment in `content/<lang>/`, a title in `i18n/<lang>.json` and a `nav` entry. A `nav` item is `{"title": "...", "page": "<page id>"}` or `{"title": "...", "href": "..."}`.
5. Run `python3 tools/build.py`, preview `index.html` / `en/index.html`, then commit and push.
6. Set **Settings → Pages → Source** to **GitHub Actions** to publish. This repository is deployed at the user-site root `https://cream-cn.github.io/`, so `notfound.home_href` / `notfound.en_href` are pre-filled with `/` and `/en/`; for a project page set them to `/<repo>/` and `/<repo>/en/`.
7. To add a language, append `{ "code": "<code>", "name": "<display name>", "out": "<dir, or empty for root>" }` to `site.json`, add `i18n/<code>.json` and copy `content/zh-CN/` to `content/<code>/`.

## License

本模板仓库以 **CC0 1.0 Universal** 发布，详见 [LICENSE](LICENSE)。基于模板创建的站点内容可自行选择许可。  
This template repository is released under **CC0 1.0 Universal**; see [LICENSE](LICENSE).
