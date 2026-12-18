# 圣诞时光树模板

一套可复用的三维圣诞树回忆 H5 模板：选择照片文件夹后，本地自动裁切照片、生成缩略图与大图、挂载到三维冷杉树上，并保留拖拽旋转、轻点预览等交互。

## 目录结构

```text
christmas-tree-template/
├── index.html              # 页面母版
├── generate.py             # 本地生成脚本
├── config.example.txt      # 称呼、日期、副标题示例
├── 展示提示词.md / 提示词.txt # 给 AI 直接使用的生成提示词
├── requirements.txt         # Python 依赖
├── photos/                 # 可选：把照片先放到这里
├── assets/
│   ├── realistic_tree_opt.glb
│   ├── three_r128.js
│   ├── GLTFLoader.js
│   └── 背景与回退素材
└── dist/                   # 生成产物，不入库
```

## 给别人使用的方式

把仓库模板交给对方后，对方只需粘贴 `提示词.txt` 里的提示词，并填写自己的照片文件夹路径；AI 会按模板生成与本项目基本一致的三维圣诞时光树。

## 从仓库获取模板

仓库地址：`https://github.com/jackzhou2225-star/christmas-tree-template`

```powershell
git clone https://github.com/jackzhou2225-star/christmas-tree-template.git
```

也可以直接在仓库页面下载 ZIP 后解压。

## AI 执行要求

收到仓库地址和照片文件夹路径后，先阅读本 README，再执行以下流程：

1. 克隆或下载仓库，进入模板根目录，确认 `index.html`、`generate.py`、`assets/realistic_tree_opt.glb`、`assets/three_r128.js`、`assets/GLTFLoader.js` 存在。
2. 安装 Python 3.10+ 与 `requirements.txt` 依赖。
3. 从照片文件夹选择 8–24 张清晰、自然、构图完整的照片；排除模糊、显胖、状态差、带平台水印或界面元素的照片。
4. 运行 `generate.py` 生成方形缩略图、高清大图和 `dist/index.html`。
5. 保留模板原有三维冷杉树、环形照片挂载、自动旋转、拖拽惯性旋转、轻点大图预览、手机端适配和暖金圣诞视觉；不要改成粒子树、气球树、扁平双片树或低模卡通树。
6. 只替换照片、称呼、日期和副标题；不要残留示例称呼、私人链接或旧照片。
7. 生成后检查所有图片、JS、GLB 资源存在，无裂图、空路径；如直接打开被浏览器拦截三维模型，使用 `python -m http.server 8000 --directory dist` 本地预览。

## 本地生成

1. 安装 Python 3.10 或更高版本，然后安装依赖：

```powershell
pip install -r requirements.txt
```

2. 准备照片：建议 8–24 张，支持 `jpg/jpeg/png/webp/bmp/heic/heif`。

3. 执行生成：

```powershell
python generate.py --photos "D:\照片文件夹"
```

可选参数：

```powershell
python generate.py --photos "D:\照片文件夹" --name "林女士" --date-text "2024.12.24 初见 · 2026 圣诞" --subtitle "把我们的日常，挂成一棵圣诞树"
```

也可以在照片文件夹内新建 `客户信息.txt`：

```text
名称=林女士
日期=2024.12.24 初见 · 2026 圣诞
副标题=把我们的日常，挂成一棵圣诞树
```

4. 打开 `dist/index.html` 预览；如果浏览器拦截三维模型，在 `dist` 目录运行 `python -m http.server 8000 --directory dist`，再访问 `http://localhost:8000`。

## 上线方式

本模板不包含内部发布登录态。生成 `dist/` 后，可选择以下静态托管：

- GitHub Pages：把 `dist/` 作为站点目录推送。
- Vercel / Netlify：导入仓库或上传 `dist/` 目录。
- 自有静态服务器：直接部署 `dist/` 目录。

## 模板边界

- 照片不会进入模板仓库；每次由用户本地照片目录生成。
- 未随模板附带背景音乐；如需音频，应使用有授权的音频文件，并在模板中补充音频元素。
- 生成后请检查手机端预览、照片数量、大图引用和二维码链接。
