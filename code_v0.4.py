import time
import storage
import board
import digitalio
import busio
from adafruit_lsm6ds.lsm6ds3trc import LSM6DS3TRC
from adafruit_lsm6ds import AccelRange, Rate


#CONSTANTS -- Edit here to change parameters
SAMPLE_SIZE = 5000 #How many samples to take while onbat


imu_pwr = digitalio.DigitalInOut(board.IMU_PWR) #create power object to target
imu_pwr.direction = digitalio.Direction.OUTPUT #set it to OUTPUT
led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT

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
    return imu_sens, i_ts

def blink(time_on, time_off, cycles):
    x = 0
    while x < cycles:
        led.value = False
        time.sleep(time_on)
        led.value = True
        time.sleep(time_off)
        x += 1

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
    count = 0
    data_csv = []
    while count < SAMPLE_SIZE: #Our sample size is the loop end state
        x, y, z, mag, timestamp = get_sample(imu_sens, i_ts) #Get a mag reading
        data_csv.append(f'{x},{y},{z},{mag},{timestamp}\n') #Add each datapoint to the temp list
        count += 1
    append_rows(data_csv)
    blink(0.3,0.5,10)

if fs_writable(): #Run the readonly check before running main()
    main()
else:
    blink(0.5,0.5,10)