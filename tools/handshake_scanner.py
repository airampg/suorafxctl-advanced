import usb1
import time
import sys

VENDOR_ID = 0x1E7D
PRODUCT_ID = 0x3246
INTERFACE = 3

def device_write(handle, report_id, data):
    packet = list(data)
    if len(packet) < 64:
        packet += [0] * (64 - len(packet))
    else:
        packet = packet[:64]
    try:
        handle.controlWrite(
            0x21,
            0x09,
            0x0300 | report_id,
            INTERFACE,
            bytes(packet),
        )
    except Exception:
        pass

def main():
    context = usb1.USBContext()
    handle = context.openByVendorIDAndProductID(VENDOR_ID, PRODUCT_ID)
    if not handle:
        print("Device not found")
        return

    try:
        handle.detachKernelDriver(INTERFACE)
    except:
        pass
    handle.claimInterface(INTERFACE)

    print("--- STARTING HANDSHAKE SCANNER ---")
    print("Watch the keyboard. We are looking for the RAINBOW TO STOP or FREEZE.")
    print("If it freezes, that Command ID is our secret key.")
    print("-" * 40)

    # Some common Roccat command bytes for Report 5
    # 0x02: Start, 0x06: Control, 0x09: Init, 0x0E: Live, 0x11: Lighting, 0x10: Direct
    commands_to_test = [0x02, 0x04, 0x06, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x10, 0x11, 0x12, 0x13]

    for cmd in commands_to_test:
        print(f"Testing Handshake Command: {hex(cmd)} ...")
        
        # 1. First, set 'Full Lit' mode so we have a clean state to observe
        # [0x08, 0x02, EFFECT_ID(1), SPEED, BRIGHTNESS, COLOR, ???]
        device_write(handle, 0, [0x08, 0x02, 0x01, 0x05, 0x32, 0x05, 0x00]) # Solid Aqua
        time.sleep(0.5)

        # 2. Send the 'Unlock' handshake variant
        # Try both 0x01, 0x01 and 0x01, 0x00 variants
        device_write(handle, 5, [0x05, cmd, 0x01, 0x01])
        time.sleep(0.2)
        
        # 3. Try to force a RED row. If the keyboard is 'unlocked', this should work!
        # [0x05, 0x11, ROW, 0, R, G, B...]
        red_data = [0x05, 0x11, 0x00, 0x00] + [255, 0, 0] * 18
        device_write(handle, 5, red_data)
        
        # 4. Apply
        device_write(handle, 5, [0x05, 0x06, 0x01, 0x00]) # Common apply
        
        time.sleep(2.0) # Observe for 2 seconds
        
        # Reset to wave to make sure we see the transition next time
        device_write(handle, 0, [0x08, 0x02, 0x03, 0x05, 0x32, 0x01, 0x00]) # Wave
        time.sleep(0.5)

    print("-" * 40)
    print("Scan complete. Did any command cause the keys to turn RED or stay Aqua while failing to return to Wave?")

    handle.releaseInterface(INTERFACE)
    handle.close()

if __name__ == "__main__":
    main()
