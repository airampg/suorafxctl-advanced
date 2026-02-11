import usb1
import time

# Roccat Suora FX IDs
VENDOR_ID = 0x1e7d
PRODUCT_ID = 0x3246
INTERFACE = 3
ENDPOINT_OUT = 0x06

def calculate_checksum(data):
    return (0xFF - sum(data)) & 0xFF

def send_control(handle, data):
    cs = calculate_checksum(data)
    packet = bytes(data + [cs])
    print(f"Sending Control: {packet.hex()}")
    handle.controlWrite(0x21, 0x09, 0x0300, INTERFACE, packet)

def send_interrupt(handle, data):
    # Payload must be exactly 64 bytes
    packet = list(data)
    if len(packet) < 64:
        packet += [0] * (64 - len(packet))
    else:
        packet = packet[:64]
    # print(f"Sending Interrupt: {bytes(packet[:8]).hex()}...")
    handle.interruptWrite(ENDPOINT_OUT, bytes(packet), timeout=1000)

def main():
    context = usb1.USBContext()
    handle = context.openByVendorIDAndProductID(VENDOR_ID, PRODUCT_ID)
    if not handle:
        print("Device not found!")
        return

    try:
        try: handle.detachKernelDriver(INTERFACE)
        except: pass
        handle.claimInterface(INTERFACE)

        print("--- FULL CUSTOM COLOR INJECTION (BLUE) ---")

        # 1. Unlock Custom Mode
        # Fragment: 08010105000801e7
        send_control(handle, [0x08, 0x01, 0x01, 0x05, 0x00, 0x08, 0x01])

        # 2. Color Header (Report 12 says 8 color packets follow)
        # Fragment: 12000008000000e5
        send_control(handle, [0x12, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00])

        # 3. Send 8 packets of Blue (00 00 00 FF)
        print("Sending BLUE color data...")
        blue_data = [0x00, 0x00, 0x00, 0xFF] * 16 # 16 keys per 64-byte packet
        for i in range(8):
            send_interrupt(handle, blue_data)
        
        # 4. Key Assignment Header (Report 11 says 3 packets follow)
        # Fragment: 11000103000000ea
        send_control(handle, [0x11, 0x00, 0x01, 0x03, 0x00, 0x00, 0x00])

        # 5. Key Assignment Data (Extracted from your capture)
        # This tells the keyboard which physical LEDs to turn on.
        key_assignments = [
            0x00, 0x01, 0x01, 0xe5, 0x01, 0x26, 0x81, 0x26, 0x01, 0x27, 0x81, 0x27, 0x81, 0xe5, 0x01, 0x50, 
            0x81, 0x50, 0x01, 0xe5, 0x01, 0x16, 0x81, 0x16, 0x81, 0xe5, 0x01, 0x08, 0x81, 0x08, 0x01, 0x06, 
            0x81, 0x06, 0x01, 0x17, 0x81, 0x17, 0x01, 0x12, 0x81, 0x12, 0x01, 0x15, 0x81, 0x15, 0x01, 0x2c, 
            0x81, 0x2c, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
        ]
        
        # We'll send it 3 times as requested by header
        for i in range(3):
            send_interrupt(handle, key_assignments)

        # 6. Key Assignment Sequence Part 2
        # Fragment: 11000203000000e9
        send_control(handle, [0x11, 0x00, 0x02, 0x03, 0x00, 0x00, 0x00])

        # Send it 3 times again
        for i in range(3):
            send_interrupt(handle, key_assignments)

        # 7. Final Apply (Effect 0x33)
        # Fragment: 0802330532080182
        print("Applying settings...")
        send_control(handle, [0x08, 0x02, 0x33, 0x05, 0x32, 0x08, 0x01])

        print("\nCHECK YOUR KEYBOARD! It should be BLUE!")

    finally:
        handle.releaseInterface(INTERFACE)
        handle.close()

if __name__ == "__main__":
    main()
