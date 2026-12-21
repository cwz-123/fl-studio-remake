# FL Studio 扒谱与编曲

[English](README.en.md) · [命令手册](fl-studio-remake/references/tools.md) · [11 首歌复盘](fl-studio-remake/references/cases.md) · [测试记录](docs/validation.md) · [更新日志](CHANGELOG.md)

**把录音变成能改的 MIDI，再把音符写成吉他手能检查的弦位和奏法。** 这是一套中文 Codex Skill 和可独立运行的 Python 工具。音频在本地处理。没有 FL Studio 也可以扒谱、编辑 MIDI、检查拖拍和试听。

一段吉他听起来慢半拍，该拖动哪条轨？做《我的角色》时，头尾的同一句总有一个音显慢，间奏却很稳。把三遍主音对齐，再把节奏吉他静音，才有办法区分主音起点、另一把琴的重拍和采样前导。这也是整套工具的出发点。

## 先听 19 秒

[▶ 同一段吉他的两种弹法 MP3](examples/compare.mp3) · [过载试听 MP3](examples/drive.mp3) · [下载六弦 MIDI](examples/shore.mid) · [查看指法 JSON](examples/shore.json)

原创练习《Shore》，108 BPM。先听 9 秒强制对齐、力度相同的版本，静音半秒后再听上下扫弦、轻重和连奏。使用合成拨弦便于比较起音，不含商业采样或原曲。过载试听单独演示效果链。

![在 FL Studio 20 打开脚本生成的 Shore 工程，六根弦按轨道分色](docs/shore.png)

*实机截图 · FL Studio 20.8.4。六个 Pattern、39 个音符。FLP 草稿用于检查布局，推弦和控制器请使用 MIDI。*

## 工作流程

```mermaid
flowchart LR
    A[本地音频] --> B[音符与和弦候选]
    B --> C[慢放和节拍复核]
    C --> D[单音指法规划]
    D --> E[手标扫弦与击勾弦]
    E --> F[六弦 MIDI]
    F --> G[监听和分轨检查]
    G -->|局部修正| E
    G --> H[FL 工程]
```

| 要解决的问题 | 工具 | 输出 |
|---|---|---|
| 从录音找音符、速度和和弦 | transcribe | MIDI、起止秒数、音高、强度、调性与频谱候选 |
| 独奏在哪根弦弹 | fingering | 考虑换弦与把位移动的指法 JSON |
| 扫弦像齐奏，推弦跑音 | guitar、contour | 逐弦 MIDI、奏法表、音高偏差曲线 CSV |
| 音色过尖或过闷 | preview、amp | 合成或自备轮换采样试听、离线 VST3 处理 |
| 几个音慢，整段不能移动 | audit、edit、compare | 毫秒差、局部修订 MIDI、慢速 A/B |
| 练习贝斯跟鼓、主副歌层次 | groove | [City Pop](examples/city.mid) · [Rock](examples/rock.mid) · [Club](examples/club.mid) |
| 从 MIDI 建播放列表 | fl20 | 本地模板生成的分色 FLP 采样器草稿 |

## Windows 一键安装

准备 Python 3.10+ 和 PATH 中的 FFmpeg。实测 Windows、Python 3.12、CPU。下载 [源码 ZIP](https://github.com/cwz-123/fl-studio-remake/archive/refs/heads/main.zip) 解压，在含 install.ps1 的目录打开 PowerShell。

```powershell
./install.ps1
```

脚本创建独立 Python 环境、安装依赖并校验模型 SHA-256。已有旧版时先备份自定义修改，再运行 `./install.ps1 -Update`。Python 命令指向商店时用 `-Python '实际的python.exe完整路径'`。重开 Codex 会话即可使用。无需 GitHub 令牌。

## 不用 Codex，直接跑一个完整例子

在仓库根目录执行。以下命令使用上一步安装的解释器，从原创指法生成 MIDI、渲染试听、反向扒谱并检查偏差。再次执行请更换输出路径。

```powershell
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$py = Join-Path $base 'fl-remake-env/Scripts/python.exe'
$s = Join-Path $base 'skills/fl-studio-remake/scripts'
& $py "$s/guitar.py" examples/shore.json played
& $py "$s/preview.py" played/guitar.mid dry.wav
& $py "$s/transcribe.py" dry.wav draft --bpm 108 --low 40 --high 84
& $py "$s/audit.py" played/guitar.mid draft/notes.mid --window 75
```

换成自己的独奏时，用 `--solo` 输出单声部，再用 fingering 规划指板。扫弦请保留复音。详见 [参数、插件与 FL 模板](fl-studio-remake/references/tools.md)。

## 给 Codex 的三种任务

> $fl-studio-remake 按现场版扒谱，录音室版只辅助辨音。先列速度锚点、和弦和每段乐器，吉他自己写 MIDI，保存可编辑工程。

> $fl-studio-remake 第三小节 D6 听着慢。间奏这一句是准的，先比较起音，再静音第二把吉他验证。只改确认错位的音。

> $fl-studio-remake 只做最后一次升调副歌到尾音，改成 City Pop。底鼓落在第一拍、第二拍后半和第三拍，让 slap 贝斯跟鼓走。

## 实测与限制

9 项本机测试通过。合成单音 16/16，指定速度和门限的三和弦 4/4。另用本地清音吉他采样渲染 39 音练习，门限 0.70 下命中 36 个、漏 3 个、多 6 个。**这组结果只描述一个短样例，不代表商业混音的识别率。** [方法与失败例](docs/validation.md)

- 自动扒谱输出候选，不分离人声、不推断每种真实奏法。演唱会速度变化、鼓、人声和高增益吉他会干扰判断。
- FLP 生成依赖特定 FL 20 空白模板。效果器控制为本地离线宿主，不会遥控 FL 已打开的插件窗口。
- [乐器排查](fl-studio-remake/references/arrangement.md) · [风格、混音与音源](fl-studio-remake/references/production.md) · [技能入口](fl-studio-remake/SKILL.md)

## 常见问题

**为什么 120 BPM 变成 60？** 连续一秒换一次和弦时，重音可能被当成一拍。用鼓确认后传入 --bpm 120。

**为什么吉他多了很多音？** 缩小音域、提高门限并和原音交替听。失真泛音、推弦经过音和再触弦都可能被写成新音。

**为什么推弦带着其他弦一起跑？** 确认音源接收独立通道，设置相同的弯音范围。单通道插件可分轨加载实例。

**为什么打开工程只听到一根弦？** 切到 SONG，确认采样路径和每轨路由。检查完整奏法时使用 MIDI。

## 路线图、反馈与许可

下一步优先做变速拍点图、重复乐句对齐和更大规模的盲测。欢迎通过 [Issues](https://github.com/cwz-123/fl-studio-remake/issues) 提供可复现小节、预期与实际偏差、版本和自制短样。不要上传私有分轨、商业采样或账号信息。

原创代码与文档使用 [MIT](LICENSE)。模型来自 [Spotify Basic Pitch](https://github.com/spotify/basic-pitch)，离线效果使用 [Pedalboard](https://github.com/spotify/pedalboard)，相关依赖和素材各自遵循上游许可。仓库不附模型、FL 模板、插件或原曲。
