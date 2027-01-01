# discordpy-voice-command

Real-time Discord.py voice commands using Telegram TinyASR - Hindi Hinglish English.

Speak in Hindi, Hinglish (default) or English in a Discord voice channel and
trigger Python handlers - no wake-word cloud, TinyASR runs locally.

## Install

```bash
pip install discordpy-voice-command
```

From source:

```bash
git clone https://github.com/Its2Pawan/discordpy-voice-command.git
cd discordpy-voice-command
pip install -e .
```

Dependencies: `tinyasr`, `huggingface_hub`, `discord.py[voice]` (Python >= 3.10).
FFmpeg / PyNaCl come with the `discord.py[voice]` extra for voice channels.

## Usage

```python
import discord
from discord.ext import commands
from discordpy_voice_command import VoiceCommands

voice = VoiceCommands()  # language="hinglish" by default
# voice = VoiceCommands(language="hindi")   # or "english"

@voice.on("gana chalao")
async def play(ctx, text):
    await ctx.send(f"Playing your gana: {text}")

@voice.on(["band karo", "stop"])
async def stop(ctx, text):
    if ctx.voice_client:
        ctx.voice_client.stop()

bot = commands.Bot(command_prefix="!", intents=discord.Intents.all())

@bot.command()
async def listen_file(ctx, path: str = "command.wav"):
    result = await voice.aprocess_file(path, ctx)
    await ctx.send(f"Heard: {result['text']} (command: {result['command']})")

bot.run("YOUR_BOT_TOKEN")
```

### Transcribe only

```python
from discordpy_voice_command import VoiceCommands

voice = VoiceCommands()  # hinglish
text = voice.transcribe("command.wav")
print(text)

result = voice.process_file("command.wav")
# {"text": ..., "language": "hinglish", "command": ..., "matched": True, "result": ...}
```

## API

| API | Description |
| --- | --- |
| `VoiceCommands(language="hinglish", model=None, wake_word=None)` | Create a registry. `language`: `hinglish` (default), `hindi`, `english`. |
| `@voice.on("phrase")` / `voice.on("phrase", handler)` | Register a spoken phrase (str or list). Sync or async handler: `handler(*args, text)`. |
| `voice.transcribe(path_or_bytes, language=None) -> str` | TinyASR speech-to-text. |
| `voice.process_file(path, *args, language=None) -> dict` | Transcribe + dispatch sync handlers. |
| `await voice.aprocess_file(path, *args, language=None) -> dict` | Transcribe + dispatch async handlers (Discord.py). |
| `voice.match(text)`, `voice.commands` | Inspect matching / registered phrases. |

Hinglish matching is forgiving: case, punctuation and common variants
(`gaana`/`gana`/`song`, `chalao`/`play`, `band karo`/`stop`) are normalised.

## Docs for humans and AI agents

- [`AGENT.md`](AGENT.md) - instructions for AI coding agents.
- [`llms.txt`](llms.txt) - machine-readable project summary.

## Sponsor

Support development: https://github.com/sponsors/Its2Pawan - https://its2pawan.online

## License

MIT - Pawan Kumar ([@Its2Pawan](https://github.com/Its2Pawan))
