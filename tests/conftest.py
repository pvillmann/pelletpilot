import pathlib
import sys

# The app package lives in pelletpilot/app (the Home Assistant app folder)
sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "pelletpilot" / "app"))
