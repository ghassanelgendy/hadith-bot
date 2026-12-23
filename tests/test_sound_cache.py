import subprocess
import sys
from pathlib import Path

from imageio_ffmpeg import get_ffmpeg_exe

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import tiktok_poster as t

URL = "https://www.tiktok.com/music/%D8%A7%D9%84-7654010784007211796"


def _ffmpeg(*args):
    subprocess.run([get_ffmpeg_exe(), "-y", *args], check=True, capture_output=True)


def test_saved_sound_is_mixed_without_opening_tiktok(tmp_path, monkeypatch):
    monkeypatch.setattr(t, "ASSETS_DIR", tmp_path)
    monkeypatch.setattr(t, "_find_sound", lambda search: (_ for _ in ()).throw(AssertionError("opened TikTok")))
    video, wav = tmp_path / "v.mp4", tmp_path / "a.wav"
    _ffmpeg("-f", "lavfi", "-i", "color=s=64x64:d=1", str(video))
    _ffmpeg("-f", "lavfi", "-i", "sine=d=2", str(wav))
    wav.rename(t._sound_cache(URL))

    out = t._mix_sound(video, search=URL)

    assert out.endswith("_snd.mp4")
    info = subprocess.run([get_ffmpeg_exe(), "-i", out], capture_output=True, text=True).stderr
    assert "Audio: aac" in info
    assert t._sound_cache(URL).exists()


def test_keyword_search_is_not_saved():
    assert t._sound_cache("nasheed islamic") is None
