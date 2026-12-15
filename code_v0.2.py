import time
import storage
import board
import digitalio
import busio
from adafruit_lsm6ds.lsm6ds3trc import LSM6DS3TRC
from adafruit_lsm6ds import AccelRange, Rate

imu_pwr = digitalio.DigitalInOut(board.IMU_PWR) #create power object to target
imu_pwr.direction = digitalio.Direction.OUTPUT #set it to OUTPUT
lms = LSM6DS3TRC #shorthand to access the library class
led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT

def onBat(): #This function checks if the filesystem is readonly
    mount = storage.getmount('/')
    if mount.readonly:
        return False
    else:
        return True

def setup():
    i_ts = time.monotonic_ns() / 1000000
    imu_pwr.value = True #Turn on the imu_pwr
    time.sleep(0.1) #Give it a beat to turn on
    bus = busio.I2C(board.IMU_SCL, board.IMU_SDA) #Init the i2c bus
    imu_read = lms(bus) #Create an imu object that reads from the bus
    imu_read.accelerometer_range = AccelRange.RANGE_16G #Set range
    imu_read.accelerometer_data_rate = Rate.RATE_416_HZ #set read rate
    return imu_read, i_ts

def testing(imu_read):
    meas = imu_read.acceleration #take a measurement
    x, y, z = meas #unpack each x,y,z value
    magnitude = ((x ** 2) + (y ** 2) + (z ** 2)) ** (1/2) #calculate acceleration magnitude
    return magnitude

def data_cap(read, i_ts):
    c_ts = time.monotonic_ns()
    timestamp = (c_ts / 1000000) - i_ts
    mag = testing(read)
    return mag, timestamp


def writeCSV(data):
    with open('data.csv', 'a') as f:
        f.write("".join(data))

def main():
    read, i_ts = setup()
    time.sleep(1)
    with open('data.csv', 'w') as f:
        f.write('magnitude,timestamp,airborne')
    mag_mem = []
    #FLAGS
    airborne = False
    count = 0
    data_csv = []
    while count < 1000:
        mag, timestamp = data_cap(read, i_ts) #Get a mag reading
        mag_mem.append(mag) #track the last measurement
        if len(mag_mem) > 5: #Track a window
            del mag_mem[0] #Drop the oldest
        
        for x in mag_mem: #Check window
            if x < 4: #Continue if less than threshhold
                continue
            else: #If any value is greater than threshhold, break
                airborne = False
                led.value = True
                break
        else: #If the loop finishes, assume airborne, set airborne True
            airborne = True
            led.value = False
        
        data_csv.append(f'{mag},{timestamp},{airborne}\n') #Add each datapoint to the temp list
        if (count % 100) == 0 and len(data_csv) >= 100: #once every 100 measures write to csv
            writeCSV(data_csv)
            data_csv.clear()
        count += 1
    writeCSV(data_csv)

if onBat(): #Run the readonly check before running main()
    main()