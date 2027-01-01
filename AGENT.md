# AGENT.md - for AI coding agents and humans

Project: discordpy-voice-command (Its2Pawan/discordpy-voice-command)
Version: 1.1.2027
Purpose: Real-time Discord.py voice commands using Telegram TinyASR - Hindi Hinglish English.

## Install

pip install discordpy-voice-command

Dependencies: tinyasr, huggingface_hub, discord.py[voice]; Python >=3.10.

## Canonical usage

    from discordpy_voice_command import VoiceCommands
    voice = VoiceCommands()  # language="hinglish" default; also "hindi", "english"

    @voice.on("gana chalao")
    async def play(ctx, text): ...

    result = await voice.aprocess_file("command.wav", ctx)
    # {"text": str, "language": "hinglish", "command": str|None, "matched": bool, "result": any}

    text = voice.transcribe("command.wav")
    result = voice.process_file("command.wav")  # sync handlers only

## Rules for agents

- Import is lazy: importing the package must not load TinyASR or Discord models.
- Default language is always "hinglish" unless the user asks otherwise.
- Handlers receive (*args, text); async handlers require aprocess_file().
- Do not publish to PyPI unless the maintainer explicitly asks; the publish workflow (.github/workflows/publish.yml) uses secrets.PYPI_TOKEN and runs only on a published release or manual dispatch.
- Keep pyproject.toml name/version/deps in sync with __version__ in discordpy_voice_command/__init__.py.
- Test import: python -c "from discordpy_voice_command import VoiceCommands; print(VoiceCommands().language)"
- Sponsor: https://github.com/sponsors/Its2Pawan and https://its2pawan.online
