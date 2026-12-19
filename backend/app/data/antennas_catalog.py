"""Combined 20-antenna catalog (10 omnidirectional + 10 directional)."""

from app.data.antennas_dir import DIRECTIONAL_ANTENNAS
from app.data.antennas_omni import OMNIDIRECTIONAL_ANTENNAS

ALL_ANTENNAS: list[dict] = OMNIDIRECTIONAL_ANTENNAS + DIRECTIONAL_ANTENNAS
ANTENNAS_BY_ID: dict[str, dict] = {a["id"]: a for a in ALL_ANTENNAS}
