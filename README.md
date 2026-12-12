# E39 Logger

Open hardware design for a permanently installed data logger for a 2003 BMW E39 520i (M54
engine). It is built around an ESP32-S3 and records the I-bus, K-bus, D-bus and CAN, plus GPS
position and inertial data, to soldered eMMC storage. An LTE modem is an optional fit.

![Board render](docs/renders/render-top.png)

*Render of the board as it stands (2026-12-12): 120 x 74 mm, the unfiltered 12 V parts in the lower left corner behind the isolation gap.*

The design is read-only on CAN, I-bus and K-bus by construction: the board has no transmit path
for them. The D-bus is the only bus with a driver, and that driver is powered from switched
ignition voltage. The logger sleeps on the permanent battery connection and wakes on bus
activity, ignition, motion or a timer.

## Status

**Work in progress. Not reviewed, not fabricated, never connected to a car.**

- Schematic: captured in KiCad 10, passes the electrical rules check.
- Board: six layers, 120 x 74 mm, placed and routed by script, separate power and bus headers,
  no fuse on the board. The unfiltered 12 V parts sit in their own corner behind an isolation
  gap. The design rule check shows no open connection, short or clearance error
  (`docs/design-decisions.md`, last sections). No production files have been made from this
  layout.
- Validation: the gates in `docs/validation-gates.md` are open. The simulations are screening
  evidence only. No bench measurement exists.
- Firmware: not started.

Most of the design work, notes and scripts were produced with an AI assistant (Claude) under the
owner's direction. The notes mark which figures come from a datasheet, a simulation, a
calculation or an assumption. Treat all of it as unverified until the validation gates say
otherwise.

## Do not build this as it stands

This is a record of a design in progress, not a product or a kit. The input protection, sleep
current, power-domain isolation and bus interfaces have not been proven on a bench. Connecting an
unproven board to a vehicle's permanent 12 V supply and data buses can damage the vehicle, drain
the battery or start a fire. If you use any of this, you do so at your own risk, and both 12 V
feeds must be fused at the point where they are tapped. The board carries no fuse of its
own: it relies on an inline MINI blade fuse of 2 A (3 A at most) in each feed.

This project is not affiliated with or endorsed by BMW. Names are used only to describe the
vehicle the logger is designed for.

## Repository layout

| Path | Contents |
|---|---|
| `PLAN.md` | Requirements, rules for choosing parts, phases |
| `docs/architecture.md` | Block diagram, power tree, rails |
| `docs/blocks/` | One design note per block: survey, part choice, calculations |
| `docs/design-decisions.md` | Running log of decisions and their reasons |
| `docs/layout-rules.md` | Layout rules the board is held to, with sources |
| `docs/validation-gates.md` | What must be measured before fabrication and before the car |
| `docs/datasheets/` | Index of the datasheets the notes cite (files not redistributed) |
| `e39logger*.kicad_sch`, `e39logger.kicad_pcb` | KiCad 10 schematic and board |
| `lib/` | Project symbols, footprints and 3D models |
| `scripts/` | Python generators for the schematic and board (`design.py` holds parts and nets) |
| `sim/` | ngspice screening simulations and their result tables |
| `reports/`, `research_notes/` | Background research on mixed-signal layout |

Not published: fabrication outputs (`fab/`), while nothing has been released for fabrication, and
`archive/`, the scripts' working copies and earlier board states that some notes mention.

## Opening the project

Open `e39logger.kicad_pro` in KiCad 10. The project library tables point at `lib/` through
`${KIPRJMOD}`, so no library setup is needed.

## Running the scripts and simulations

The scripts use KiCad's bundled Python (for `pcbnew`) and NumPy, and the simulations load the
ngspice library that ships with KiCad. Paths are set for a default Windows install:

```text
C:\Program Files\KiCad\10.0
```

Change `KICAD_BIN` in `sim/ngs.py` and `STOCK` in `scripts/make_pcb.py` and
`scripts/check_fp.py` for another location. Example:

```powershell
cd sim
python sim_limiter.py
```

## Licence

GNU General Public License, version 3. See `LICENSE`. Third-party material keeps its own terms:
manufacturer datasheets are not included (`docs/datasheets/README.md`), and the Espressif 3D
model is CC-BY-SA 4.0 (`lib/3d/vendor/README.md`).
