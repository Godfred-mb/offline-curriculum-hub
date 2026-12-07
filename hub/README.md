# Hub

Method: Appendix B (Device Build and Field Test Guide), Part 2. Numbers and dates: Appendix B, Part 1.

- `app.py`: offline web app (standard library only). Phones open `http://<hub-ip>:8000`. Logs system metrics only to `hub_log.sqlite` (no question text).
- `health_log.py`: one CSV row a minute with temperature, throttle flags, load, memory and free disk. No user data.
- `llama.service`, `hub.service`, `hub-health.service`: systemd units so everything starts at power-on and restarts after a crash.
- `setup_pi.sh`: Raspberry Pi 5 setup, line by line. NOT TESTED HERE: needs the Pi.

Network: phones join a small 5 V travel router with no internet. The Pi joins the router by Ethernet with a reserved
address. The Pi's built-in hotspot accepts only about 8 devices, so use it only for bench tests with 5 phones or fewer.

Device runs (from a laptop on the router's Wi-Fi):

    python 04_src/08_device_bench.py --real --url http://<hub-ip>:8000 --system MAIN --meter meter_MAIN.csv

Start the USB meter log before the run and stop it after. Export it as `time_s,voltage_v,current_a`.
For energy runs, put the meter between the 27 W supply and the Pi with no battery fitted.

Soak test: 1,000 scripted queries over three days at 1, 5 and 10 phones. Targets: at least 99% answered and logged,
CPU below 80 C (from the health log).
