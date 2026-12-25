from private_store.runtime import get_store

class Guild():

    def __init__(self, id):
        self.id = str(id)
        self.data = self.read_data()

    def read_data(self) -> dict:
        store = get_store()
        data = store.get("discord_guilds", self.id, {})
        if not isinstance(data, dict):
            raise TypeError(
                f"Invalid guild data for Discord ID {self.id}"
            )
        if not data:
            store.set("discord_guilds", self.id, data)
        return data
    
    def data_update(self, key, value):
        store = get_store()
        store.update_field(
            "discord_guilds",
            self.id,
            key,
            value,
        )
        self.data = store.get("discord_guilds", self.id, {})

    def set_voice_volume(self, value: float):
        self.data_update("volume", value)

    def get_voice_volume(self) -> float:
        return self.data.get("volume", 0.5)

    def set_voice_silent(self, value: bool):
        self.data_update("voice_silent", value)

    def get_voice_silent(self) -> bool:
        return self.data.get("voice_silent", False)