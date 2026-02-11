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
    except Exception as e:
        pass

def main():
    context = usb1.USBContext()
    handle = context.openByVendorIDAndProductID(VENDOR_ID, PRODUCT_ID)
    if not handle: return
    try: handle.detachKernelDriver(INTERFACE)
    except: pass
    handle.claimInterface(INTERFACE)

    print("--- SCANNING FOR COLOR COMMAND (DETECTOR 2) ---")
    
    # Try different Report IDs for the color data
    report_ids = [0x05, 0x0B, 0x0C, 0x04]
    
    for rid in report_ids:
        print(f"Testing Report ID: {hex(rid)}...")
        
        # Try a few common 'Direct Mode' initializers first
        device_write(handle, 0, [0x08, 0x02, 0x10, 0x05, 0x32, 0x01, 0x00, 0xC5]) # Checksum for 0x08...
        device_write(handle, 0x05, [0x05, 0x06, 0x01, 0x01])
        
        # Send RED row data to this Report ID
        # Format A: [RID, 0x11, ROW, 0, R, G, B...]
        data_a = [rid, 0x11, 0x00, 0x00] + [255, 0, 0] * 18
        device_write(handle, rid, data_a)
        
        # Format B: [RID, 0, ROW, R, G, B...] (Used by some Suora clones)
        data_b = [rid, 0x00, 0x00] + [255, 0, 0] * 18
        device_write(handle, rid, data_b)

        # Apply
        device_write(handle, 0x05, [0x05, 0x06, 0x01, 0x00])
        device_write(handle, 0x0D, [0x0D, 0x01, 0x00, 0x00])
        
        time.sleep(1.0)

    handle.releaseInterface(INTERFACE)
    handle.close()

if __name__ == "__main__":
    main()
