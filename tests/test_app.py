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


def test_dashboard():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    next(r for r in app.radio if r.label == "View").set_value("Dashboard").run()
    assert not app.exception and app.metric[0].value == "750"


def test_prepare_reports(monkeypatch):
    def fake(messages):
        if messages[0]["role"] == "system":
            return '{"sql":"SELECT date, ticker, close FROM data","chart":{"type":"line","x":"date","y":"close","color":"ticker"}}'
        return "Done."
    monkeypatch.setattr(agent.analyse, "__defaults__", (False, fake, 2, ()))
    app = AppTest.from_file("../app.py", default_timeout=60).run()
    app.chat_input[0].set_value("price over time").run()
    next(b for b in app.button if b.label == "Prepare reports").click().run()
    assert not app.exception and not app.error and len(app.session_state["reports"][2]) > 10000
