"""Execute A2 step 10 at the specified relative paths without writing to A1."""
from pathlib import Path
import subprocess
import tempfile
import shutil

root = Path.cwd()
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp)
    a1 = dest / "results/a1"
    a1.mkdir(parents=True)
    shutil.copyfile(root/"results/a2/compare.py", a1/"compare.py")
    for name in ["scripts", "results/a1/run1", "results/a2"]:
        (dest/name).symlink_to(root/name, target_is_directory=True)
    command = "python3 results/a1/compare.py results/a1/run1 results/a2/ci --cases results/a2/ci-cases.txt --allow-added results/a2/new-fields.txt"
    print(command, flush=True)
    subprocess.run(command.split(), cwd=dest, check=True)
