#!/bin/bash
# Converts the Pi into a WiFi access point named "OneBuk".
# Students connect to "OneBuk" WiFi, then open http://192.168.4.1

set -e
echo "=== Setting up OneBuk WiFi Hotspot ==="

sudo apt install -y hostapd dnsmasq

# hostapd config
sudo tee /etc/hostapd/hostapd.conf > /dev/null << 'HOSTAPD'
interface=wlan0
driver=nl80211
ssid=OneBuk
hw_mode=g
channel=7
wmm_enabled=0
macaddr_acl=0
auth_algs=1
ignore_broadcast_ssid=0
wpa=2
wpa_passphrase=physics2024
wpa_key_mgmt=WPA-PSK
rsn_pairwise=CCMP
HOSTAPD

sudo sed -i 's|#DAEMON_CONF=""|DAEMON_CONF="/etc/hostapd/hostapd.conf"|' /etc/default/hostapd

# dnsmasq config
sudo tee /etc/dnsmasq.conf > /dev/null << 'DNSMASQ'
interface=wlan0
dhcp-range=192.168.4.2,192.168.4.30,255.255.255.0,24h
address=/#/192.168.4.1
DNSMASQ

# Static IP for wlan0
sudo tee -a /etc/dhcpcd.conf > /dev/null << 'DHCPCD'
interface wlan0
    static ip_address=192.168.4.1/24
    nohook wpa_supplicant
DHCPCD

sudo systemctl enable hostapd dnsmasq
sudo systemctl start hostapd dnsmasq

echo ""
echo "Hotspot configured:"
echo "  SSID:     OneBuk"
echo "  Password: physics2024"
echo "  URL:      http://192.168.4.1"
echo ""
echo "Students connect to 'OneBuk' WiFi then open http://192.168.4.1"
echo "Reboot the Pi to activate the hotspot."
