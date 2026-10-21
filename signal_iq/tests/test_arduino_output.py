from signal_iq.outputs.arduino_output import ArduinoOutput, parse_status


class FakeSerial:
    """Stands in for the Uno: answers every L command with an S status line."""

    def __init__(self, flag="N", shows=None):
        self.flag = flag
        self.shows = shows          # fixed lights the board reports (None = echo the command)
        self.written = []
        self._out = b""
        self.fail = False

    def write(self, data):
        if self.fail:
            raise OSError("unplugged")
        self.written.append(data.decode())
        lights = self.shows or data.decode().strip().split(",")[1]
        self._out += f"S,{lights},{self.flag}\n".encode()

    @property
    def in_waiting(self):
        return len(self._out)

    def read(self, n):
        data, self._out = self._out[:n], self._out[n:]
        return data

    def close(self):
        pass


def test_parse_status():
    assert parse_status("S,GRRR,N") == {"lights": "GRRR", "fallback": False, "fault": False}
    assert parse_status("S,RRRR,F")["fallback"]
    assert parse_status("S,RRRR,X")["fault"]
    assert parse_status("garbage") is None
    assert parse_status("S,GRR,N") is None
    assert parse_status("S,GQRR,N") is None


def test_sends_commands_and_reads_back():
    fake = FakeSerial()
    out = ArduinoOutput(port="COM_TEST", serial_factory=lambda p, b: fake)
    out.apply(("G", "R", "R", "R"))
    assert fake.written == ["L,GRRR\n"]
    rb = out.read_back()
    assert rb["connected"] and rb["lights"] == "GRRR" and not rb["mismatch"]


def test_reports_fallback_and_mismatch():
    fake = FakeSerial(flag="F", shows="RRRG")    # board is running its own timer
    out = ArduinoOutput(port="COM_TEST", serial_factory=lambda p, b: fake)
    out.apply(("R", "G", "R", "R"))
    rb = out.read_back()
    assert rb["fallback"] and rb["mismatch"]


def test_unplug_marks_disconnected():
    fake = FakeSerial()
    out = ArduinoOutput(port="COM_TEST", serial_factory=lambda p, b: fake)
    fake.fail = True
    out.apply(("G", "R", "R", "R"))
    assert out.read_back()["connected"] is False
