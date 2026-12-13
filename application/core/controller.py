
import glob
import os
from dataclasses import dataclass


@dataclass
class Controller:
    name: str
    device_path: str
    vendor: str = ""
    product: str = ""


class ControllerManager:
    """
    Wykrywanie kontrolerów przez interfejs Linux /dev/input.
    Obsługuje kontrolery DualSense, DualShock 4
    oraz inne kontrolery zgodne z systemem.
    """

    def __init__(self):
        self.controllers = []

    def scan(self):
        self.controllers.clear()

        for device in glob.glob("/dev/input/event*"):
            name, vendor, product = self._read_device_info(device)

            if not name:
                continue

            lower_name = name.lower()

            keywords = [
                "wireless controller",
                "dualsense",
                "dualshock",
                "playstation",
                "xbox",
                "gamepad",
                "controller",
                "joystick"
            ]

            if any(word in lower_name for word in keywords):
                self.controllers.append(
                    Controller(
                        name=name,
                        device_path=device,
                        vendor=vendor,
                        product=product
                    )
                )

        return self.controllers

    @staticmethod
    def _read_device_info(device):
        try:
            event_name = os.path.basename(device)
            uevent_path = f"/sys/class/input/{event_name}/device/uevent"

            with open(uevent_path, "r", encoding="utf-8") as file:
                data = file.read()

            name = ""
            vendor = ""
            product = ""

            for line in data.splitlines():
                if line.startswith("NAME="):
                    name = line.split("=", 1)[1].strip('"')

                elif line.startswith("PRODUCT="):
                    parts = line.split("=", 1)[1].split("/")
                    if len(parts) >= 3:
                        vendor = parts[1]
                        product = parts[2]

            return name, vendor, product

        except (OSError, PermissionError):
            return "", "", ""

    def get_names(self):
        return [controller.name for controller in self.controllers]


if __name__ == "__main__":
    manager = ControllerManager()

    print("Skanowanie kontrolerów BIGOS...\n")

    devices = manager.scan()

    if not devices:
        print("Nie wykryto kontrolerów.")
    else:
        for index, controller in enumerate(devices, start=1):
            print(f"{index}. {controller.name}")
            print(f"   Urządzenie: {controller.device_path}")

