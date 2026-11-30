from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).parents[2] / "src" / "fraudshield" / "app.py"


def test_workflow_case_options_use_inr():
    app = AppTest.from_file(APP_PATH, default_timeout=120)
    app.run()
    assert not app.exception, app.exception

    app.session_state["workspace_nav"] = "Cases"
    app.run()
    app.session_state["view_nav_Cases"] = "Agents"
    app.run()

    assert not app.exception, app.exception
    options = app.selectbox[0].options
    assert options
    assert all("₹" in option for option in options)
    assert all("$" not in option for option in options)
