# FL Studio 扒谱与编曲 · Codex Skill

> 一段吉他听起来总慢半拍，先别急着把它往前拖。

做《我的角色》时，前奏和尾奏的同一个音反复被听成拖拍，间奏却很稳。把三段放在一起，再单独听另一把节奏吉他，才有办法判断该改哪一轨。这个项目把 **11 首歌**里反复遇到的编曲问题整理成 Codex 可以执行的工作流程，附一个本地慢速 A/B 试听工具。

[快速开始](#快速开始) · [11 首复盘](fl-studio-remake/references/cases.md) · [分轨排查](fl-studio-remake/references/arrangement.md) · [技能入口](fl-studio-remake/SKILL.md)

## 能做什么

| 场景 | 重点检查 |
|---|---|
| 演唱会扒谱 | 现场速度漂移、乐器进出、观众合唱、鼓加花和副歌落点 |
| 吉他 MIDI | 同弦连奏、扫弦方向、闷音疏密、推弦目标与失真均匀度 |
| 钢琴与弦乐 | 踏板换气、内声碰撞、铺底断层和人声音区 |
| DJ 与 City Pop | 底鼓和贝斯的关系、切分、转调及段落能量 |
| 已有工程返修 | 根据截图定位小节，保留满意的版本，复查重复句和采样依赖 |

## 快速开始

需要支持 Skills 的 Codex。直接操作工程还需要可用的 FL Studio、相应音源和桌面操作能力。仅运行试听工具需要 Python 3.9+ 和 PATH 中的 FFmpeg，无需安装 Python 第三方包。

下载仓库并解压，在含有本 README 的目录中运行 PowerShell。也可以手动复制同名技能目录。

```powershell
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skills = Join-Path $base 'skills'
New-Item -ItemType Directory -Force -Path $skills | Out-Null
if (Test-Path "$skills/fl-studio-remake") { throw '已有同名技能，请先核对版本' }
Copy-Item -Recurse -LiteralPath ./fl-studio-remake -Destination $skills
```

重新打开 Codex 会话，提供你有权使用的音频或工程，然后试试下面的指令。

### 复刻现场版

> $fl-studio-remake 以现场版为准，录音室版只帮助辨音。先标速度和和弦，吉他自己写 MIDI。检查每次进副歌前后两小节，保存可编辑工程，不导出成品。

### 修一段吉他

> $fl-studio-remake 前奏第 3 小节的 D6 慢，间奏正常。比较三遍同句，把节奏吉他静音再听一次。只修改确认错位的声部，告诉我改了哪个音。

### 改编一段副歌

> $fl-studio-remake 从最后一遍副歌开始做 City Pop，保留原唱到尾音。先把鼓和 slap 贝斯的律动做稳，再安排电钢与铃声。保留完整收尾。

## 慢速 A/B 试听

原曲 14 秒和工程 12.5 秒如果对应同一拍，可这样生成一段对照音频。

```powershell
python ./fl-studio-remake/scripts/compare.py ref.wav mix.wav check.wav --a 14 --b 12.5 --seconds 5 --speed 0.75
```

先听原曲，再隔半秒听工程。每段取原速 5 秒，以 0.75 倍速播放并保持音高。输出为 48 kHz 双声道 WAV，已有文件不会被覆盖。将速度改为 1 并换个输出文件名，可检查正常速度下的律动。工具不上传音频，也不自动校准起点。

## 适用边界

这是编曲工作流和辅助脚本。它不包含 FL Studio、商业插件、歌曲分轨或现成工程。能否直接编辑、试听和保存取决于本机工具。案例是制作反馈，未做盲听评分。无法监听时应明确告知，不以波形检查替代听感。

## 反馈与贡献

欢迎在 Issue 中提供可复现的小节范围、预期听感、实际偏差、FL 版本及复查方法。提交示例请使用自制测试音或有权公开的素材，避免上传私人路径和商业采样。

## 许可

本仓库原创脚本和文档采用 [MIT 许可证](LICENSE)。曲名和参考链接仅用于说明案例，相关作品权利归各自权利人所有。
