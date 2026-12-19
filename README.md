# MEDIA STREET — Personal Newsstand & Media Scape

一个零第三方订阅、部署在 GitHub Pages 上的个人报刊亭与媒介阶层展示页面。通过 GitHub Actions 每天早晚自动抓取你订阅的四层英文媒体 RSS，生成静态 `data/feeds.json` 供前端毫秒级加载。

## 目录结构

```text
media-street/
├── index.html                      # 报刊亭主页面（优先读取 ./data/feeds.json）
├── data/
│   └── feeds.json                  # 初始种子数据，后续由 GitHub Actions 自动更新
├── scripts/
│   └── fetch_feeds.py              # RSS 抓取、配图/播客音频提取与容错脚本
├── .github/
│   └── workflows/
│       └── update-feeds.yml        # 定时抓取配置（每天东八区 06:30 & 18:30）
└── README.md
```

## 3 分钟部署到 GitHub Pages

1. **新建公开仓库（Public）：** 在 GitHub 新建一个仓库（例如 `media-street`）。
2. **上传文件：** 解压本压缩包后，将 `media-street/` 里的所有文件（**注意包含隐藏文件夹 `.github/`**）推送或上传到仓库的 `main` 分支根目录。
   - 推荐本地命令行推送（避免网页端漏传隐藏目录 `.github`）：
     ```bash
     cd media-street
     git init -b main
     git add .
     git commit -m "init media street newsstand"
     git remote add origin https://github.com/<你的用户名>/media-street.git
     git push -u origin main
     ```
3. **开启 GitHub Pages：** 进入仓库 `Settings → Pages`，Source 选择 `Deploy from a branch`，Branch 选 `main` / `/ (root)`，点击 `Save`。
4. **确认 Actions 写入权限：** 进入 `Settings → Actions → General`，底部 `Workflow permissions` 确认选中 **Read and write permissions** 并保存。
5. **手动触发首次抓取：** 进入仓库顶部 `Actions → Update Newsstand Feeds → Run workflow`。等待约 30 秒任务变绿，打开你的 `https://<你的用户名>.github.io/media-street/` 即可看到最新真实文章与播客。

## 如何增删订阅源

编辑 `scripts/fetch_feeds.py` 顶部的 `FEEDS` 列表，提交后重新运行一次 Actions 即可。
