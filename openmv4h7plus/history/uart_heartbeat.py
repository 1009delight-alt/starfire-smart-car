from pyb import UART
import time

uart = UART(3, 115200)
while True:
    uart.write(b"$HB:IDLE,20#\r\n")
    print("HB sent")
    time.sleep_ms(500)
