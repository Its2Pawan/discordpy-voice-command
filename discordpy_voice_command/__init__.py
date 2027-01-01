"""Real-time Discord.py voice commands using Telegram TinyASR.

Hindi, Hinglish (default) and English speech-to-text for Discord bots.
The heavy ASR / Discord imports are lazy, so ``import discordpy_voice_command``
works anywhere and models load only on first transcription.
"""
from __future__ import annotations

import inspect
import re
import tempfile
from pathlib import Path
from typing import Any, Callable, Iterable, Optional, Union

__version__ = "1.1.2027"
__all__ = ["VoiceCommands", "normalize_text", "__version__"]

_LANGUAGE_CODES = {
    "hinglish": "hi",
    "hindi": "hi",
    "hi": "hi",
    "english": "en",
    "en": "en",
}

# Common Hinglish spelling variants -> one canonical form for matching.
_ALIASES = {
    "karo": "karo", "kar": "karo", "karna": "karo",
    "chalao": "chalao", "chala": "chalao", "play": "chalao",
    "band": "band", "stop": "band", "roko": "band",
    "gaana": "gana", "gana": "gana", "song": "gana",
    "aawaz": "awaz", "awaz": "awaz", "volume": "awaz",
}


def normalize_text(text: str, language: str = "hinglish") -> str:
    """Lower-case, strip punctuation and fold Hinglish variants."""
    cleaned = re.sub(r"[^\w\s]", " ", (text or "").lower(), flags=re.UNICODE)
    words = [_ALIASES.get(w, w) for w in cleaned.split()]
    return " ".join(words)


def _extract_text(result: Any) -> str:
    if result is None:
        return ""
    if isinstance(result, str):
        return result.strip()
    if isinstance(result, dict):
        for key in ("text", "transcript", "transcription", "result"):
            if result.get(key):
                return str(result[key]).strip()
        return ""
    for attr in ("text", "transcript", "transcription"):
        value = getattr(result, attr, None)
        if value:
            return str(value).strip()
    return str(result).strip()


class VoiceCommands:
    """Register spoken phrases and dispatch them from transcribed audio.

    Example::

        voice = VoiceCommands()  # language="hinglish" by default

        @voice.on("gana chalao")
        async def play(ctx, text):
            await ctx.send(f"Playing: {text}")

        result = await voice.aprocess_file("command.wav", ctx)
        # {"text": ..., "language": "hinglish", "command": "gana chalao",
        #  "matched": True, "result": ...}
    """

    def __init__(
        self,
        language: str = "hinglish",
        model: Any = None,
        wake_word: Optional[str] = None,
        sample_rate: int = 16000,
    ) -> None:
        self.language = (language or "hinglish").lower()
        self.model = model  # name, path, callable, or a loaded TinyASR model
        self.wake_word = normalize_text(wake_word) if wake_word else None
        self.sample_rate = sample_rate
        self._handlers: dict[str, list[Callable]] = {}
        self._loaded_model: Any = None

    # -- registration -----------------------------------------------------
    def on(self, phrase: Union[str, Iterable[str]], handler: Optional[Callable] = None):
        """Register *handler* for a phrase; usable as a decorator."""
        phrases = [phrase] if isinstance(phrase, str) else list(phrase)

        def register(fn: Callable) -> Callable:
            for item in phrases:
                key = normalize_text(item, self.language)
                if key:
                    self._handlers.setdefault(key, []).append(fn)
            return fn

        return register(handler) if handler is not None else register

    command = on  # alias

    @property
    def commands(self) -> list[str]:
        return sorted(self._handlers)

    def match(self, text: str) -> Optional[str]:
        """Return the longest registered phrase found in *text*, or None."""
        normalized = normalize_text(text, self.language)
        if self.wake_word:
            if self.wake_word not in normalized:
                return None
            normalized = normalized.split(self.wake_word, 1)[-1].strip()
        matches = [p for p in self._handlers if p and p in normalized]
        return max(matches, key=len) if matches else None

    # -- transcription ------------------------------------------------------
    def _load_model(self, language: str) -> Any:
        if self._loaded_model is not None:
            return self._loaded_model
        if callable(self.model) or hasattr(self.model, "transcribe"):
            self._loaded_model = self.model
            return self._loaded_model
        try:
            import tinyasr  # Telegram TinyASR, imported lazily
        except ImportError as exc:
            raise RuntimeError(
                "tinyasr is not installed. Install with: "
                "pip install discordpy-voice-command"
            ) from exc
        code = _LANGUAGE_CODES.get(language, language)
        loader = getattr(tinyasr, "load_model", None) or getattr(tinyasr, "load", None)
        if loader is not None:
            for args, kwargs in (
                ((self.model,), {"language": code}) if self.model else ((), {"language": code}),
                ((code,), {}),
                ((), {}),
            ):
                try:
                    self._loaded_model = loader(*args, **kwargs)
                    return self._loaded_model
                except TypeError:
                    continue
        for name in ("TinyASR", "ASR", "Model", "Recognizer"):
            cls = getattr(tinyasr, name, None)
            if cls is not None:
                try:
                    self._loaded_model = cls(self.model or code)
                except TypeError:
                    self._loaded_model = cls()
                return self._loaded_model
        if hasattr(tinyasr, "transcribe") or hasattr(tinyasr, "recognize"):
            self._loaded_model = tinyasr
            return self._loaded_model
        raise RuntimeError(
            "Installed tinyasr exposes no supported API "
            "(load_model/TinyASR/transcribe). Pass model=<callable> instead."
        )

    def transcribe(
        self,
        audio: Union[str, Path, bytes],
        language: Optional[str] = None,
    ) -> str:
        """Transcribe an audio file path (or raw bytes) to text."""
        lang = (language or self.language or "hinglish").lower()
        code = _LANGUAGE_CODES.get(lang, lang)
        tmp: Optional[Path] = None
        if isinstance(audio, (bytes, bytearray)):
            handle = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            handle.write(bytes(audio))
            handle.close()
            tmp = Path(handle.name)
            path = str(tmp)
        else:
            path = str(audio)
            if not Path(path).exists():
                raise FileNotFoundError(path)
        try:
            model = self._load_model(lang)
            fn = None
            for name in ("transcribe", "recognize", "transcribe_file", "__call__"):
                candidate = getattr(model, name, None)
                if callable(candidate):
                    fn = candidate
                    break
            if fn is None and callable(model):
                fn = model
            if fn is None:
                raise RuntimeError("TinyASR model is not callable and has no transcribe().")
            last_error: Optional[Exception] = None
            for args, kwargs in (
                ((path,), {"language": code}),
                ((path,), {"language": lang}),
                ((path,), {}),
            ):
                try:
                    return _extract_text(fn(*args, **kwargs))
                except TypeError as exc:
                    last_error = exc
            raise RuntimeError(f"TinyASR transcription failed: {last_error}")
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)

    # -- dispatch -----------------------------------------------------------
    def process_text(self, text: str, *args: Any, **kwargs: Any) -> dict:
        """Match already-transcribed *text* and run sync handlers."""
        phrase = self.match(text)
        result = None
        if phrase:
            for handler in self._handlers[phrase]:
                result = handler(*args, text, **kwargs)
                if inspect.isawaitable(result):
                    result.close()  # use aprocess_file() for async handlers
                    raise TypeError("Async handler: use await voice.aprocess_file(...)")
        return {
            "text": text,
            "language": self.language,
            "command": phrase,
            "matched": phrase is not None,
            "result": result,
        }

    async def aprocess_text(self, text: str, *args: Any, **kwargs: Any) -> dict:
        phrase = self.match(text)
        result = None
        if phrase:
            for handler in self._handlers[phrase]:
                result = handler(*args, text, **kwargs)
                if inspect.isawaitable(result):
                    result = await result
        return {
            "text": text,
            "language": self.language,
            "command": phrase,
            "matched": phrase is not None,
            "result": result,
        }

    def process_file(
        self, path: Union[str, Path], *args: Any,
        language: Optional[str] = None, **kwargs: Any,
    ) -> dict:
        """Transcribe *path* and dispatch the matching voice command."""
        text = self.transcribe(path, language=language)
        outcome = self.process_text(text, *args, **kwargs)
        outcome["language"] = (language or self.language).lower()
        return outcome

    async def aprocess_file(
        self, path: Union[str, Path], *args: Any,
        language: Optional[str] = None, **kwargs: Any,
    ) -> dict:
        """Async version of :meth:`process_file` for Discord.py handlers."""
        text = self.transcribe(path, language=language)
        outcome = await self.aprocess_text(text, *args, **kwargs)
        outcome["language"] = (language or self.language).lower()
        return outcome
