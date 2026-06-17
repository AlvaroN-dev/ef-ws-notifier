import pytest

from ef_ws_notifier.hub import ConnectionHub


class _FakeWS:
    def __init__(self, fail: bool = False):
        self.sent: list[dict] = []
        self._fail = fail

    async def send_json(self, message: dict) -> None:
        if self._fail:
            raise RuntimeError("broken socket")
        self.sent.append(message)


@pytest.mark.asyncio
async def test_push_fans_out_to_session_connections():
    hub = ConnectionHub()
    a, b = _FakeWS(), _FakeWS()
    hub.register("s1", a)
    hub.register("s1", b)
    hub.register("s2", _FakeWS())

    delivered = await hub.push("s1", {"dominant_emotion": "calm"})
    assert delivered == 2
    assert a.sent == [{"dominant_emotion": "calm"}]
    assert b.sent == [{"dominant_emotion": "calm"}]


@pytest.mark.asyncio
async def test_push_prunes_dead_connections():
    hub = ConnectionHub()
    good, dead = _FakeWS(), _FakeWS(fail=True)
    hub.register("s1", good)
    hub.register("s1", dead)

    delivered = await hub.push("s1", {"x": 1})
    assert delivered == 1
    assert hub.connection_count("s1") == 1  # dead pruned


def test_unregister_cleans_empty_session():
    hub = ConnectionHub()
    ws = _FakeWS()
    hub.register("s1", ws)
    hub.unregister("s1", ws)
    assert hub.connection_count("s1") == 0
