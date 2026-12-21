# 命令手册 · v2.0

在仓库根目录运行。以下 PowerShell 变量指向已安装版，示例输入取自仓库。安装脚本会打印实际路径。所有输出请用新名称，工具不覆盖旧成品。节拍从 0 起，MIDI 60 是中央 C，FL 的八度标签可能不同。

```powershell
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$py = Join-Path $base 'fl-remake-env/Scripts/python.exe'
$s = Join-Path $base 'skills/fl-studio-remake/scripts'
```

## 1 · 音频 → MIDI

```powershell
& $py "$s/transcribe.py" input.wav draft --start 6 --seconds 12 --bpm 108 --low 40 --high 88 --threshold 0.55
& $py "$s/transcribe.py" solo.wav lead --bpm 108 --low 40 --high 88 --solo
& $py "$s/fingering.py" lead/notes.mid hand --position 7 --max-fret 22
& $py "$s/guitar.py" hand/tab.json played
```

- 输入为 FFmpeg 可解码的本地文件。默认取前 240 秒，单次最多 600 秒。建议先按乐句截取，保留前后余量。输出 notes.mid 与 analysis.json，秒数相对截取起点，回原曲时加 source_start。
- 不填 BPM 时，仅取前 45 秒的频谱变化估算固定速度，约 60–185 BPM。先用鼓验证半倍与双倍。--offset 是片段内第一拍秒数，控制和弦窗口与量化相位，不裁音。--grid 4 表示四分拍分四份，--strength 0.35 只移动 35% 的偏差。默认不量化。现场变速分段做。
- Basic Pitch ONNX 帧和起音经独立解码。--threshold 默认 0.48，弱音漏掉时下调，泛音太多时逐步升至 0.65–0.70。该参数参与多道门限，frame_score 是帧峰值，不是正确率。--solo 按强度优先筛掉重叠，原候选留在 candidates。复音段勿用它。
- key_candidates 为大小调相关性排序，chords 每两拍匹配一次大小三和弦，缺音显示 ?。不能自动确认七和弦、转位、调式或真实低音。power_fraction 的键是频带下界 Hz，最后一段截至 11025 Hz。单声道分析峰值与 RMS 不能替代整曲 LUFS。
- fingering 用动态规划平衡换弦、品位移动和偏好把位。只接单音、恒速 MIDI。可用 --tuning 38 45 50 55 59 64 测试 Drop D。遇到超音域先核对八度。指法是建议，默认逐音拨弦，连奏须自己标注。

## 2 · 写吉他

```powershell
& $py "$s/guitar.py" examples/shore.json shore
& $py "$s/preview.py" shore/guitar.mid dry.wav
& $py "$s/amp.py" dry.wav wet.wav --drive 7 --room 0.08 --hp 85 --lp 6200
& $py "$s/contour.py" dry.wav bend.csv --start 3.34 --seconds 0.64 --target 71
```

JSON 例子见仓库 examples/shore.json。输出 guitar.mid 和 strokes.json，后者按实际拨弦起点列每根弦。一个轨道对应一根使用过的弦，通道号从低音弦开始。GM program 从 0 编号，27 清音，29 过载。接虚拟乐器时检查程序切换是否改变预设。

| 字段 | 写法 |
|---|---|
| beat / dur / vel | 起点与持续拍数、力度 1–127。下次同弦触弦自动截断前音。 |
| tuning / string / fret | 默认低到高 40 45 50 55 59 64。1 弦最高，0 品空弦，最多 24 品。 |
| art=down 或 up | shape 按低到高写品位，null 表示不扫。ms 是整个扫弦跨度，默认 32。上扫可只回高三弦。 |
| pick / mute | gate 限制闷音长度，默认 0.19 拍。真闷音需要对应采样。 |
| hammer / pull | 检查同弦品位方向，默认减轻再触弦。要听到实际击勾采样请配置音源键位。 |
| bend / slide | semitones 是相对半音，delay 与 arrive 是时值比例。默认发 RPN ±4 和平滑弯音，结束复位。用独立通道接收，避免别的弦一起跑音。 |
| switches | 例 {"mute":24,"hammer":25} 仅示意。按插件手册替换。开关在音前最多 0.04 拍按下，音尾释放。为 bend 或 slide 指定开关后停发模拟弯音。harmonic、slap、pop 也需要插件映射才有相应采样。 |

试听器默认合成拨弦。想用自己的音源，建 bank.json，例如 `{"52":["E3-a.wav","E3-b.wav"],"60":["C4.wav"]}`，路径相对 JSON。运行 `preview.py shore/guitar.mid take.wav --bank bank.json`，最近根音变速移调、同组轮换。采样不自动循环，先裁前导静音，长音用足够长的源。试听器只按本工具的独立通道、RPN 和音符工作，不模拟插件键位。带键位 MIDI 请直接导入音源。

contour 在目标音附近自相关跟踪单声部，约每 10 ms 一行。看 cents_from_target 的起始、到达和保持，低周期性或空值勿强行补弯音。对比干声和过载声，看音量骤降是否发生在效果前。

## 3 · 对照、修改与效果器

```powershell
& $py "$s/audit.py" guide.mid take.mid --tolerance 35 --window 180
& $py "$s/edit.py" take.mid fix.json corrected.mid
& $py "$s/compare.py" ref.wav mix.wav ab.wav --a 14 --b 12.5 --seconds 5 --speed 0.75
& $py "$s/amp.py" dry.wav result.wav --plugin "C:/Plugins/YourAmp.vst3" --list
```

audit 按同音高、最近起点一对一贪心匹配。单位毫秒，正差为慢，超窗列为漏音与多音。另报时值差、短音、同轨同通道同音重叠。快速重复句、键位及有意扫弦要人工判读，优先单轨比较。需要相同起始基准，恒速 MIDI。

fix.json 例 `[{"at":[2,0,1,48],"shift":64,"extend":-12,"velocity":82,"pitch":48}]`。at 依次为零基轨号、原始绝对 tick、零基通道、MIDI 音高。正 shift 推迟，负数提前。此例仅演示人为拖拍。只改普通音符，CC 与弯音不跟随，奏法轨应改源 JSON 再生成。

amp 为离线音频效果宿主，默认高通、过载、低通、短混响及近似 RMS 补偿。只加载可信本地 VST3 效果器。--list 查看参数后改用 --param 参数名=0.5，可重复指定，数值归一化 0–1。插件替换内置过载。不会改动 FL 内已打开的插件，也不代替箱体 IR。先小音量试干湿对比。

## 4 · FL 20 与节奏示例

```powershell
& $py "$s/groove.py" band.mid --style city --bpm 108
& $py "$s/fl20.py" "D:/fl/Data/Templates/Minimal/Basic/Basic.flp" examples/shore.mid Shore.flp root.wav
```

groove 提供 city、rock、club 三个四小节 GM 练习，固定和声与 Shore 对应。鼓在通道 10，Bass 跟随底鼓。与弦轨从同一拍导入，使用多通道 GM 播放器。

fl20 仅测试过 FL Studio 20.8.4 随附的 20.7 Basic 模板结构。提供原装空白四通道模板和中央 C 的 WAV，可按音符轨顺序各给一个 WAV。生成新 FLP，1–32 轨，恒速，保留音高起止力度，按模板 PPQ 取整，写轨名、颜色和混音器路由。打开后选 SONG。保留采样原路径。鼓映射、键位、弯音、CC 和插件预设均不转换，完整吉他表现请用原 MIDI。不要把现有作品当模板。

复现实测可用 `& $py tests/fixture.py fixtures` 在空目录生成 fixtures/root.wav。运行仓库测试前在仓库副本里执行 `& $py fl-studio-remake/scripts/fetch_model.py`，可设 $env:FL_BASIC 为上述模板路径，然后 `& $py tests/test_tools.py`。
