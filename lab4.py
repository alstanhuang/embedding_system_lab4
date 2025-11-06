from bluepy.btle import Peripheral, Scanner, DefaultDelegate, UUID, BTLEException

# 定義你 STM32 BLE GATT characteristic 的 128-bit UUID
ACC_SERVICE_UUID      = UUID("00000000-0001-11e1-9ab4-0002a5d5c51b")  
ACC_CHAR_UUID         = UUID("00000001-0001-11e1-ac36-0002a5d5c51b")  # characteristic_a: 加速度
FREQ_CHAR_UUID        = UUID("00000002-0001-11e1-ac36-0002a5d5c51b")  # characteristic_b: 取樣頻率
CCCD_UUID             = UUID(0x2902)                                  # 標準 CCCD

class MyDelegate(DefaultDelegate):
    def __init__(self, acc_handle):
        super().__init__()
        self.acc_handle = acc_handle

    def handleNotification(self, cHandle, data):
        if cHandle == self.acc_handle:
            # 假設字串格式：timestamp(2 bytes)+X/Y/Z各2bytes
            if len(data) == 8:
                ts = int.from_bytes(data[0:2], 'little')
                x = int.from_bytes(data[2:4], 'little', signed=True)
                y = int.from_bytes(data[4:6], 'little', signed=True)
                z = int.from_bytes(data[6:8], 'little', signed=True)
                print(f"> Time:{ts:6} X:{x} Y:{y} Z:{z}")
            else:
                print(f"> Raw Data: {data.hex()}")

def main():
    # --- Step 1: 掃描尋找 STM32 裝置 ---
    scanner = Scanner()
    print("Scanning BLE devices (10s)...")
    devices = scanner.scan(10.0)
    addr_list = []
    for idx, dev in enumerate(devices):
        print(f"{idx}: {dev.addr} ({dev.addrType}), RSSI={dev.rssi} dB")
        for (_, desc, value) in dev.getScanData():
            print(f"   {desc} = {value}")
        addr_list.append(dev.addr)

    # --- Step 2: 選擇目標並連線 ---
    number = int(input("Enter your device number: "))
    device_mac = addr_list[number]

    print(f"Connecting to {device_mac} ...")
    dev = None
    try:
        dev = Peripheral(device_mac, addrType='public') # 根據你的STM32設定型態 (public/random)
        print("Connected.")

        # --- Step 3: 設定加速度計取樣頻率 ---
        freq_hz = int(input("請輸入想要的加速度採樣頻率(Hz)："))
        freq_bytes = freq_hz.to_bytes(2, 'little')
        freq_char = dev.getCharacteristics(uuid=FREQ_CHAR_UUID)[0]
        freq_char.write(freq_bytes, withResponse=True)
        print(f"Wrote sampling frequency: {freq_hz} Hz.")

        # --- Step 4: 訂閱加速度 characteristic 的 notifies ---
        acc_char = dev.getCharacteristics(uuid=ACC_CHAR_UUID)[0]
        acc_handle = acc_char.getHandle()
        dev.withDelegate(MyDelegate(acc_handle))

        # 開啟 CCCD notification
        cccd_handle = acc_handle + 1
        dev.writeCharacteristic(cccd_handle, b"\x01\x00", withResponse=True)
        print("Subscribed for notifications (acceleration data).")

        # --- Step 5: 監聽 notify 節點並顯示資料 ---
        print("Listening for acceleration notifications...")
        while True:
            if dev.waitForNotifications(5.0):
                continue
            print(".", end="", flush=True)
    except BTLEException as e:
        print(f"Bluetooth error: {e}")
    finally:
        if dev:
            dev.disconnect()
            print("Disconnected.")

if __name__ == '__main__':
    main()
