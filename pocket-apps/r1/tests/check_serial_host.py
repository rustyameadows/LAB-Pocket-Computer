"""Exercise the real command-line helper against a Pocket endpoint over a Linux PTY."""
import json
import os
from pathlib import Path
import pty
import select
import subprocess
import sys
import tempfile
import time

R1 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R1))
from companion import Companion


def check():
    master, slave = pty.openpty()
    path = os.ttyname(slave)
    peer = Companion(lambda: time.monotonic_ns() // 1000000,
                     writer=lambda data: os.write(master, data), name="Pocket fixture", session="boot1")
    def invoke(*args, emit=None):
        with subprocess.Popen([sys.executable, "-B", str(R1 / "host_companion.py"), "--port", path,
                               "--timeout", "2", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
            deadline = time.monotonic() + 5
            sent = False
            while proc.poll() is None and time.monotonic() < deadline:
                if select.select([master], [], [], .04)[0]:
                    data = os.read(master, 512)
                    if data:
                        peer.feed(data)
                if emit and peer.online and not sent:
                    peer.send(emit)
                    sent = True
            if proc.poll() is None:
                proc.kill()
            out, err = proc.communicate()
            assert proc.returncode == 0, err
            peer.disconnect()
            return out

    try:
        assert "acknowledged msg" in invoke("send", "Trail open")
        assert peer.messages[-1]["body"] == "Trail open"
        assert "acknowledged notice" in invoke("notice", "Field update", "Bridge open")
        assert peer.notices[0]["title"] == "Field update"
        with tempfile.TemporaryDirectory() as folder:
            path_weather = Path(folder) / "reading.json"
            path_weather.write_text(json.dumps({"v":1,"type":"weather","data":{
                "place":"Ridge","temp_c":16,"high_c":20,"low_c":10,"condition":"Clear","humidity":61,
                "forecast":[["FRI",10,20]],"updated":"12:31"}}))
            assert "acknowledged weather" in invoke("weather", str(path_weather))
            assert peer.weather["place"] == "Ridge"
        line = invoke("listen", "--seconds", ".3", emit="Return traffic")
        assert json.loads(line)["body"] == "Return traffic"
        assert peer.messages[-1]["status"] == "delivered"
    finally:
        os.close(slave)
        os.close(master)
    print("PASS real serial CLI via PTY: send, notification, weather, listen and device delivery receipt")


if __name__ == "__main__":
    check()
