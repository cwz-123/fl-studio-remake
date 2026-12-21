# FL Studio Remake

[中文](README.md) · [Validation](docs/validation.md) · [CLI reference in Chinese](fl-studio-remake/references/tools.md)

A local transcription and guitar arrangement toolkit with an optional Codex Skill. Start with note candidates, plan a playable string assignment, mark articulations and check actual timing. No DAW is required for the Python tools.

[Listen to the A/B demo](examples/compare.mp3) · [MIDI](examples/shore.mid) · [Tab source](examples/shore.json)

![Six strings in FL Studio 20](docs/shore.png)

## Install and try

On Windows, install Python 3.10+ and FFmpeg, then run `./install.ps1` in PowerShell from this checkout. The installer creates an isolated environment and verifies the Basic Pitch ONNX model. Back up edits before using -Update. Restart Codex for skill discovery.

For standalone use in a clean virtual environment, run these commands from the checkout. Each output directory must be new.

```sh
python -m pip install -r fl-studio-remake/requirements.txt
cd fl-studio-remake/scripts
python fetch_model.py
python guitar.py ../../examples/shore.json performance
python preview.py performance/guitar.mid dry.wav
python transcribe.py dry.wav draft --bpm 108 --low 40 --high 84
python audit.py performance/guitar.mid draft/notes.mid --window 75
python amp.py dry.wav wet.wav --drive 7
```

For a solo use transcribe with --solo, then run fingering.py on notes.mid. Edit the generated tab.json and recompile with guitar.py. Beat positions start at zero, string 1 is highest, shapes run low to high. Use null for skipped strings. Each string gets an independent pitch wheel. Map keyswitches to your own instrument. The synthetic monitor does not interpret plugin-specific switches.

## Limits and tests

Tempo and triads are hypotheses. The tool does not separate stems or guarantee correct notes in a full mix. The experimental FLP writer accepts a matching blank FL 20 Minimal Basic template and local WAV samples. Use MIDI for expressive controls. VST3 effects run offline only.

Run `python tests/test_tools.py` from the root after fetching the model. Set FL_BASIC to the local template path for the optional project test. To report a problem, include the command, software versions and a short original fixture. Original code and documentation use the [MIT license](LICENSE). Third-party models and dependencies retain their own licenses.
