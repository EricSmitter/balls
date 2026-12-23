# BLE starter guide for the juggling balls

Dec 21, 2026 · XIAO nRF52840 Sense, CircuitPython 11

## 1. Your design, in Bluetooth vocabulary

The sync system in your project description (no device in charge, any-to-any, highest version wins, base station optional) maps onto the **connectionless** side of BLE. Nobody pairs or connects. Every ball is both:

- a **broadcaster**: it *advertises*, shouting a small packet into the air every so often
- an **observer**: it *scans*, listening for other balls’ packets

That matters because most BLE tutorials teach the *connected* model first (central and peripheral, GATT services and characteristics, like a phone talking to a heart-rate strap). You will need that later for a phone base station, but it is the wrong tool for ball-to-ball sync. Connections are one-to-one, take time to set up, and someone has to be in charge.

Side note on the word “mesh”: there is an official Bluetooth Mesh standard, but CircuitPython does not implement it. What you have designed is a hand-rolled version of the trick Bluetooth Mesh uses underneath, called *managed flooding*: everyone rebroadcasts the newest state they have heard, and a version number stops old news from winning. Keep that term in mind; it is a good search phrase when you get stuck.

## 2. Core concepts you need

### Advertising channels and timing

BLE uses 40 radio channels in the 2.4 GHz band. Three of them (37, 38, 39) are reserved for advertising. Each time a ball advertises, it sends the same packet once on each of the three channels, back to back. This is an *advertising event*.

Two timing knobs control everything:

- **Advertising interval**: time between advertising events. The spec adds a random delay of 0 to 10 ms to each one so two devices with the same interval don’t collide forever.
- **Scan interval and scan window**: the scanner listens on one channel for *window* ms, every *interval* ms, then rotates to the next channel. If window equals interval, you listen 100% of the time.

The chance a given packet is heard depends on how those overlap. You will measure this yourself in Challenge 5 rather than take my word for it.

### No acknowledgements

Advertising is fire-and-forget. There is no ACK, no retry, and two balls that transmit at the same instant on the same channel can both be lost. Reliability comes only from **repetition**: you keep advertising your current state over and over, so a missed packet gets replaced by the next one. Your version-number design already assumes this, which is good.

### Packet anatomy (legacy advertising)

A legacy advertising payload is **31 bytes**, total. It is a list of *AD structures*, each shaped like this:

```
[ length (1 byte) ][ type (1 byte) ][ data (length - 1 bytes) ]
```

The length byte counts the type byte plus the data, not itself. Common types:

- `0x01` Flags (almost always present, usually 3 bytes total)
- `0x09` Complete local name
- `0xFF` Manufacturer specific data. The first 2 data bytes are a company ID, **little-endian**. `0xFFFF` is reserved for testing and is what you should use for a hobby project.

Your sync payload belongs in a manufacturer data structure. Work out the byte budget yourself: start from 31, subtract the flags structure, subtract the length, type and company ID overhead of the manufacturer structure, and see what is left for ball ID, group ID, version, mode and BPM. Then decide how many bits each field actually needs.

The nRF52840 also supports BLE 5 **extended advertising** (up to 255 bytes). Don’t reach for it yet. Not every phone scans for it, and if your payload fits in legacy, legacy is simpler and better supported.

### Addresses and RSSI

Each board has a 6-byte address (on nRF parts, usually a *random static* address generated from the chip’s unique ID). Every received packet also comes with an **RSSI**, the received signal strength in dBm. It is negative, closer to zero means stronger, and it is noisy. You could use RSSI to ignore balls across the room (a crude way to keep two juggling groups apart), but treat it as a rough hint, not a distance.

### The version number, and two traps in it

Two questions to think about before you write any sync code. I’m not answering these, they are yours.

1. **Wraparound.** If version is 1 byte, it goes 254, 255, 0. Under a naive `>` comparison, 0 looks older than 255 and the group freezes. Look up *serial number arithmetic* (RFC 1982). It is a short read and the core idea is one modular-arithmetic comparison you can derive yourself.
2. **Ties.** Two balls (or the base station and a ball) bump to the same version at nearly the same moment with different modes. Everyone must reach the same answer without talking it over. What deterministic tie-breaker could every ball apply independently, using only what is in the packets?

### Power

This is where the radio design meets your battery. Scanning keeps the receiver on, and the receiver is expensive. Advertising is short bursts of transmit. You have the nRF52840 Product Specification in the project files: find the radio current consumption table (TX at 0 dBm and RX at 1 Mbps, with the DC/DC regulator on). The average-current idea you need is a duty-cycle weighted sum:

```latex
\bar{I} = \sum_i d_i \, I_i, \qquad \sum_i d_i = 1
```

```latex
t_{\text{battery}} \approx \frac{C_{\text{mAh}}}{\bar{I}_{\text{mA}}}
```

Here d\_i is the fraction of time spent in state i (scanning, transmitting, CPU active, sleeping, LEDs on) and I\_i is the current drawn in that state. Plug in your 300 mAh cell and a few scan duty cycles and you will see very quickly why “scan 100% of the time” and “long battery life” don’t coexist. The SK9822 LEDs will probably dwarf the radio, so include them.

## 3. Libraries for your stack

You’re on CircuitPython 11 with `adafruit_ble` already in your library list, which is the right choice. Here’s how the pieces stack up.

| Layer | What it is | When you touch it |
| --- | --- | --- |
| `_bleio` | Built into the CircuitPython firmware. Raw radio, adapter, addresses. | Rarely. Only if `adafruit_ble` hides something you need. |
| `adafruit_ble` | Friendly Python layer on top of `_bleio`. | All the time. |
| `adafruit_ble.advertising` | `Advertisement` base class, plus field helpers such as `ManufacturerDataField`. | Defining your sync packet. |
| `adafruit_ble.advertising.standard` | Ready-made advertisement types, such as `ProvideServicesAdvertisement`. | When a phone needs to find and connect to a ball. |
| `adafruit_ble.services.nordic.UARTService` | A serial-port-like service over a connection. | Later, for a phone or debug base station. |
| `adafruit_ble_broadcastnet` | Adafruit library that broadcasts sensor readings in custom advertisements. | Read its source, don’t install it. It is a real worked example of a custom manufacturer-data advertisement, the same pattern you need. |

The `BLERadio` object is your entry point. The methods you’ll use most are `start_advertising()`, `stop_advertising()`, `start_scan()` and `stop_scan()`. Read the docstring for `start_scan()` carefully, especially `timeout`, `minimum_rssi`, `interval`, `window` and `active`, because those arguments are exactly the timing knobs from section 2.

One behaviour to understand before Challenge 4: `start_scan()` is a Python **generator**. You loop over it with `for` and it hands you advertisements as they arrive. While you are inside that loop, nothing else in your program runs. Your IMU sampling and LED animation would stall. So you’ll need a plan for breaking out (the `timeout` argument, or a time check inside the loop) and interleaving radio work with everything else.

### Tools you’ll want (not code)

- **nRF Connect for Mobile** (Nordic, free, Android and iOS). Scans and shows raw advertising bytes, RSSI and intervals. This is your oscilloscope for BLE. Install it before Challenge 1.
- **Bluefruit Connect** (Adafruit, free). Useful later for UART connections.

### When you port to C++

You’ll have two main paths. The Arduino route uses Seeed’s nRF52 board package, which includes Adafruit’s Bluefruit library (a close relative of what you’re using now). The nRF Connect SDK (Zephyr) route is Nordic’s own and much more capable, including a real Bluetooth Mesh stack, at the cost of a much steeper learning curve. Nothing you learn in sections 1 and 2 changes between them, since it’s the radio protocol, not the library.

### Possible gotcha

CircuitPython has a “BLE workflow” that lets you edit files over Bluetooth, and on nRF boards it can make the board advertise on its own. I’m not certain how it behaves on the XIAO with CircuitPython 11. If you see a mystery advertisement from your own board in nRF Connect, or `start_advertising()` errors out, check the CircuitPython docs for the BLE workflow and how to turn it off.

## 4. Coding challenges

Each level builds on the previous one. For each, I’ve listed what to build, how you’ll know it works, and a question to answer from your results. Bring your code and answers back to this thread and I’ll review them.

### Level 1: Hello, advertising

**Build:** One board advertises a packet with a name you’ll recognise. Nothing else.

**Done when:** You can find it in nRF Connect, see its address, and watch the raw bytes.

**Answer:** Decode the raw advertisement bytes by hand into its AD structures (length, type, data). Then walk 1 m, 3 m and 10 m away and note RSSI at each. Look up the *inverse square law* and *log-distance path loss*, then decide what shape of curve you should expect if you plot RSSI against distance, and whether your numbers fit it.

### Level 2: The listener

**Build:** A second board scans and prints only packets from your Level 1 board (filter by name or address), with RSSI and a timestamp.

**Done when:** You see a steady stream of your board’s packets and nothing else.

**Answer:** Set the advertiser to a known interval. Count packets received per second. Is it the number you expected? If it’s lower, list every reason from section 2 that could explain it.

### Level 3: Your own packet

**Build:** Define an `Advertisement` subclass that carries manufacturer data with company ID `0xFFFF` and two fields: a ball ID and a mode number. The scanner decodes and prints both.

**Done when:** Changing the mode on the advertiser (edit and reload is fine) changes what the scanner prints, and you can point to the exact bytes in nRF Connect.

**Answer:** Fill in your full byte budget for the real sync payload (ball ID, group ID, version, mode, BPM). How many bytes is it, and how many of the 31 are left?

### Level 4: Both roles at once, first sync

**Build:** Every board runs the same code. It advertises its current state *and* scans for others. Show the mode on the onboard RGB LED. When a board hears a newer version, it adopts that mode and starts advertising it. Trigger a mode change on one board somehow (the XIAO has no user button, so a jumper wire to ground on a pin, a tap detected by the IMU, or a serial command all work).

**Done when:** You change the mode on any one board and all the others follow.

**Answer:** First, find out whether the board can advertise and scan at the same time, or whether you have to alternate. Test it, don’t assume. Then measure propagation time from mode change to last board following. What sets that time?

### Level 5: Measure the channel

**Build:** The sender puts an incrementing packet counter in its payload. The receiver logs every counter value it sees, with timestamps, to a file (your `boot.py` write-mode setup works here).

**Done when:** You have logs for at least three advertising intervals and two scan window settings.

**Answer:** Gaps in the counter are lost packets. Compute packet loss rate and the distribution of time between received packets for each setting, in Octave or Power BI. Treat this the way you treated your accelerometer still-runs: mean, standard deviation, histogram. Which setting gives the best latency per milliamp, using your power estimate from section 2?

### Level 6: Groups, late joiners, and the traps

**Build:** Add group ID. Run two groups at once and show they change independently. Power one board off, change the mode, power it back on, and show it catches up without being touched.

**Done when:** All of the above works, plus two forced edge cases: start the version near 255 and show wraparound doesn’t freeze the group, and trigger near-simultaneous changes on two boards and show they always agree.

**Answer:** What’s the worst-case time for a late joiner to catch up, and what does it depend on?

### Bonus: Keep the lights smooth

Combine Level 4 with a simple LED animation, and log your main loop’s period. Does scanning make the animation stutter? Measure the jitter (standard deviation of loop period) with and without the radio. This is the problem you’ll fight hardest when the peak-colour mode, the IMU and the radio all share one loop, and it’s also a fair test of where CircuitPython’s limits are before you port to C++.

## Sources

- [Adafruit CircuitPython BLE: advertising API](https://docs.circuitpython.org/projects/ble/en/latest/advertising.html)
- [Adafruit CircuitPython BLE: examples](https://docs.circuitpython.org/projects/ble/en/latest/examples.html)
- [Getting Started with CircuitPython and Bluetooth Low Energy (Adafruit Learn)](https://learn.adafruit.com/circuitpython-nrf52840?view=all)
- [RFC 1982, Serial Number Arithmetic](https://www.rfc-editor.org/rfc/rfc1982)
- nRF52840 Product Specification v1.5, in your project files (radio current consumption)
- Bluetooth Core Specification, Vol 6 Part B (advertising channels, advDelay) and the Assigned Numbers document (AD types, company IDs). Cited from memory, not re-checked today.
