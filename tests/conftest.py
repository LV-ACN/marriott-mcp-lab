import sys, pathlib, subprocess, pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

@pytest.fixture(autouse=True)
def reset_chaos():
    subprocess.run([sys.executable, "-m", "scripts.chaos", "--reset"], cwd=ROOT, capture_output=True)
    yield
    subprocess.run([sys.executable, "-m", "scripts.chaos", "--reset"], cwd=ROOT, capture_output=True)
