# Cartoner CX-200 Operator Manual

Machine type: Cartoner
Model: CX-200
Manufacturer: PackAssist Systems

## Overview

The CX-200 is a continuous-motion horizontal cartoner for folding-carton
packaging of pouches, bottles, and blister packs. Rated speed is 200 cartons per
minute. The machine consists of a product infeed, carton magazine, plow-fold
station, glue system, and discharge conveyor.

## Safety

Always engage the main lockout/tagout before opening any guard door. The
plow-fold and compression sections contain pinch points. Hot-melt glue operates
at 160 degrees Celsius and can cause severe burns; wear heat-resistant gloves
when servicing the glue tank. Do not bypass the light curtain on the infeed.

## Startup Procedure

1. Verify the carton magazine is loaded and the glue tank is at temperature.
2. Turn the main disconnect to ON and release all emergency stops.
3. On the HMI, select the product recipe and confirm carton size.
4. Run the machine in jog mode for one cycle to confirm carton pickup.
5. Increase to production speed gradually while monitoring glue pattern.

## Troubleshooting

### Fault E-101: Carton pickup failure
The vacuum cups failed to erect a carton from the magazine. Check magazine
level, verify vacuum pressure is above 0.6 bar, and inspect the suction cups for
wear or blockage. Low magazine level is the most common cause.

### Fault E-205: Glue temperature out of range
The hot-melt tank is outside the 155 to 165 degree Celsius window. Allow the tank
to reach temperature before running. If the tank never heats, check the heater
cartridge and thermocouple. Persistent overheating indicates a failed controller.

### Fault E-310: Discharge jam
A carton is stuck at the compression section. Stop the machine, clear the jam by
hand after lockout, and inspect the compression belt tension. Recurrent jams
often mean the carton size setup does not match the loaded blanks.

### Symptom: Weak or open glue seal
If cartons open after sealing, the glue pattern is insufficient. Verify glue
temperature, increase the glue dwell time, and confirm the compression section
holds the flap for at least 0.5 seconds.

## Maintenance Schedule

Daily: wipe glue residue from nozzles and check vacuum pressure.
Weekly: lubricate the plow-fold cams and inspect the compression belt.
Monthly: replace suction cups showing wear and calibrate the glue thermocouple.
Every 2000 operating hours: replace the main drive belt and inspect bearings for
vibration above 6 mm/s, which indicates impending failure.

## Specifications

Rated speed: 200 cartons/min. Carton size range: 40x20x120 mm to 180x90x300 mm.
Air supply: 6 bar. Glue: hot-melt EVA, 160 C. Main drive: 4 kW servo.
