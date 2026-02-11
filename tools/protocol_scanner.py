import usb1
import time
import sys

VENDOR_ID = 0x1E7D
PRODUCT_ID = 0x3246
INTERFACE = 3

known_effects_names = {
    0x01: "full-lit",
    0x02: "breathing",
    0x03: "wave-rainbow",
    0x04: "fade-out",
    0x05: "snake",
    0x06: "ripple",
    0x07: "fade-in",
    0x08: "color-shift",
    0x09: "game-over",
    0x0A: "rain",
    0x0B: "spiral",
    0x0C: "scanner",
    0x0D: "radar",
    0x10: "direct",
}

def calculate_checksum(data):
    checksum = 0xFF
    for value in data:
        checksum -= value
    return checksum & 0xFF

def device_write(handle, report_id, data, use_checksum=True):
    packet = list(data)
    if use_checksum:
        packet.append(calculate_checksum(packet))
    
    # Pad to 64 bytes if needed
    if len(packet) < 64:
        packet += [0] * (64 - len(packet))
    elif len(packet) > 64:
        packet = packet[:64]

    try:
        handle.controlWrite(
            0x21,
            0x09,
            0x0300 | report_id,
            INTERFACE,
            bytes(packet),
        )
    except Exception as e:
        print(f"Error writing to Report {report_id}: {e}")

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

    print("--- STARTING PROTOCOL SCAN ---")
    print("Goal: Identify the 'Custom/Direct Mode' Effect ID.")
    
    # We will try setting effect IDs from 0 to 16 (0x10)
    # For each, we'll try to light up the top row in RED.
    for effect_id in range(33):
        # modify to check if effect id in known_effects
        print(f"Testing Effect ID: {hex(effect_id)} ({known_effects_names[effect_id] if effect_id in known_effects_names else 'Unknown'}) ...")
        
        # 1. Set Effect
        device_write(handle, 0, [0x08, 0x02, effect_id, 0x05, 0x32, 0x01, 0x00])
        time.sleep(0.5) # Wait for mode to settle

        # 2. Try to send RED data to Row 0
        red_data = [0x05, 0x11, 0x00, 0x00] + [255, 0, 0] * 18
        device_write(handle, 5, red_data, use_checksum=False)
        
        # 3. Apply Handshake/Flush
        device_write(handle, 5, [0x05, 0x06, 0x01, 0x00], use_checksum=False)
        device_write(handle, 0x0D, [0x0D, 0x01, 0x00, 0x00], use_checksum=False)

        time.sleep(5.0) # Stay on this ID for 5 second 
        
        # Ask user if they saw anything (we'll just pause every few iterations in a real scenario, 
        # but here we'll just run through and let user observe).
        # To make it visible, we pulse it.
    
    print("\nScan complete. If you saw the function keys turn RED at any point, let me know the number you noticed on screen.")
    
    handle.releaseInterface(INTERFACE)
    handle.close()

if __name__ == "__main__":
    main()
