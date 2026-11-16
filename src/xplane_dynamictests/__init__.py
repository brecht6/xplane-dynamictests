import sys
import argparse
from pathlib import Path
import subprocess

from .plot_data import create_plots
from .script_builder import ScriptBuilder

TESTS = {
    "Short-Period": "short-period.txt",
    "Phugoid": "phugoid.txt",
    "Dutch-Roll": "dutch-roll.txt",
    "Roll-Subsidence": "roll-subsidence.txt",
    "Spiral-Mode": "spiral.txt",
}

SCRIPTS = Path(__file__).resolve().parents[2] / "xp-scripts"

def get_default_xp_path() -> Path:
    if sys.platform.startswith("win"):                                                          # windows
        executable_name = Path("X-Plane.exe")
        possible_paths = [Path(r"C:\X-Plane 11"),
                          Path(r"C:\Program Files (x86)\Steam\steamapps\common\X-Plane 11")]
    elif sys.platform == "darwin":                                                              # mac
        executable_name = Path("X-Plane.app/Contents/MacOS/X-Plane")
        possible_paths = [Path.home() / "X-Plane 11",
                          Path("/Applications/X-Plane 11")]
    else:                                                                                       # Linux
        executable_name = Path("X-Plane-x86_64")
        possible_paths = [Path.home() / "X-Plane 11",
                          Path.home() / ".steam/steam/steamapps/common/X-Plane 11"]

    for dir in possible_paths:
        exe = dir / executable_name
        if exe.exists():
            return exe


    # no valid location found
    raise FileNotFoundError(
        "X-Plane not found in the default locations. Pass --xp-path to specify it."
    )

def get_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Combine scripts and launch X-Plane")
    parser.add_argument("--xp-path", type=Path, default=None, help="path of the X-Plane executable")
    parser.add_argument("--test", required=True, help="Which test to run")
    args = parser.parse_args()

    # check the default XPlane 11 path
    if args.xp_path is None:
        try:
            args.xp_path = get_default_xp_path()
        except FileNotFoundError as e:
            parser.error(str(e))
    elif not args.xp_path.is_file():
        parser.error(f"X-Plane executable path does not exist/is invalid: {args.xp_path}")

    # check that the test name is valid
    if args.test not in TESTS:
        error = f"Test name is not valid, please choose one of the following:"
        for t in TESTS.keys():
            error += f"\n\t{t}"

        parser.error(error)

    return args

def main() -> None:
    args = get_args()

    # create the complete script based on the test case
    sb = ScriptBuilder()

    # fill with the start-cruising script
    sb.add_script(SCRIPTS / "start-cruising.txt")
    
    # add the test script to it
    sb.start_logging()
    sb.add_script(SCRIPTS / TESTS[args.test])

    # start xplane with the tempfile as script
    cmd = [str(args.xp_path), "--disable_networking", f"--script={str(sb.get_script_file())}"]
    subprocess.run(cmd, cwd=args.xp_path.parent)

    data_path = args.xp_path.parent / "Data.txt"
    with open(data_path, "r", encoding="UTF-8") as data:
        lines = data.read().splitlines()

    # X-Plane writes a stale pre-flight sample before the real log, separated by
    # a second header row. Parse from the last header onwards and drop the rest.
    start = max((i for i, l in enumerate(lines) if l.lstrip().startswith("_real,_time")), default=None)
    if start is None:
        raise RuntimeError(f"No usable log data found in {data_path}")

    create_plots(args.test, "\n".join(lines[start:]))