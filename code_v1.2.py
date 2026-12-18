import time
import storage
import board
import digitalio
import busio
import array
import gc
from adafruit_lsm6ds.lsm6ds3trc import LSM6DS3TRC
from adafruit_lsm6ds import AccelRange, Rate, GyroRange

#CONSTANTS -- Edit here to change parameters
SAMPLE_SIZE = 2000 #How many samples to take while onbat
WINDOW_SIZE = 3 #How many samples to store
AIR_THRESH = 2 #m/s this is the magnitude we're looking for to say "board is airborne"
COLS = ('ax', 'ay', 'az', 'gx', 'gy', 'gz', 'air', 'release', 'catch', 'ts')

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
    imu_sens.gyro_range = GyroRange.RANGE_2000_DPS
    imu_sens.gyro_data_rate = Rate.RATE_416_HZ
    return imu_sens, i_ts


def get_sample(imu_sens, i_ts):
    gx, gy, gz = imu_sens.gyro #Gyro/Accelerometer return tuple[float,float,float]
    ax, ay, az = imu_sens.acceleration 
    mag = ((ax ** 2) + (ay ** 2) + (az ** 2)) ** (1/2) #sqrt of ax^2y^2z^2 gives us an acceleration magnitude
    c_ts = time.monotonic_ns() #c_ts = current timestamp of the nth sample
    timestamp = (c_ts // 1000000) - i_ts #subtract the (i_ts = initial timestamp) 
    return timestamp, gx, gy, gz, ax, ay, az, mag

def write_csv(log):
    with open("data.csv", "w") as f:
        f.write(",".join(COLS) + "\n")
        for i in range(SAMPLE_SIZE):
            f.write(','.join(str(log[c][i]) for c in COLS) + "\n")
        
def init_log():
    log = dict()
    log["ax"] = array.array('f', [0.0] * SAMPLE_SIZE)
    log["ay"] = array.array('f', [0.0] * SAMPLE_SIZE)
    log["az"] = array.array('f', [0.0] * SAMPLE_SIZE)
    log["gx"] = array.array('f', [0.0] * SAMPLE_SIZE)
    log["gy"] = array.array('f', [0.0] * SAMPLE_SIZE)
    log["gz"] = array.array('f', [0.0] * SAMPLE_SIZE)
    log["air"] = array.array('B', [0] * SAMPLE_SIZE)
    log["release"] = array.array('B', [0] * SAMPLE_SIZE)
    log["catch"] = array.array('B', [0] * SAMPLE_SIZE)
    log["ts"] = array.array('L', [0] * SAMPLE_SIZE)
    gc.collect()
    return log

def testing_calibration(imu_sens):
    imu_sens.reset()
    

def main():
    imu_sens, i_ts = setup() #Create imu objects using the setup function. i_ts is the setup timestamp
    testing_calibration(imu_sens)
    #imu_sens, i_ts = setup()
    log = init_log()
    time.sleep(1)
    window = []
    
    #FLAGS
    airborne = False
    catch = False
    release = False
    prev_airborne = False
    
    for i in range(SAMPLE_SIZE): #Our sample size is the loop end state
        timestamp, gx, gy, gz, ax, ay, az, mag = get_sample(imu_sens, i_ts) #Get a mag reading
        window.append(mag) #track the last measurement
        if len(window) > WINDOW_SIZE: #Track a window
            del window[0] #Drop the oldest
        catch = False
        release = False #Default these to False
        if i > 3:
            airborne = max(window) < AIR_THRESH #The comparison lets us assign bool val in one line
            if prev_airborne and not airborne: #If the last airborne flag was true, and this one is not, catch
                catch = True
            if not prev_airborne and airborne: #if the last airborne flag was false, and this one is not, release
                release = True
        
        if catch:
            set_color(leds, 'red')
        elif release:
            set_color(leds, 'green')
        elif airborne:
            set_color(leds, 'blue')
        else:
            set_color(leds, 'off')
        
        prev_airborne = airborne #Each loop, track the last state of airborne
        
        log["ax"][i] = ax
        log["ay"][i] = ay
        log["az"][i] = az
        log["gx"][i] = gx
        log["gy"][i] = gy
        log["gz"][i] = gz
        log["ts"][i] = timestamp
        log["catch"][i] = int(catch)
        log["release"][i] = int(release)
        log["air"][i] = int(airborne)
    
    write_csv(log)
    with open('data_log.txt', 'w') as f:
        f.write(f'total elapsed time: {timestamp / 1000}s')
    blink(leds, 0.3,0.5,5, "yellow")

if fs_writable():
    blink(leds, 0.1, 0.1, 5, "green") #Run the readonly check before running main()
    main()
else:
    blink(leds, 0.5, 0.5, 3, "red")
    init_log()
    print(gc.mem_free())