import storage
import board
import digitalio

write_pin = digitalio.DigitalInOut(board.D0)
write_pin.direction = digitalio.Direction.INPUT
write_pin.pull = digitalio.Pull.UP

if not write_pin.value:
    storage.remount('/', readonly=False)