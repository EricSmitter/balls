# Light-up Juggling Balls

**Overview**
*This project is the realization of an idea that I came up with along with a friend of mine. He noticed that his LED juggling balls are a bit finnicky to use, lighting modes must be set individually on each ball with a single button to cycle through different lighting modes which can be tedious. In addition, mode cycling is sequential via a single-button interface, so it's easy to click past the mode you want and difficult to know exactly what mode you're in. He challenged me to come up with a solution, and in concept I have.*  

*The solution I came up with is micro-controller driven LED juggling balls that communicate with eachother and some base station via BLE. The board I am using to drive this project is a Xiao NRF52840 Sense. Code is currently being written in circuitPython with plans to port to C++ once the code is either finalized or limitations of circuit python are reached. Currently, the project is in the R&D phase; I am working to understand throw physics, BLE communication, lighting modes, and physical design.*

# Hardware & Technical Specs
- Main Board: Xiao nrf52840 Sense, by Seeed Studio
- Programming Language: Adafruit CircuitPython 11.0.0 (later C++)
- Libraries: Adafruit; BLE, bus_device, lsm6ds, register
- LED Lights: SK9822 SPI RGB Pixel LED Strip (will cut to fit final form)
- Power Supply: 3.7V, 300mAh, 1.11Wh LiPo batteries

# Current Project Stae
- code.py is written with a focus on data acquisition to inform aspects of the final product
- boot.py is written allowing the board to toggle between readonly and write modes so that code can be quickly iterated upon, and when testing it can write data to itself for later analysis
- The current device only utilizes the onboard LED to flag certain states; catch, release, and airborne. This is just so that I can visually determine state detection done by the main program
- The primary focus has been on throw physics and calculating states based on accelerometer and gyro data. I have been able to successfully determine airborne, catch, and throw states with acceptable levels of precision.
- The next big task that I am working on is to determine release velocity of any given ball. Using linear algebra and 3D linear transformations, we can interpret acceleration vectors based on orientation to isolate the vertical acceleration component. Orientation can be determined using gyro data and integrating constantly changing vectors after a known stationary state. At the moment, I am still working to understand the underlying mathematics of these calculations before implementing any code. The program only gathers data at the moment, calculations are being done by hand and visualized with PowerBI, GNU Octave, and Desmos 3D graphing.

# Feature Descriptions
## Meshing / Pairing
*The main problem that this product aims to solve is the interaction with the juggling balls. That is to say, it should be easy and intuitive to operate the lighting modes on the juggling balls, and there should be minimal friction to pairing $n$ balls. One should be able to activate 3 balls, add a 4th or 5th without having to interact with any individual ball. Finally, it should be possible to group balls such that two people could have their own sets of three and each group can change modes individually, or in sync.*

### Design Parameters of Mesh system
There should be no single device in charge, mode changes and sync states should be any to any. This will be achieved using transmit/receive cycles of the BLE system. The transmit payload may include a ball ID, group ID, version ID, and mode state. This payload allows the base station to operate as the driver of mode states; the first ball to lock onto a mode state change would then update its version ID, subsequent balls would then listen to the highest seen version ID, and match their mode accordingly. Each ball should be able to store all possible modes onboard to decrease payload size; upon receipt of a higher version ID than their own, they would update their current mode to match that of the higher version ID. For music reactive modes, the base station would be the music detector and include in the payload the currently detected BPM which each ball listening would pass as a parameter to their music mode function. If it is possible to create music detection using just the balls themselves, then they would vote on current BPM in a round-robin/quorum to filter out catches or other errant noise.  

### Additional Meshing Features
The nrf52840 board allows for various sleep states. This sleep state can be utilized in stationary states of the balls to preserve battery life. On wake, any ball should immediately look for distributed BLE payloads to make it easy for a ball to join a group. Using the accelerometer to determine sleep/wake states, it should be easy to just pickup a new ball and start juggling. A shake or other gesture may be used to achieve this. Primarily, the goal is to be able to pick up a new ball and add it to the current group without having to interact with the base station, and minimal interaction with the ball outside of picking it up.

## Base Station
This system will incorperate some unknown base station that is used to determine current operating mode of the group that it controls. This base station will be either a small remote, or a phone application. Given the friction involved in developing and publishing a phone application, the first goal will be to create the general base station logic, and implement using an additional micro-controller. In the current phase of development, little is known about the base station and the focus should be on meshing and lighting mode logic.

## Other Features
Ultimately the goal of this product is to create something that looks pretty, and is easy and intuitive to operate. The devices will leverage the NRF52840 Sense and its capabilities to achieve this. The balls should be able to detect when they are stationary and when they are not and assign sleep/wake states themselves based on these states. A wake gesture may be required to avoid unintentional activation. Sleep mode should be determined using a conditional timeout feature; if a ball is awake and does not detect another ball, or the base station it should quickly timeout to conserve battery life and put itself to sleep. The base station may be levereged in this aspect with some kind of off button that instructs all balls in its group to enter sleep mode, before turning itself off.  
Down the line it may be possible to incorperate other more advanced features such as throw counting, trick detection, haptic feedback, and programmable light shows. These advanced features are not the main goal of this project and all other primary features should be achieved first. Primary features include ease of operation, specified lighting modes, and BLE meshing.

# Lighting Modes (Conceptual)
*The following lists the desired lighting modes. The project should strive to make these all possible.*
## Peak Color Change
This mode seeks to utilize onboard accelerometer and gyro data to calculate the peak of any given throw. The final form should fade a color change from throw, to peak, and back to catch. Imagine you had two colors selected, say red and blue. The ball should "know" when it is in hand and will display the blue color. On each throw of any given ball, it should detect the start of the throw and begin fading to the second color (red). The ball should be distinctly red at exactly (or as close as possible) the peak of its trajectory. The vision is that the balls are running into some invisible ceiling, and changing color when they "hit" that ceiling. The mode may have one or two operating versions and may branch into two seperate modes. One sub-mode would be a color fade, so that the LEDs change color on their way up, are completely the second color at the top of their arc, and then fade back to the original color on their way down. The second sub-mode would feature hard-cut color changes at exactly the peak, or some window therein, such that when any ball hits it peak it switches to red, and then right back to blue.

## Airborne Color Change
Similar to peak color change, this mode would determine color by state. If it's airborne, it's one color, when in hand it's another. I would like to expand this as the throw physics get dialed in to include 3 colors, one per hand, and one for when it's in the air. It could detect a release, a catch, and an airborne state, and assign new colors after each state change.

## Music Reactive Pulsing
This mode will utilize some microphone, either on the ball itself, or on the base station. Using the microphone, it should be able to detect BPM of any music being played and pulse/change LED color and brightness to match the beat of the music being played.

## Spin Detect
Spin detect mode should utilize the onboard gyro to create a lighting effect based on the rotational velocity of any given ball. It may have a base lighting mode and then increases brightness with velocity. Depending on final construction of the balls, it may be possible to address certain LEDs based on spin axis of the ball. For instance, if the final design incorporates LEDs covering the inside sphere of the ball, it may be possible to address the LEDs on some spin axis seperately to be able to visualize spin with stripes along the axis of rotation. All other LEDs would be dimmed, or a different color, but the ultimate effect would be a visual demonstration of the spin axis.

## Normal / Base Modes
The final product should also include some list of 'standard' modes. These could include static colors, pulsing colors, fading colors and more. Balls should be individually addressable such that one could assign colors to each, or have them work together to create a lighting effect. Base modes may also be parameters that get passed to the above "flagship" modes. For instance, the airborne color change or spin detect, would create their own effect on top of some base mode such that the overall colors are pulsing, fading in/out, or changing colors, and then adding the flagship affect to those colors.

