import usb1

VENDOR_ID = 0x1E7D
PRODUCT_ID = 0x3246

def debug_device():
    context = usb1.USBContext()
    handle = context.openByVendorIDAndProductID(VENDOR_ID, PRODUCT_ID)
    if not handle:
        print("Device not found")
        return

    device = handle.getDevice()
    print(f"Device: {device}")
    
    for config in device:
        print(f"Config: {config.getConfigurationValue()}")
        for interface in config:
            # interface is an iterator of settings
            settings = list(interface)
            if not settings:
                 continue
            interface_number = settings[0].getNumber()
            print(f"  Interface: {interface_number}")
            for setting in settings:
                print(f"    Setting alternate: {setting.getAlternateSetting()}")
                print(f"      Class: {setting.getClass()}, SubClass: {setting.getSubClass()}, Protocol: {setting.getProtocol()}")
                for endpoint in setting:
                    print(f"      Endpoint: {endpoint.getAddress()}")

if __name__ == "__main__":
    debug_device()
