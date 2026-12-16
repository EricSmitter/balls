from adafruit_ble import BLERadio
from adafruit_ble.advertising.standard import ProvideServicesAdvertisement
import time

radio = BLERadio()
radio.name = "NODE A"
ad = ProvideServicesAdvertisement()
ad.complete_name = "NODE A"

def scan():
    print("scanning")
    found = set()
    end_time = time.monotonic() + 30
    for entry in radio.start_scan(timeout=60, minimum_rssi=-80, interval=0.1, window=0.05, active=False):
        addr = entry.address
        if addr not in found:
            print(entry)
        found.add(addr)

    print("scan done")

def advertise():
    print("Broadcasting for 30s")
    radio.start_advertising(ad)
    time.sleep(5)





#advertise()
#scan()