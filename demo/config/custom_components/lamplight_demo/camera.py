"""Three drawn cameras for the demo house."""
from pathlib import Path

from homeassistant.components.camera import Camera

CAMERAS = {"doorbell": "Front gate", "front_door": "Front door", "living_room": "Living room"}


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([DrawnCamera(Path(hass.config.path("www", "demo", f"{key}.svg")), key, name) for key, name in CAMERAS.items()])


class DrawnCamera(Camera):
    _attr_should_poll = False

    def __init__(self, path, key, name):
        super().__init__()
        self.content_type = "image/svg+xml"
        self.entity_id = f"camera.{key}"
        self._attr_name = name
        self._path = path

    async def async_camera_image(self, width=None, height=None):
        return await self.hass.async_add_executor_job(self._path.read_bytes)
