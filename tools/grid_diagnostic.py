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
    handle.controlWrite(0x21, 0x09, 0x0300, INTERFACE, packet)

def send_interrupt(handle, data):
    packet = list(data)
    if len(packet) < 64:
        packet += [0] * (64 - len(packet))
    else:
        packet = packet[:64]
    handle.interruptWrite(ENDPOINT_OUT, bytes(packet), timeout=1000)

def main():
    context = usb1.USBContext()
    handle = context.openByVendorIDAndProductID(VENDOR_ID, PRODUCT_ID)
    if not handle: return

    try:
        try: handle.detachKernelDriver(INTERFACE)
        except: pass
        handle.claimInterface(INTERFACE)

        print("--- GRID MAPPING DIAGNOSTIC ---")
        print("This will light up 'Column 0' (Indices 0-5) in RED.")
        
        # Unlock
        send_control(handle, [0x08, 0x01, 0x01, 0x05, 0x00, 0x08, 0x01])
        # Header
        send_control(handle, [0x12, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00])

        # Packets
        # We try lighting up just the first 6 slots (Index 0 to 5)
        # If the user says it's a perfect row, then it's column-indexed!
        full_data = [0x00, 0, 0, 0] * 128
        
        # Light up first 6 slots in RED
        for i in range(6):
            full_data[i*4 : (i+1)*4] = [0x00, 255, 0, 0]

        for i in range(8):
            send_interrupt(handle, full_data[i*64 : (i+1)*64])

        # Keymaps (standard)
        key_map = [0x00, 0x01, 0x01, 0xe5, 0x01, 0x26, 0x81, 0x26, 0x01, 0x27, 0x81, 0x27, 0x81, 0xe5, 0x01, 0x50, 0x81, 0x50, 0x01, 0xe5, 0x01, 0x16, 0x81, 0x16, 0x81, 0xe5, 0x01, 0x08, 0x81, 0x08, 0x01, 0x06, 0x81, 0x06, 0x01, 0x17, 0x81, 0x17, 0x01, 0x12, 0x81, 0x12, 0x01, 0x15, 0x81, 0x15, 0x01, 0x2c, 0x81, 0x2c, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]
        send_control(handle, [0x11, 0x00, 0x01, 0x03, 0x00, 0x00, 0x00])
        for _ in range(3): send_interrupt(handle, key_map)
        send_control(handle, [0x11, 0x00, 0x02, 0x03, 0x00, 0x00, 0x00])
        for _ in range(3): send_interrupt(handle, key_map)

        # Apply
        send_control(handle, [0x08, 0x02, 0x33, 0x05, 0x32, 0x08, 0x01])
        print("Done. Is it a vertical line? (ESC to Left CTRL)")

    finally:
        handle.releaseInterface(INTERFACE)
        handle.close()

if __name__ == "__main__":
    main()
