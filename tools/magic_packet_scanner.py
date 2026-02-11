import usb1
import time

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
        handle.controlWrite(0x21, 0x09, 0x0300 | report_id, INTERFACE, bytes(packet))
    except: pass

def main():
    context = usb1.USBContext()
    handle = context.openByVendorIDAndProductID(VENDOR_ID, PRODUCT_ID)
    if not handle: return
    try: handle.detachKernelDriver(INTERFACE)
    except: pass
    handle.claimInterface(INTERFACE)

    print("--- SCANNING FOR 'MAGIC START' PACKET ---")
    
    # Try different values for the first 4 bytes of Report 5
    for b2 in [0x00, 0x01, 0xFF]:
        for b3 in [0x00, 0x11, 0xFF]:
            print(f"Testing Start Packet: [0x05, 0x11, {hex(b2)}, {hex(b3)}]...")
            
            # Start
            device_write(handle, 5, [0x05, 0x11, b2, b3])
            time.sleep(0.1)
            
            # Color
            red_row = [0x05, 0x11, 0x00, 0x00] + [255, 0, 0] * 18
            device_write(handle, 5, red_row)
            
            # Stop/Apply
            device_write(handle, 5, [0x05, 0x11, 0xFF, 0x00]) # Common Stop
            device_write(handle, 0x0D, [0x0D, 0x01, 0x00, 0x00])
            
            time.sleep(1.0)
            
            # Reset to wave so we can see if it worked
            device_write(handle, 0, [0x08, 0x02, 0x03, 0x05, 0x32, 0x01, 0x00])
            time.sleep(0.5)

    handle.releaseInterface(INTERFACE)
    handle.close()

if __name__ == "__main__":
    main()
