import minimalmodbus
import serial
import csv
import time
import datetime
from w1thermsensor import W1ThermSensor

# Initialize the Modbus connection to PZEM-017
instrument = minimalmodbus.Instrument('/dev/ttyUSB0', 1)  # Adjust port and address as needed
instrument.serial.baudrate = 9600
instrument.serial.bytesize = 8
instrument.serial.parity = serial.PARITY_NONE
instrument.serial.stopbits = 1
instrument.serial.timeout = 1  # Timeout in seconds

# Initialize the temperature sensor (DS18B20)
try:
    temp_sensor = W1ThermSensor()
except Exception as e:
    print(f"Warning: could not initialize temperature sensor at startup: {e}")
    temp_sensor = None

# Generate a unique filename using the current date and time
timestr = time.strftime("%Y%m%d-%H%M%S")
filename = f"data_{timestr}.csv"

# CSV Fieldnames (added "temperature")
fieldnames = ["voltage", "current", "power", "energy", "temperature", "current_hour", "current_min", "current_sec"]

# Write CSV Header
with open(filename, 'w', newline='') as csv_file:
    csv_writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
    csv_writer.writeheader()

# Continuous Logging
while True:
    try:
        # Reading voltage and current from PZEM-017
        voltage = instrument.read_register(0x0000, number_of_decimals=2, functioncode=4)
        current = instrument.read_register(0x0001, number_of_decimals=2, functioncode=4)
        power_low = instrument.read_register(0x0002, functioncode=4)
        power_high = instrument.read_register(0x0003, functioncode=4)
        power = (power_high << 16) + power_low
        energy_low = instrument.read_register(0x0004, 2, functioncode=4)
        energy_high = instrument.read_register(0x0005, 2, functioncode=4)
        energy = ((energy_high << 16) + energy_low)

        # Reading temperature from DS18B20 (separately, so a temp read failure doesn't kill the whole loop)
        try:
            temperature = temp_sensor.get_temperature() if temp_sensor else None
        except Exception:
            temperature = None

        # Current time
        current_hour = datetime.datetime.now().hour
        current_min = datetime.datetime.now().minute
        current_sec = datetime.datetime.now().second

        # Write data to CSV
        with open(filename, 'a', newline='') as csv_file:
            csv_writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
            csv_writer.writerow({
                "voltage": voltage,
                "current": current,
                "power": power,
                "energy": energy,
                "temperature": temperature,
                "current_hour": current_hour,
                "current_min": current_min,
                "current_sec": current_sec,
            })

        # Print data to console
        temp_str = f"{temperature:.2f} C" if temperature is not None else "N/A"
        print(f"Voltage: {voltage} V, Current: {current} A, Power: {power * 0.1} W, Energy: {energy} Wh, Temp: {temp_str}, Time: {current_hour}:{current_min}:{current_sec}")
        time.sleep(1)

    except minimalmodbus.NoResponseError:
        print("No response from the PZEM-017 device. Check connections.")
    except minimalmodbus.InvalidResponseError:
        print("Invalid response from the PZEM-017 device.")
    except Exception as e:
        print(f"An error occurred: {e}")