import subprocess
from pathlib import Path


def test_clean_removes_outputs_but_preserves_data_and_dependencies(tmp_path: Path) -> None:
    outputs = [
        "frontend/dist",
        "frontend/coverage",
        "backend/htmlcov",
        "backend/.pytest_cache",
        "backend/.ruff_cache",
    ]
    for output in outputs:
        (tmp_path / output).mkdir(parents=True)

    coverage_data = tmp_path / "backend/.coverage"
    coverage_data.touch()
    protected = [
        tmp_path / "backend/data/oopsbook.sqlite3",
        tmp_path / "backend/.venv/marker",
        tmp_path / "frontend/node_modules/marker",
    ]
    for path in protected:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    makefile = Path(__file__).resolve().parents[2] / "Makefile"
    subprocess.run(
        ["make", "-f", str(makefile), "clean"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )

    assert all(not (tmp_path / output).exists() for output in outputs)
    assert not coverage_data.exists()
    assert all(path.is_file() for path in protected)
