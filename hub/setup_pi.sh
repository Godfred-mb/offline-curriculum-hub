#!/usr/bin/env bash
# Raspberry Pi 5 hub setup (Raspberry Pi OS Lite 64-bit, Debian 13 based).
# NOT TESTED HERE: needs the Pi. Run it line by line the first time and copy each output into 08_device/build_log.md.
# Method: Appendix B (Device Build and Field Test Guide), Part 2, section 7. Numbers: Appendix B, Part 1.
set -euo pipefail

# 0. Record versions and health before anything else
cat /etc/os-release
uname -r
vcgencmd version
vcgencmd get_throttled            # 0x0 means no low-voltage or heat events since start-up
vcgencmd measure_temp

# 1. Updates and build tools
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y git cmake build-essential python3-venv ufw
sudo rpi-eeprom-update

# 2. Clock battery: only for the official RECHARGEABLE RTC battery. Never for a non-rechargeable cell.
#    echo "rtc_bbat_vchg=3000000" | sudo tee -a /boot/firmware/config.txt
#    Before each field day set the time from your laptop, then check: timedatectl

# 3. llama.cpp (pin the commit and write it in 03_configs/config.yaml and the model card)
git clone https://github.com/ggml-org/llama.cpp ~/llama.cpp
cd ~/llama.cpp && git rev-parse HEAD > ~/llama_cpp_commit.txt
cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j4

# 4. Models: copy the GGUF files from a laptop by USB, then record their checksums
mkdir -p ~/models && sha256sum ~/models/*.gguf > ~/models/SHA256SUMS.txt

# 5. Project
cd ~ && git clone <your-repo-url> offline-curriculum-hub && cd offline-curriculum-hub
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
# In 03_configs/config.yaml set mode: real and the generator backend to openai_compatible.

# 6. Services: model server, app and health logger start at power-on and restart after a crash
#    Edit <user> and <model> in hub/*.service, then:
#    sudo cp hub/llama.service hub/hub.service hub/hub-health.service /etc/systemd/system/
#    sudo systemctl daemon-reload && sudo systemctl enable --now llama.service hub.service hub-health.service

# 7. Firewall: only SSH and the app
#    sudo ufw allow 22/tcp && sudo ufw allow 8000/tcp && sudo ufw enable

# 8. Network. FIELD AND 6+ PHONES: a 5 V travel router with no internet. Pi on Ethernet with a reserved
#    address (for example 192.168.8.10). Phones open http://192.168.8.10:8000
#    The Pi's built-in Wi-Fi accepts only about 8 devices, so its own hotspot is for bench tests with 5 phones or fewer:
#    sudo nmcli device wifi hotspot ifname wlan0 ssid ScienceHub password <choose-one>
#    Do not run the hotspot while wlan0 is also joined to another Wi-Fi network.

# 9. Image the card on a laptop after Gate G1 and before the beta. Record the SHA-256 in 08_device/images_sha256.txt
