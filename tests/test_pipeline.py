import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from jobhunter.models import Job
from jobhunter.pipeline.prescreen import prescreen
from jobhunter.pipeline.score import parse_verdict

PROFILE = {
    "titles_apply": ["Operations Manager"],
    "titles_watch": ["Business Analyst"],
    "keywords_must": ["operations"],
    "keywords_dealbreaker": ["door-to-door"],
    "locations_include": ["Romania", "Bucharest", "Remote"],
    "remote_ok": True,
}


def make_job(**kwargs):
    defaults = dict(
        source="test", title="Operations Manager", company="ACME",
        location="Bucharest, Romania", url="https://example.com/job",
        description="Lead the customer support operations team.",
    )
    defaults.update(kwargs)
    return Job(**defaults)


def test_prescreen_accepts_relevant():
    ok, reason = prescreen(make_job(), PROFILE)
    assert ok and reason == "ok"


def test_prescreen_rejects_offtitle():
    ok, reason = prescreen(make_job(title="Senior Java Developer"), PROFILE)
    assert not ok and reason == "title not relevant"


def test_prescreen_rejects_dealbreaker():
    ok, _ = prescreen(
        make_job(description="door-to-door sales role"), PROFILE
    )
    assert not ok


def test_prescreen_rejects_bad_location():
    ok, reason = prescreen(make_job(location="New York, USA"), PROFILE)
    assert not ok and reason.startswith("location mismatch")


def test_parse_verdict_valid():
    result = parse_verdict('{"fit": 82, "verdict": "apply", "reasons": ["strong match"]}')
    assert result == {"fit": 82, "verdict": "apply", "reasons": ["strong match"]}


def test_parse_verdict_garbage():
    assert parse_verdict("no json here") is None


def test_parse_verdict_clamps():
    result = parse_verdict('{"fit": 250, "verdict": "weird"}')
    assert result["fit"] == 100 and result["verdict"] == "skip"


def test_dedupe_hash_stable():
    a = make_job()
    b = make_job(description="different text")
    assert a.dedupe_hash == b.dedupe_hash


def test_cloud_verdict_parsing_uses_same_validator():
    from jobhunter.pipeline.score import parse_verdict

    raw = '{"fit": 55, "verdict": "watch", "reasons": ["partial match"]}'
    result = parse_verdict(raw)
    assert result is not None and result["verdict"] == "watch"
