import warnings

from agentprof.demo import lines


def test_demo_uses_no_deprecated_calls():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert lines()
