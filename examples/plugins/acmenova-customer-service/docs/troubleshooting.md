# AcmeNova GmbH — Field Troubleshooting Guide

## NovaHub Pro (`AN-HUB-300`) Status LED Codes
- **Solid Green:** Normal operation, cloud MQTT connected.
- **Slow Blinking Blue (1 Hz):** Local network OK, waiting for TLS handshake to `mqtt.acmenova.example:8883`. Check outbound firewall port `8883/TCP`.
- **Fast Blinking Amber (4 Hz):** Modbus RTU bus timeout on RS-485 terminal A/B. Verify 120 Ω termination resistor and baud rate (`9600` or `19200`, 8N1).
- **Solid Red:** Firmware integrity failure or watchdog fault. Perform a factory recovery reset.

## Factory Recovery Reset (`AN-HUB-300`)
1. Power on the gateway and wait 10 seconds.
2. Hold the recessed **RST** pinhole button for **12 seconds** until all LEDs flash white twice.
3. Release **RST**; the gateway boots into recovery mode (address `192.0.2.1`) for 15 minutes so you can re-apply a signed firmware `.bin`.

## NovaSense Air (`AN-SNS-110`) CO₂ Calibration
- Sensors run Automatic Baseline Calibration (ABC) every 7 days assuming fresh outdoor air (~400 ppm) at least once per week.
- For 24/7 occupied rooms, disable ABC in the device profile and trigger manual zero-point calibration outdoors for 10 minutes.
