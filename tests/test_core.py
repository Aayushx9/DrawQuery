import pytest
from app import EXAMPLE
from src.core.audit import audit, to_markdown
from src.processing import fetch as F

def test_example_categories():
    found = {f["category"] for f in audit(EXAMPLE, use_model=False)["findings"]}
    assert {"Confirmshaming", "Urgency", "Scarcity", "Social proof", "Hidden cost or renewal",
            "Forced action", "Misleading wording", "Preselected option", "Hidden information"} <= found

def test_neutral_page_and_necessary_checkbox():
    html = "<p>We roast coffee weekly.</p><label><input type=checkbox checked> Necessary cookies</label><a>No thanks</a>"
    assert audit(html, use_model=False)["findings"] == []

def test_scripts_ignored_and_report_escaped():
    r = audit("<script>hurry, act now</script><p>Hurry <b>[x](javascript:1)</b></p>", use_model=False)
    assert len(r["findings"]) == 1 and "[x]" not in to_markdown(r).replace("\\[x]", "")

@pytest.mark.parametrize("html", ["", "   ", None, "a" * 2_000_001])
def test_bad_html(html):
    with pytest.raises(ValueError):
        audit(html)

@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://example.com", "gopher://x", "http://localhost/",
    "http://127.0.0.1/", "http://[::1]/", "http://10.0.0.1/", "http://192.168.1.1/", "http://169.254.169.254/latest",
    "http://0.0.0.0/", "http://[::ffff:127.0.0.1]/", "http://2130706433/", "http://user:pw@example.com/", "http://93.184.216.34:8080/"])
def test_ssrf_blocked(url):
    with pytest.raises(ValueError):
        F.check_url(url)

def test_fetch_disabled_by_default(monkeypatch):
    monkeypatch.delenv("UXPOSED_ALLOW_FETCH", raising=False)
    with pytest.raises(ValueError, match="disabled"):
        F.fetch("http://93.184.216.34/")

def test_redirect_to_private_address_blocked(monkeypatch):
    monkeypatch.setenv("UXPOSED_ALLOW_FETCH", "1")
    class Res:
        status = 302
        def getheader(self, *a): return "http://127.0.0.1/admin"
    class Conn:
        def close(self): pass
    monkeypatch.setattr(F, "_request", lambda parts, ip: (Conn(), Res()))
    with pytest.raises(ValueError, match="blocked"):
        F.fetch("http://93.184.216.34/")
