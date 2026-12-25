import os
import threading
from datetime import datetime


class Logger:
    def __init__(self, slozka="logs"):
        if slozka:
            os.makedirs(slozka, exist_ok=True)

        self.zamek = threading.Lock()
        cas_startu = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        pid = os.getpid()
        self.cesta_souboru = os.path.join(slozka, f"prubeh_{cas_startu}_PID{pid}.log")

        with open(self.cesta_souboru, "w", encoding="utf-8") as soubor:
            pass

    def zapis(self, zprava, uroven="INFO", zdroj="HLAVNI", do_konzole=True):
        cas = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        radek = f"[{cas}] [{uroven}] [{zdroj}] {zprava}"

        with self.zamek:
            if do_konzole:
                print(radek)
            with open(self.cesta_souboru, "a", encoding="utf-8") as soubor:
                soubor.write(radek + "\n")
                soubor.flush()
                os.fsync(soubor.fileno())