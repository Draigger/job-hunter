from typer.testing import CliRunner

from jobhunter.cli import app

runner = CliRunner()


def test_version():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "jobhunter" in result.stdout


def test_categories_lists_all():
    result = runner.invoke(app, ["categories"])
    assert result.exit_code == 0
    for key in ("fullstack", "genai", "agentic", "magento", "wordpress"):
        assert key in result.stdout


def test_search_without_key_fails_cleanly(monkeypatch, tmp_path):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)  # make sure no local .env is picked up
    result = runner.invoke(app, ["search", "-c", "genai"])
    assert result.exit_code == 2
    assert "TAVILY_API_KEY" in result.stdout
