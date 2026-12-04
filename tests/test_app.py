import agent
from streamlit.testing.v1 import AppTest


def test_chat_round_trip(monkeypatch):
    def fake(messages):
        if messages[0]["role"] == "system":
            return '{"sql":"SELECT ticker, AVG(close) AS a FROM data GROUP BY ticker","chart":{"type":"bar","x":"ticker","y":"a"}}'
        return "Three tickers."
    monkeypatch.setattr(agent.analyse, "__defaults__", (False, fake, 2, ()))
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.chat_input[0].set_value("average close?").run()
    assert not app.exception and not app.error
    assert any("Three tickers." in m.value for m in app.markdown)
