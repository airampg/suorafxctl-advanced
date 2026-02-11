import usb1
import time
import sys

VENDOR_ID = 0x1E7D
PRODUCT_ID = 0x3246
INTERFACE = 3
ENDPOINT_OUT = 0x06  # From Wireshark capture

def main():
    context = usb1.USBContext()
    handle = context.openByVendorIDAndProductID(VENDOR_ID, PRODUCT_ID)
    if not handle:
        print("Device not found")
        return

    print(f"Captured Endpoint 0x06 confirmed. Starting Direct Interrupt Injection...")

    try:
        # On Windows, we must be careful with claiming
        try:
            handle.detachKernelDriver(INTERFACE)
        except:
            pass
        handle.claimInterface(INTERFACE)

        # Let's try to mimic the 'Section' packet or a color packet
        # Frame 1491 showed a sequence starting with 00 01 01...
        
        # Test 1: Send a Red Row 0 to the Interrupt Endpoint
        # We'll try the same data format we used before, but over the Interrupt pipe
        print("Test 1: Sending Row 0 RED via Interrupt Endpoint 0x06...")
        # Format A: [0x00, ReportID, Command, ...]
        # Note: Some interrupt writes expect the Report ID as the first byte if using HID.
        # But Wireshark showed '00 01 01...' starting at the data offset.
        
        row_red = [0x00, 0x05, 0x11, 0x00] + [255, 0, 0] * 18
        if len(row_red) < 64:
            row_red += [0] * (64 - len(row_red))
        
        try:
            handle.interruptWrite(ENDPOINT_OUT, bytes(row_red), timeout=1000)
            print("  Write successful.")
        except Exception as e:
            print(f"  Write failed: {e}")

        # Test 2: Send the 'Apply' command via Interrupt
        print("Test 2: Sending Apply command via Interrupt...")
        apply_cmd = [0x00, 0x05, 0x06, 0x01, 0x00]
        if len(apply_cmd) < 64:
            apply_cmd += [0] * (64 - len(apply_cmd))
        handle.interruptWrite(ENDPOINT_OUT, bytes(apply_cmd), timeout=1000)

        # Pulse check
        time.sleep(1)
        
    finally:
        handle.releaseInterface(INTERFACE)
        handle.close()

if __name__ == "__main__":
    main()
