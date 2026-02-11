import usb1
import time

VENDOR_ID = 0x1E7D
PRODUCT_ID = 0x3246

def device_write(handle, report_id, interface, data):
    packet = list(data)
    if len(packet) < 64:
        packet += [0] * (64 - len(packet))
    else:
        packet = packet[:64]
    try:
        handle.controlWrite(0x21, 0x09, 0x0300 | report_id, interface, bytes(packet))
    except: pass

def main():
    context = usb1.USBContext()
    handle = context.openByVendorIDAndProductID(VENDOR_ID, PRODUCT_ID)
    if not handle: return
    
    print("--- SCANNING ALL INTERFACES ---")
    
    for iface in [0, 1, 2, 3]:
        print(f"Testing Interface: {iface}...")
        try:
            handle.detachKernelDriver(iface)
        except: pass
        try:
            handle.claimInterface(iface)
        except: continue

        # Try to send a RED command
        # Many Suora-like keyboards use Report 4 or 5
        for rid in [4, 5, 0x0B]:
            device_write(handle, rid, iface, [rid, 0x11, 0x00, 0x00] + [255, 0, 0] * 18)
            device_write(handle, rid, iface, [rid, 0x06, 0x01, 0x00]) # Apply
        
        time.sleep(1.0)
        handle.releaseInterface(iface)

    handle.close()

if __name__ == "__main__":
    main()
