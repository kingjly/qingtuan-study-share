# 青团学堂 · 二年级家庭版

**1.5.1 支持回家自动恢复家庭访问。** 在电脑的家庭设置中记住可信的家庭专用网络，保持学堂运行。离开后自动断开家庭连接，回到原网络和地址时自动恢复。本机可以继续学习。详见[家庭连接](docs/使用指南.md)。

适合二年级孩子和家长共同使用的本地学习网站。学习记录保存在当前 Windows 用户的数据目录中。家长指定任务排在今日列表前面，学校进度和错题帮助安排接下来的内容。孩子也可以自己查课、听读、做题和收集贴纸。

**1.5.0 适配手机和平板手写、语音互动和三科随手查。** 首页进入三科工具箱，练习中可画草稿、说出答案、分步追问。独立小测统一交卷。手机按住说话使用可选的 HTTPS 入口，保留原地址。手写识别、录音转写、AI 对话和云端朗读共用原有密钥，由家长分别开启。请看[手写语音与工具](docs/手写语音与工具.md)、[家庭安全入口](docs/语音安全入口.md)和[盲测说明](docs/手写语音盲测.md)。

**1.4.1 将辅导接入课堂练习、专项、错题和学习简报。** 支持回看提示、按原题组题、保留题库素材、订正复核和按日期安排任务。在电脑的家长中心配置一份 OpenDesign API Key，即可分别使用 DeepSeek V4.1 Flash 和 MiniMax M4。初始保持本地模式。按需开启开放题判定、错题讲解、出题、作业批改与试卷整理。每张图片发送前都需家长核对，学习备份不含密钥或图片。详见[智能辅导指南](docs/智能辅导指南.md)与[验收记录](docs/智能辅导验收.md)。

**1.3 新增跨课专项训练。** 从孩子首页选择语数英 14 类专项，从家长任务页指定题目、预览或换题。在专项学习简报中核对听写与口语，查看复测和设置每日总量。内容沿用 1.2 课程版本。详见[专项训练验收](docs/专项训练验收.md)。

## 第一次使用

从 GitHub 下载的是项目源码。请先按下方「从源码运行」构建网页，或使用已打包的 Windows 版本。教材为统编语文、新苏教数学、译林英语，请先与课本目录核对。

首次启动时，在自己的电脑上设置家长口令和课程进度。默认仅本机访问。需要用手机或平板时，请在自己的家庭网络中开启并配对。可选 AI 辅导由使用者自行配置，未启用时仍可离线学习。

文档中的截图、答题和报告使用演示数据。请勿把学习库、设备授权、密钥、作业照片、个人网络设置或备份提交到仓库。

## 使用 Windows 压缩包

1. 在 Windows x64 电脑上完整解压“青团学堂-Windows-x64.zip”。如果已有解压好的版本，直接打开“青团学堂”文件夹。双击“青团学堂.exe”。请保留同目录中的 `_internal`。
2. 家长第一次在电脑设置口令，进入“课堂进度”，按纸质书分别保存三科学到的课。点“锁定并返回学堂”再交给孩子。
3. 想先复习英语，可以在孩子首页选“期末复习 → 英语 → 上册 → 选单元 → Unit 4 Autumn”。每组可选 5、10 或 15 题，支持综合、基础和挑战。退出后能接着做。
4. 希望平板或手机加入时，电脑端打开“家长中心 → 家庭设置”。在可信家庭专用网络开启家庭访问，扫码并在电脑核对设备上的 6 位数。电脑需要开机。关闭页面后服务会继续运行，在电脑的家庭设置里可停止服务。

**[打开图文指南、三科试听和可搜索的六册目录](家庭使用指南.html)**　·　[文字版](docs/使用指南.md)　·　[验收与测试边界](docs/验收结果.md)　·　[界面截图](docs/design-qa.md)

正常使用无需 Python、Node 或联网下载资源。可用的本机默认地址为 [127.0.0.1:17652](http://127.0.0.1:17652/)，如有端口冲突请使用程序实际打开的地址。每个 Windows 用户有独立数据目录 `%LOCALAPPDATA%\QingtuanStudy`。请用主机的备份功能保存学习记录，再更新程序。应用没有账号找回或云端同步。原家庭入口使用本地 HTTP，只在可信家庭内网开启。程序不会改防火墙、网络类型、路由器或开机启动项。

## 这套课怎么用

[核对教材](docs/plan/教材依据.md)　·　[逐册覆盖](docs/课程覆盖.md)　·　[逐项明细](docs/逐课覆盖.csv)　·　[独立目录](curriculum/baseline/README.md)　·　[使用及许可说明](NOTICE.md)

三段试听可直接在本地播放。[语文《去外婆家》](docs/evidence/chinese.mp3)　·　[数学青团装盒](docs/evidence/math.mp3)　·　[英语 Unit 4 Autumn](docs/evidence/english.mp3)

按统编修订语文、新苏教数学、译林英语 2A 与暂定的八单元 2B 制作。三科上下册共 212 个教学条目，包含单元和专项。每项有预习、复习、练习和拓展。1.2 版共 4,278 道题和活动，其中 3,347 道可判分题包含同类变式和 485 道挑战题。语文另有分课字词表、自查、家长维护的听写单和 16 份单元纸笔练习。下册在 2027 年春拿到实书后，请在“课堂进度”核对目录。可标记差异并暂停该册自动推荐，保留历史。

本版提供配套练习。阅读原文、看课本插图和实物活动需要纸质书和相应材料。音频为预先合成的普通话及英语示范，英语以美式发音为主，个别停顿、轻声和重音请对照老师的示范。跟读由孩子自查和家长当面抽查，自主跟读不要求录音。适用于家庭非商业学习。

**二上专项和闯关**　在“期末复习”选上册，每科有 4 个专项和甲、乙两组。多问题按整题统计，错处可以分开看。第 4、8 页为不带选项的纸笔或口头加练。可直接打印[语文](docs/练习单/语文二上期末闯关.pdf)、[数学](docs/练习单/数学二上期末闯关.pdf)、[英语](docs/练习单/英语二上期末闯关.pdf)。选题说明见[苏州二上资料与题型](docs/苏州二上资料与题型.md)。

直接打印 [语文二上第八单元](docs/练习单/语文二上第八单元练习与核对.pdf)、[二上全册](docs/练习单/语文二上单元练习与核对.pdf) 或 [二下全册](docs/练习单/语文二下单元练习与核对.pdf)。整册前 8 页给孩子，后 8 页供家长核对。

## 从源码运行

以下命令在项目根目录的 Windows PowerShell 中运行。请准备 Python 3.11 x64 和 Node.js 24。仓库内已带题库、插图、笔顺和离线音频。首次安装依赖需要联网。

~~~powershell
npm.cmd --prefix client ci
npm.cmd --prefix client run build
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/dev.py
~~~

如需在自己的电脑上长期使用，可在新终端中执行 `.\.venv\Scripts\python.exe launcher.py`。初次运行会自动打开家长设置。日常使用的记录保存在当前 Windows 用户目录内。

开发时打开 [本机开发版](http://127.0.0.1:8765/)。开发库默认在 `.work/dev`。此入口只监听本机。需要试验完整主机、家庭访问、端口切换或单实例时，用下面的独立演示库。这两个示例都与正式数据分开。

~~~powershell
.\.venv\Scripts\python.exe launcher.py --data-dir .work/demo --port 17663
~~~

网页源码使用 React 19、TypeScript 5.9 和 Vite 7。构建验证使用 Node.js 24 和项目锁文件。只修改网页时执行下列命令。需要热更新时另开终端，在 client 目录运行 `npm.cmd run dev`，保持 scripts/dev.py 在默认端口运行。

~~~powershell
Set-Location client
npm.cmd ci
npm.cmd run build
Set-Location ..
~~~

## 主要代码

| 位置 | 负责的内容 |
| --- | --- |
| client/src/Autumn.tsx、Fields.tsx、curriculum/autumn*.py | 上册题组、多问订正与家庭口头活动 |
| client/src/Child.tsx、Practice.tsx、ui.tsx | 今日任务、课表、期末复习、错题、学习与听读 |
| client/src/Art.tsx、Diagrams.tsx、MathArt.tsx、PictureBook.tsx、Tangram.tsx、Writer.tsx | 本地图例、词图、拨钟、装盒、七巧板和笔顺 |
| client/src/Family.tsx、ParentReport.tsx、Settings.tsx | 进度、任务、报告、抽查和家庭设置 |
| client/src/api.ts、main.tsx | 请求、页面切换、会话和断连重试 |
| school/learning.py、revision.py、reports.py | 选课、任务合并、递进提示、错题、期末复习与统计 |
| launcher.py、school/network.py、web.py、access.py、storage.py | 电脑服务、网络、设备权限、SQLite、升级和恢复 |
| curriculum/、content/、media/ | 编写与核对课程、生成后的课程及发音索引、离线声音 |
| docs/plan/、docs/迭代记录.md | 规划依据、验收标准与五轮交付记录 |

## 验证改动

安装测试工具并按需运行。测试使用隔离数据库。浏览器和页面尺寸检查需要先在 client 下执行过 `npm.cmd ci` 和前端构建。

~~~powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements-test.txt
& $py -m playwright install chromium webkit firefox
& $py scripts/audit.py --audio --play --write
& $py -m pytest tests -q --tb=short
& $py scripts/check_browsers.py
& $py tests/browser_tutor.py chromium
& $py tests/browser_practice_coach.py --engine chromium
& $py tests/browser_coach_links.py chromium
& $py tests/measure.py 320 360 390 768 1024 1366
& $py scripts/guide.py
& $py tests/guide_check.py
~~~

audit 的 `--write` 会更新覆盖报告。check_browsers 将各内核日志和截图写在 `.work/browsers`，可加 `--engine chromium --flow family network` 单独复查。measure 可加 `--engine webkit` 或 `--engine firefox`。二上期末闯关 PDF 通过 `python scripts/workbooks.py` 从固定题组生成。生成后再用 `npm.cmd --prefix client run build` 更新浏览器端打印文件。语文单元纸笔 PDF 通过 `python tests/browser_paper.py` 从实际练习页面生成。指南由 docs/使用指南.md、逐课表、三段课堂示范和截图生成。改动后请重新生成并检查链接。

## 编辑教学内容和发音

1. 对照 curriculum/baseline 中的目录，编辑 curriculum 下相应科目文件。原有教学条目和题目的标识要稳定，尤其注意历史答案与变式的关联。新增或换版内容同步更新目录、来源和预期测试。
2. 在根目录执行 `& $py -m curriculum.build`。生成 content/courses.json 和 content/narration.json。语文读音、数学数字与单位、听音题的显示条件见 curriculum/readout.py 和 core.py。
3. 如改变书写用字，执行 `& $py scripts/strokes.py` 从本机 npm 依赖复制笔顺，再构建网页。检查移除的字和旧音频，将过期文件移出发布目录后再审计。
4. 音频已经随源码提供。只在制作语音时安装 `& $py -m pip install -r requirements-speech.txt`，按 [模型来源与使用说明](NOTICE.md) 将解压后的 kokoro-multi-lang-v1_0、matcha-icefall-zh-baker 两个目录和 vocos-22khz-univ.onnx 放入 .work。模型本身不随包分发。
5. 执行 `& $py scripts/narrate.py` 只生成缺失的文件。发音规则更改后可用 `--force --only '敕勒歌'` 按正则重做，或用 `--force` 重做全部。普通话音节见 content/mandarin.json，英文补充词典见 scripts/pronunciation.txt。重做后请抽听实际文件并重跑测试。

## 打包 Windows x64

先完成前端构建、内容检查和指南生成，再在独立打包环境中执行。打包机使用 Windows 11 x64 与 CPython 3.11.9。程序使用 PyInstaller 文件夹模式，未做商业代码签名。

~~~powershell
python -m venv .work/buildvenv
$build = '.\.work\buildvenv\Scripts\python.exe'
& $build -m pip install -r requirements-build.txt
& $build -m pip check
& $build scripts/licenses.py
& $build scripts/package.py --deliver
& $py tests/frozen.py
& $py scripts/snapshot.py 'v1.5.1/青团学堂-源码.zip'
& $py tests/release_check.py --folder release/v1.5.1 --write
~~~

Windows 成品与源码放在 release/v1.5.1 目录。打包只复制指定资源和文档，排除家庭数据、测试库、开发环境与语音模型。frozen 在两个新目录实际解压并运行刚打好的程序，检查单实例、端口占用、断外网首播、报告、备份与重新启动。release_check 会核对两包共用资源、文档链接、用解压后的源码重建题库并独立启动，校验后写入 SHA256SUMS.txt。再次运行时去掉 `--write` 可比对校验值。如果 release/v1.5.1 里已有同名解压目录，检查程序还会对照成品文件。可在另一个空目录解压 Windows 包后执行 `& $py tests/guide_check.py --root '解压位置\青团学堂'` 核对发行版指南。正式升级请遵循[家庭指南中的备份步骤](docs/使用指南.md)。

