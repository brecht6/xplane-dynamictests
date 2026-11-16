# X-Plane Dynamic Tests

Automated flight-dynamics tests for X-Plane 11. The tool builds an X-Plane
CLI script for the selected test, launches the sim, and plots the
logged data.

## Requirements

- X-Plane 11
- [uv](https://docs.astral.sh/uv/)
- [FlyWithLua NG](https://forums.x-plane.org/files/file/38445-flywithlua-ng-next-generation-edition-for-x-plane-11-win-lin-mac/)
  (only for the Phugoid and Spiral-Mode tests)

## Setup

1. Put the aircraft you want to test at
   `Aircraft/Custom/Test/test.acf` — the path and filename must be exact.
2. In X-Plane, open **Settings → Data Output** and set the *data to disk*
   rate to **50 Hz**. A higher rate gives smoother plots.
3. For the Phugoid and Spiral-Mode tests, install FlyWithLua and copy the
   `.lua` files from `flywithlua-scripts/` into
   `Resources/plugins/FlyWithLua/Scripts/`.

## Usage

```bash
uv run xplane-dynamictests --test Short-Period
```

X-Plane is auto-detected in the standard Steam and standalone install
locations. To use a different install, pass the executable path:

```bash
uv run xplane-dynamictests --xp-path "/path/to/X-Plane 11/X-Plane-x86_64" --test Phugoid
```

You'll probably need to change the `xp-scripts/start-cruising.txt` script such that the plane you're testing is cruising correctly at the start of the test.

## Tests

- `Short-Period` — short pitch-oscillation
- `Phugoid` — FlyWithLua, Slow high-low pendulum (or slow up-and-down oscillation)
- `Dutch-Roll` — Coupled wag-roll (or coupled yaw-roll)
- `Roll-Subsidence` — Roll-damping
- `Spiral-Mode` — FlyWithLua, Spiral dive

After X-Plane exits, the log is read from `Data.txt` in the X-Plane folder
and the resulting plots are shown in matplotlib windows.

---

_This README was written with help from AI._
