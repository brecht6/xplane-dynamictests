from inspect import _void
from pathlib import Path
import tempfile

class ScriptBuilder:
    def __init__(self):
        # temp file to write the script to
        _, name = tempfile.mkstemp()
        self.file = Path(name)

        # add header and load the plane
        with open(self.file, "w", encoding="UTF-8") as file:
            file.write('A\n' +
                       '1000\n' +
                       'CLI_SCRIPT\n')
            # disable logging
            for i in range(200):
                file.write(f"dref set sim/network/dataout/data_to_disk[{i}] 0\n")

            # plane to load
            file.write('acf "Aircraft/Custom/Test/test.acf"\n')

            
            file.write('wait 3\n')

    def get_script_file(self) -> Path:
        return self.file

    def add_script(self, script: Path) -> None:
        # append the script to the whole script
        with open(script, "r", encoding="UTF-8") as script_file, open(self.file, "a", encoding="UTF-8") as temp_file:
            temp_file.write(script_file.read() + "\n")

    def start_logging(self) -> None:
        with open(self.file, "a", encoding="UTF-8") as file:
            file.write(
                "dref set sim/network/dataout/data_to_disk[1] 1\n"  + # time
                "dref set sim/network/dataout/data_to_disk[17] 1\n" + # vlieghouding (pitch, roll, headings)
                "dref set sim/network/dataout/data_to_disk[16] 1\n" + # hoeksnelheden
                "dref set sim/network/dataout/data_to_disk[3] 1\n"  + # snelheden (incl airspeed)
                "dref set sim/network/dataout/data_to_disk[20] 1\n" + # alitude, longitude en altitude
                "wait 1\n"
            )
    