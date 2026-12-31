from httpkit.retry import backoff


def test_first_retry_waits_the_base_delay():
    assert backoff(1) == 0.5
