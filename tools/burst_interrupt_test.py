import usb1
import time

VENDOR_ID = 0x1E7D
PRODUCT_ID = 0x3246
INTERFACE = 3
ENDPOINT_OUT = 0x06

def send_packet(handle, data):
    # Payload must be 64 bytes
    packet = list(data)
    if len(packet) < 64:
        packet += [0] * (64 - len(packet))
    else:
        packet = packet[:64]
    
    # We found that Swarm packets in Wireshark start with 00 01 01 
    # But those might be handshake. Raw color usually starts with RID (0x05)
    handle.interruptWrite(ENDPOINT_OUT, bytes(packet), timeout=1000)

def main():
    context = usb1.USBContext()
    handle = context.openByVendorIDAndProductID(VENDOR_ID, PRODUCT_ID)
    if not handle: return

    try:
        try: handle.detachKernelDriver(INTERFACE)
        except: pass
        handle.claimInterface(INTERFACE)

        print("--- BURST INTERRUPT INJECTION ---")
        print("This will send multiple guesses for the 'Color Activation' sequence.")
        
        # 1. Initialization Handshake (based on your capture)
        print("Step 1: Handshake...")
        # Your capture showed: 00 01 01 e2 01 e0 01 0b 81 0b 81 e2 81 e0
        # Let's try sending that back!
        handshake = [0x00, 0x01, 0x01, 0xe2, 0x01, 0xe0, 0x01, 0x0b, 0x81, 0x0b, 0x81, 0xe2, 0x81, 0xe0]
        send_packet(handle, handshake)
        time.sleep(0.1)

        # 2. Try the row update command over Interrupt
        print("Step 2: Sending Row 0 RED...")
        # We try both leading byte 00 and pure 05
        red_data = [0x05, 0x11, 0x00, 0x00] + [255, 0, 0] * 18
        send_packet(handle, red_data)
        
        # 3. Try a variant with leading 00 (common on Windows HID interrupt)
        red_data_v2 = [0x00, 0x05, 0x11, 0x00] + [255, 0, 0] * 18
        send_packet(handle, red_data_v2)

        # 4. Apply
        print("Step 3: Applying...")
        send_packet(handle, [0x05, 0x06, 0x01, 0x00])
        send_packet(handle, [0x00, 0x05, 0x06, 0x01, 0x00])
        
        print("Check your keyboard now!")

    finally:
        handle.releaseInterface(INTERFACE)
        handle.close()

if __name__ == "__main__":
    main()
