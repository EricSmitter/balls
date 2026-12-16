import time
import storage
import board
import digitalio
import busio
from adafruit_lsm6ds.lsm6ds3trc import LSM6DS3TRC
from adafruit_lsm6ds import AccelRange, Rate, GyroRange


#CONSTANTS -- Edit here to change parameters
SAMPLE_SIZE = 3000 #How many samples to take while onbat
WINDOW_SIZE = 5 #How many samples to store
AIR_THRESH = 4 #m/s this is the magnitude we're looking for to say "board is airborne"
BATCH_SIZE = 100 #How many samples to log before writing to disk





imu_pwr = digitalio.DigitalInOut(board.IMU_PWR) #create power object to target
imu_pwr.direction = digitalio.Direction.OUTPUT #set it to OUTPUT

COLORS = {
    "off": (False, False, False),
    "red": (True, False, False),
    "green": (False, True, False),
    "blue": (False, False, True),
    "yellow": (True, True, False)
}

led_blue = digitalio.DigitalInOut(board.LED_BLUE)
led_blue.switch_to_output(value = True)
led_green = digitalio.DigitalInOut(board.LED_GREEN)
led_green.switch_to_output(value = True)
led_red = digitalio.DigitalInOut(board.LED_RED)
led_red.switch_to_output(value = True)

leds = (led_red,led_green, led_blue)

def set_color(leds, name):
    for pin, on in zip(leds, COLORS[name]):
        pin.value = not on

def blink(leds, on_s, off_s, cycles, name="off"):
    for _ in range(cycles):
        set_color(leds, name)
        time.sleep(on_s)
        set_color(leds, "off")
        time.sleep(off_s)


def fs_writable(): #This function checks if the filesystem is readonly to avoid fs corruption
    mount = storage.getmount('/')
    return not mount.readonly

def setup():
    i_ts = time.monotonic_ns() // 1000000
    imu_pwr.value = True #sensor is powered off by default
    time.sleep(0.1) #Give it a beat to init
    bus = busio.I2C(board.IMU_SCL, board.IMU_SDA) #Init the i2c bus
    imu_sens = LSM6DS3TRC(bus) #Create an imu object that reads from the bus
    imu_sens.accelerometer_range = AccelRange.RANGE_16G #Set range
    imu_sens.accelerometer_data_rate = Rate.RATE_416_HZ #set read rate
    imu_sens.gyro_data_rate = Rate.RATE_416_HZ
    imu_sens.gyro_range = GyroRange.RANGE_1000
    
    return imu_sens, i_ts


def get_sample(imu_sens, i_ts):
    meas = imu_sens.acceleration #take a measurement
    x, y, z = meas #unpack each x,y,z value
    mag = ((x ** 2) + (y ** 2) + (z ** 2)) ** (1/2) #sqrt of x^2y^2z^2 gives us an acceleration magnitude
    c_ts = time.monotonic_ns() #c_ts = current timestamp of the nth sample
    timestamp = (c_ts // 1000000) - i_ts #subtract the (i_ts = initial timestamp) 
    return x, y, z, mag, timestamp

def append_rows(data):
    with open('data.csv', 'a') as f:
        f.write("".join(data))

def main():
    imu_sens, i_ts = setup()
    time.sleep(1)
    with open('data.csv', 'w') as f:
        f.write('x,y,z,magnitude,timestamp,airborne\n')
    window = []
    #FLAGS
    airborne = False
    count = 0
    data_csv = []
    while count < SAMPLE_SIZE: #Our sample size is the loop end state
        x, y, z, mag, timestamp = get_sample(imu_sens, i_ts) #Get a mag reading
        window.append(mag) #track the last measurement
        if len(window) > WINDOW_SIZE: #Track a window
            del window[0] #Drop the oldest
        airborne = max(window) < AIR_THRESH #The comparison lets us assign bool val in one line
        set_color(leds, 'blue') if airborne else set_color(leds, 'off') #LED is active low so behaves opposite to airborne flag
        data_csv.append(f'{x},{y},{z},{mag},{timestamp},{int(airborne)}\n') #Add each datapoint to the temp list
        if len(data_csv) >= BATCH_SIZE: #once every 100 measures write to csv
            append_rows(data_csv)
            data_csv.clear()
        count += 1
    append_rows(data_csv)
    with open('data_log.txt', 'w') as f:
        f.write(f'total elapsed time: {timestamp / 1000}s')
    blink(leds, 0.3,0.5,5, "yellow")

if fs_writable():
    blink(leds, 0.1, 0.1, 5, "green") #Run the readonly check before running main()
    main()
else:
    blink(leds, 0.5, 0.5, 3, "red")
    