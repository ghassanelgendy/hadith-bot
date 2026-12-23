import tiktok_poster as tp


class Clock:
    now = 0.0

    def time(self):
        return self.now


class Loc:
    def __init__(self, n):
        self.n = n
        self.first = self

    def count(self):
        return self.n


class Page:
    """Shows the empty upload screen until `ready_at`, then the caption box."""

    def __init__(self, clock, ready_at):
        self.clock, self.ready_at = clock, ready_at

    def locator(self, _):
        return Loc(1 if self.clock.now >= self.ready_at else 0)

    def wait_for_timeout(self, ms):
        self.clock.now += ms / 1000

    def evaluate(self, _):
        raise KeyboardInterrupt  # editor reached; stop here


def reuploads(monkeypatch, ready_at):
    clock, calls = Clock(), []
    page = Page(clock, ready_at)
    monkeypatch.setattr(tp, "time", clock)
    monkeypatch.setattr(tp, "_studio_error", lambda p: False)
    monkeypatch.setattr(tp, "_is_initial_screen", lambda p: clock.now < ready_at)
    monkeypatch.setattr(tp, "_recover", lambda p, v: calls.append(clock.now) or True)
    try:
        tp._fill_editor(page, "c", 1, "c.png", "v.mp4")
    except KeyboardInterrupt:
        pass
    return calls


def test_slow_first_screen_is_not_reuploaded(monkeypatch):
    assert reuploads(monkeypatch, ready_at=30) == []


def test_screen_stuck_past_grace_is_reuploaded_once(monkeypatch):
    assert len(reuploads(monkeypatch, ready_at=90)) == 1
