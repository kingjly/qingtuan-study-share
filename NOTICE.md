# 青团学堂的内容、声音与第三方资源

本项目供家庭在本地开展非商业学习。不要连同语音、习字数据和第三方组件对外售卖或开设公网服务。计划改变使用范围时请先逐项核对授权。

## 教学内容

- [教材核对依据](docs/plan/教材依据.md)列出国家智慧教育平台、人教社、江苏地方备课平台和苏州学校的公开资料。[分册目录](curriculum/baseline/README.md)说明每册如何计数，含分篇、练习与专项栏目。目录按 2026 年 12 月 26 日可核对的内容整理。下册尚待对照 2027 年春季发放的实书。
- 1.1 的语文分课数据按[公开上册附表](https://www.leuvenchineseschool.org/downloads/grade2-upper-textbook.pdf#page=113)及[公开下册附表](https://www.leuvenchineseschool.org/downloads/grade2-lower-textbook.pdf#page=118)校对，参看[人教社关于识写教学的介绍](https://www.pep.com.cn/bks/xxyw/jzjd/202505/t20250524_2000279.shtml)。组词提示、纸笔练习和核对示例为配套编写。老师指定默写内容只由家长维护。
- 课程中的大部分题面、讲解、图例、练读节拍、故事情境和操作任务为本平台配套创作。课题和单元名用于对齐课堂。古诗采用古典作品原文，作者随篇显示。课文、歌谣和插图如要求“翻到课本”，请使用家中教科书。包中未放入教科书扫描件、整册课文、出版社录音或配套练习册。
- 交叉核对过苏州的[换版安排](https://www.suzhou.gov.cn/szsrmzf/mszx/202508/8e920bf1020b41bdb63770514b4feb63.shtml)、[二上英语 Autumn](https://wjszxx.wujiang.edu.cn/2024_01/03_08/content-124659.html)和[二下英语 Summer](https://hgycxx.wujiang.edu.cn/2026_05/20_16/content-172308.html)。另用[二上数学分课资料](https://www.yuntaigo.com/weixin/bookInfo4Weixin.action?bookID=7013779)、[上册英语分项资料](https://yyld.51jiaoxi.com/ershang/njylb_danyuan012.html)、[下册英语分项资料](https://yyld.51jiaoxi.com/erxia/njylb_danyuan012.html)和[语文教学资料](https://zy.21cnjy.com/26261262)辅助辨别学习主题。家中课本与任一目录有差异，请先在“课堂进度”标记并按内容选课。
- 网页上的青团、小船、水巷、学科和题目插图由本项目绘制。图标使用 [Lucide](https://lucide.dev/license)。没有调用外部字体或图床。
- 1.5 的课内字词读音、配套例词与本地合成音频索引见 content/toolbox.json。
- [Hanzi Writer](https://hanziwriter.org/) 播放笔顺。[Hanzi Writer Data](https://github.com/chanind/hanzi-writer-data) 来源于 Make Me a Hanzi。按课内及配套组词选取未修改的单字 JSON，按 Unicode 十进制码位命名。字形数据的原始许可为 [Arphic Public License](tools/licenses/hanzi-writer-data.txt)。不同字形及笔顺示意请结合课堂示范核对。

## 发音与读题

本机直接播放预先制作的 MP3。示范材料离线播放。1.5 另设可选的手写识别、录音转写、题内对话和云端朗读，由家长在主机分别开启，详见[手写语音与工具](docs/手写语音与工具.md)。英语试听主要采用美式发音。语文拼音、轻声、连读和英语重音以课本及老师示范为准，合成音在弱读、断句和韵律上可能有偏差。已做自动检查和部分试听，未做逐句教师审音。

- 工具使用 [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)。普通话来自 [Matcha Baker 中文模型](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/matcha-icefall-zh-baker.tar.bz2) 与 [Vocos](https://github.com/gemelo-ai/vocos) 的[语音解码模型](https://github.com/k2-fsa/sherpa-onnx/releases/download/vocoder-models/vocos-22khz-univ.onnx)。训练数据的提供方和非商用说明见随包[原模型说明](tools/licenses/matcha-icefall-zh-baker.txt)。
- 英语采用 [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) 的[多语言 v1.0 导出包](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-multi-lang-v1_0.tar.bz2)。[原模型许可](tools/licenses/kokoro-multi-lang-v1_0.txt)随附。英语句子和选项按词典校验，听辨题在作答之前隐藏目标词。
- 普通话稿用 [pypinyin](https://github.com/mozillazg/python-pinyin) 辅助注音，人工规则处理课文词语、古诗、读数字与多音字。参考[汉典“敕勒”](https://zdic.net/hans/%E6%95%95%E5%8B%92)、[汉典“场景”](https://zdic.net/hans/%E5%9C%BA%E6%99%AF)和[《寒号鸟》教学材料](https://zy.21cnjy.com/12721349)。纸笔听写与课堂抽查需要本人参与。
- 源码中的 content/narration.json 记录每段声音的语言和文稿。content/mandarin.json 记录合成用的普通话音节。有些轻声音节用相应本调合成，避免模型漏读或错读。scripts/pronunciation.txt 为补充的英语词典。scripts/narrate.py 使用 lameenc 转成 MP3。发行版只需要预制的音频文件。

## 程序

网页使用 React、React DOM、Vite 及其依赖。Windows 主机使用 Python 3.11、FastAPI、Starlette、Pydantic、Uvicorn、h11、qrcode、pywin32 等。附带的 Python 运行库包含其所用的 OpenSSL 等组件。[SQLite](https://sqlite.org/copyright.html) 用于本地学习记录。应用通过 [PyInstaller](https://pyinstaller.org/en/stable/license.html) 以文件夹形式打包，未修改其引导程序。

可选的家庭 HTTPS 入口使用 [cryptography](https://cryptography.io/) 在本机签发证书。构建依赖还包括 cffi 与 pycparser。

[版本与许可文件索引](tools/licenses/README.md)保留了构建使用的原始许可文本。元数据、脚本和测试用的开源包各自遵循上游许可。开发用模型、浏览器、Python 虚拟环境和第三方软件源文件缓存均不随本应用交付。

二年级上册新增专项题、综合闯关与打印加练为家庭自编配套内容。公开作业、课堂记录与复习卷用于核对教材和题型。详见[资料与题型说明](docs/苏州二上资料与题型.md)。

