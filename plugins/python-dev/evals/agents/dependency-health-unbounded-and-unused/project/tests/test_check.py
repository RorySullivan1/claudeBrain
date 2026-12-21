import responses

from sitecheck.check import check
from sitecheck.config import Site


@responses.activate
def test_check_reports_status():
    responses.get("https://example.com/", status=503)
    assert check(Site(name="ex", url="https://example.com/"))["status"] == 503
