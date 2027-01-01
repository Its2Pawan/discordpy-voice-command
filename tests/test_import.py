from discordpy_voice_command import VoiceCommands, __version__, normalize_text


def test_import_and_default_hinglish():
    voice = VoiceCommands()
    assert voice.language == "hinglish"
    assert __version__ == "1.1.2027"


def test_on_and_process_text():
    voice = VoiceCommands()

    @voice.on("gana chalao")
    def play(text):
        return f"playing:{text}"

    result = voice.process_text("Gaana chalao!")
    assert result["matched"] is True
    assert result["command"] == "gana chalao"
    assert result["result"].startswith("playing:")


def test_process_file_with_fake_model(tmp_path):
    audio = tmp_path / "command.wav"
    audio.write_bytes(b"fake")
    voice = VoiceCommands(model=lambda path, language=None: "band karo")

    @voice.on("band karo")
    def stop(text):
        return "stopped"

    result = voice.process_file(audio)
    assert result == {
        "text": "band karo",
        "language": "hinglish",
        "command": "band karo",
        "matched": True,
        "result": "stopped",
    }
    assert voice.transcribe(audio) == "band karo"
    assert normalize_text("Gaana, chalao!") == "gana chalao"
