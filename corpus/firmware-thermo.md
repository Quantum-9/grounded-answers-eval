---
id: firmware-thermo
title: Halden Thermo 2 firmware release notes
effective: 2026-05-20
---
## Version 4.0 (February 2025)
Adds Thread support and the Eco schedule, which lowers the set temperature by 2 °C (in heating) when nobody has been detected at home for 2 hours.

## Version 4.1 (July 2025)
Fixes false E3 errors on some mesh Wi-Fi networks. Adds support for Halden Room Sensors, with up to 4 sensors per thermostat.

## Version 4.2 (December 2025)
Raises the Room Sensor limit to 6 per thermostat. Adds Matter 1.3 support, so Thermo 2 can be controlled from other Matter-compatible apps.

## Version 4.3 (April 2026)
Adds a heat pump balance point setting: below the chosen outdoor temperature, Thermo 2 uses auxiliary heat instead of the heat pump. Adds a configurable minimum compressor off-time from 2 to 10 minutes; the default is 5 minutes. Known issue: on dual-fuel systems, auxiliary heat may start earlier than the balance point.

## Version 4.3.1 (May 2026)
Fixes the 4.3 issue where auxiliary heat could start early on dual-fuel systems. Updates install automatically overnight between 2 am and 4 am local time.
