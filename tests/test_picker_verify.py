import json

import pytest

import hadith_picker as hp
import hadith_verify as hv


@pytest.fixture
def fresh(tmp_path, monkeypatch):
    """A scratch state file and reference file: the real state.json and hadiths_reference.json are never touched."""
    monkeypatch.setattr(hp, "STATE_FILE", tmp_path / "state.json")
    monkeypatch.setattr(hp, "REFERENCE_FILE", tmp_path / "ref.json")
    return tmp_path


def state(tmp):
    return json.loads((tmp / "state.json").read_text(encoding="utf-8"))


def test_a_hadith_that_fails_verification_is_refused_and_the_next_is_tried(fresh):
    seen = []

    def verify(h):
        seen.append(h["id"])
        return hv.Verdict(True, "شرح") if len(seen) == 2 else hv.Verdict(False, "", ["sharh quotes another narration"])

    hadith, sharh = hp.pick_verified_today(verify)
    st = state(fresh)
    assert hadith["id"] == seen[1] and sharh == "شرح"
    assert st["rejected"][0]["id"] == seen[0] and seen[0] not in st["posted"] and st["posted"] == [seen[1]]
    assert len(st["history"]) == 1 and len(st["matn_hashes"]) == 1
    assert hp.pick_verified_today(verify)[0]["id"] == seen[1]  # same day: the verified pick comes back from the cache, no new lookup
    assert len(seen) == 2


def test_a_refused_hadith_is_never_picked_again(fresh):
    first = hp.pick_verified_today(lambda h: hv.Verdict(False, "", ["no card"]) if h["id"] == hp._pick_for_date("x", set(), {"matn_hashes": []})["id"] else hv.Verdict(True, "ش"))[0]
    refused = state(fresh)["rejected"][0]["id"]
    assert first["id"] != refused and hp._pick_for_date("x", set(), state(fresh))["id"] != refused


def test_a_failed_lookup_gives_the_pick_back_and_rejects_nothing(fresh):
    with pytest.raises(hp.VerificationUnavailable):
        hp.pick_verified_today(lambda h: hv.Verdict(False, "", ["blocked"], transient=True))
    st = state(fresh)
    assert st["posted"] == [] and st["history"] == [] and st["matn_hashes"] == [] and not st.get("rejected") and st["today"] is None


def test_an_unloadable_sharh_moves_on_to_another_hadith_without_refusing_it(fresh):
    seen = []

    def verify(h):
        seen.append(h["id"])
        if len(seen) == 1:
            return hv.Verdict(False, "", ["sharh 1: could not be fetched"], transient=True)
        return hv.Verdict(True, "شرح")

    hadith, _ = hp.pick_verified_today(verify)
    st = state(fresh)
    assert hadith["id"] == seen[1] != seen[0]
    assert not st.get("rejected") and st["skipped_today"]["ids"] == [seen[0]] and st["posted"] == [seen[1]]
