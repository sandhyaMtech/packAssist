# Palletizer PL-900 Operator Manual

Machine type: Palletizer
Model: PL-900
Manufacturer: PackAssist Systems

## Overview

The PL-900 is a robotic layer palletizer that stacks cases onto pallets using a
four-axis gantry robot. It handles up to 900 cases per hour and supports
programmable stacking patterns for different case sizes.

## Safety

The robot work envelope is a restricted zone protected by a safety fence and
interlocked gates. Never enter the cell while the robot is in AUTO. Entry requires
the cell to be placed in SAFE state with the robot power isolated. Falling cases
and pallets are a crush hazard.

## Startup Procedure

1. Confirm empty pallets are staged at the pallet dispenser.
2. Verify the case infeed conveyor is clear and the gripper is homed.
3. Select the stacking pattern recipe matching the current case size.
4. Place the robot in AUTO and confirm all safety gates are closed.
5. Start the infeed and monitor the first full layer for correct placement.

## Troubleshooting

### Fault P-150: Gripper vacuum loss
The vacuum gripper dropped a case. Check vacuum pump pressure, inspect the gripper
seals, and confirm the case surface is not damaged or dusty. Low vacuum is the
leading cause of dropped cases.

### Fault P-220: Pallet not detected
The pallet dispenser did not present a pallet. Verify the dispenser is loaded,
check the pallet-present photo-eye, and clear any jammed pallet at the dispenser.

### Fault P-330: Pattern misalignment
Cases are stacked out of position. Recheck the selected stacking pattern against
the case dimensions, and verify the robot has been calibrated after any gripper
change. Encoder drift on the gantry can also cause misalignment.

### Symptom: Unstable pallet load
If finished pallets lean or collapse, reduce stacking height, verify interlocking
patterns are enabled, and confirm case weight is within the programmed limit.

## Maintenance Schedule

Daily: inspect gripper seals and vacuum pressure.
Weekly: check gantry belt tension and lubricate linear rails.
Monthly: calibrate the robot axes and inspect the pallet dispenser mechanism.
Every 2000 operating hours: replace gripper seals and gantry drive belts.

## Specifications

Rated speed: 900 cases/hour. Axes: 4. Max case weight: 25 kg.
Reach: 2.2 m. Vacuum: 0.7 bar. Drive: servo gantry with vacuum gripper.
