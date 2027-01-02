import discord

from functions.music.video_identity import get_video_id, same_video
import re
from classes.gif import Gif
from private_store.runtime import get_store

class User():

    def __init__(self, id, name=None):
        self.id = str(id)
        self.name = name
        self.data = self.read_data()
        self.load()

    def read_data(self) -> dict:
        store = get_store()
        data = store.get("discord_users", self.id, {})
        if not isinstance(data, dict):
            raise TypeError(
                f"Invalid user data for Discord ID {self.id}"
            )
        if not data:
            store.set("discord_users", self.id, data)
        return data

    def load(self):
        self.alias = self.data.get('alias', {})
        self.interactions = self.data.get('interactions', {})
        self.perms = self.data.get('perms', 'default')
        self.reactions = self.data.get('reactions', {})
        self.responses = self.data.get('responses', {})
        self.favlist = self.data.get('favlist', {})
        self.playlists = self.data.get('playlists', {})
        self.playlists_visibility = self.data.get("playlists_visibility", False)
        self.default_playlist = self.data.get('default_playlist', None)
        self.gamble_lists = self.data.get('gamble_lists', {})
        self.full_command_alias = self.data.get('full_command_alias', {})
        self.ai_dialogues = self.data.get('ai_dialogues', {})
        self.selected_ai_dialogue = self.data.get("selected_ai_dialogue", "Main")
        self.emojis = self.data.get("saved_emojis", {})

    def data_update(self, key, value):
        store = get_store()
        store.update_field(
            "discord_users",
            self.id,
            key,
            value,
        )
        self.data = store.get("discord_users", self.id, {})
        self.load()

    def _mutate_data(self, key, mutator, default=None):
        store = get_store()
        result = store.mutate_field(
            "discord_users",
            self.id,
            key,
            mutator,
            default=default,
        )
        self.data = store.get("discord_users", self.id, {})
        self.load()
        return result


    def set_perms(self, access_level):
        if self.perms == access_level:
            return 0
        self.data_update("perms", access_level)
        return 1

    def clear_favlist(self) -> dict:
        self._mutate_data("favlist", lambda favlist: {})

    def add_to_favlist(self, song: dict):
        def add(favlist):
            video_id = get_video_id(song)
            if video_id is None:
                return 0
            if any(same_video(existing_url, song) for existing_url in favlist):
                return 0
            favlist[song["webpage_url"]] = song["title"]
            return 1
        return self._mutate_data("favlist", add, default={})

    def remove_from_favlist(self, target) -> str | None:
        def remove(favlist):
            if isinstance(target, int):
                if target > len(favlist) or target < 1:
                    return None
                url = list(favlist)[target - 1]
            else:
                url = next(
                    (url for url in favlist if same_video(url, target)),
                    None,
                )
            return favlist.pop(url) if url is not None else None
        return self._mutate_data("favlist", remove, default={})

    def show_favlist(self, page=0) -> str:
        if self.favlist == {}:
            return 'Your favlist is empty!'
        songs = list(self.favlist.values())
        start = page * 20
        end = start + 20
        result = ''
        for index, title in enumerate(songs[start:end], start=start + 1):
            result += f'{index}. {title}\n'
        if not result:
            return 'No songs on this page.'
        return result

    def add_reaction(self, text, reaction):
        def add(reactions):
            if text in reactions:
                return 0
            reactions[text] = reaction
            return 1
        return self._mutate_data("reactions", add, default={})

    def add_response(self, text, response):
        def add(responses):
            if text in responses:
                return 0
            responses[text] = response
            return 1
        return self._mutate_data("responses", add, default={})

    def delete_reaction(self, text):
        def remove(reactions):
            if text not in reactions:
                return 0
            del reactions[text]
            return 1
        return self._mutate_data("reactions", remove, default={})

    def delete_response(self, text):
        def remove(responses):
            if text not in responses:
                return 0
            del responses[text]
            return 1
        return self._mutate_data("responses", remove, default={})
    
    def update_alias(self, alias_key, alias_value):
        def update(alias):
            alias[alias_key] = alias_value
            return 1
        return self._mutate_data("alias", update, default={})

    def add_interaction(self, other, type):
        store = get_store()
        def increment(interactions):
            if type not in interactions:
                interactions[type] = {}
            if not isinstance(interactions[type], dict):
                raise TypeError(
                    f"Invalid interaction data for type: {type}"
                )
            interactions[type][other.id] = (
                interactions[type].get(other.id, 0) + 1
            )
            return interactions[type][other.id]
        result = store.mutate_field(
            "discord_users",
            self.id,
            "interactions",
            increment,
            default={},
        )
        self.data = store.get("discord_users", self.id, {})
        self.load()
        return result
    
    def delete_alias(self, alias_key):
        def remove(alias):
            if alias_key not in alias:
                return 0
            del alias[alias_key]
            return 1
        return self._mutate_data("alias", remove, default={})

    def check_interaction(self, other, type):
        if not type in self.interactions:
            return 0
        if not other.id in self.interactions[type]:
            return 0
        return self.interactions[type][other.id]

    async def get_random_gif(self, type, message):
        url = Gif(None, None, type, None).select_random()
        if not url:
            await message.channel.send("Looks like there are no gifs of the specified type. Consider adding some before running this command.")
            return None
        return url
    
    async def hug(self, other, message):
        url = await self.get_random_gif("hug", message)
        if not url:
            return
        num_hugs = self.add_interaction(other, "hug")
        if num_hugs == 1:
            await self.send_embed(message, f"{self.name} hugs {other.name}! That's their first hug!", url)
        else:
            await self.send_embed(message, f"{self.name} hugs {other.name}! That's {num_hugs} hugs now!", url)
    
    async def kiss(self, other, message):
        url = await self.get_random_gif("kiss", message)
        if not url:
            return
        num_kisses = self.add_interaction(other, "kiss")
        if num_kisses == 1:
            await self.send_embed(message, f"{self.name} kisses {other.name}! That's their first kiss!", url)
        else:
            await self.send_embed(message, f"{self.name} kisses {other.name}! That's {num_kisses} kisses now!", url)

    async def bite(self, other, message):
        url = await self.get_random_gif("bite", message)
        if not url:
            return
        num_bites = self.add_interaction(other, "bite")
        if num_bites == 1:
            await self.send_embed(message, f"{self.name} bites {other.name}! That's their first bite!", url)
        else:
            await self.send_embed(message, f"{self.name} bites {other.name}! That's {num_bites} bites now!", url)

    async def pat(self, other, message):
        url = await self.get_random_gif("pat", message)
        if not url:
            return
        num_pats = self.add_interaction(other, "pat")
        if num_pats == 1:
            await self.send_embed(message, f"{self.name} pats {other.name}! That's their first pat!", url)
        else:
            await self.send_embed(message, f"{self.name} pats {other.name}! That's {num_pats} pats now!", url)

    async def bonk(self, other, message):
        url = await self.get_random_gif("bonk", message)
        if not url:
            return
        num_bonks = self.add_interaction(other, "bonk")
        if num_bonks == 1:
            await self.send_embed(message, f"{self.name} bonks {other.name}! That's their first bonk!", url)
        else:
            await self.send_embed(message, f"{self.name} bonks {other.name}! That's {num_bonks} bonks now!", url)

    async def spank(self, other, message):
        num_spanks = self.add_interaction(other, "spank")
        if num_spanks == 1:
            await message.channel.send(f"{self.name} gave <@{other.id}> a spank! That's their first spank!")
        else:
            await message.channel.send(f"{self.name} gave <@{other.id}> a spank! That's {num_spanks} spanks now!")

    async def lick(self,  message):
        url = await self.get_random_gif("lick", message)
        if not url:
            return
        await self.send_embed(message, None, url)

    async def send_embed(self, message, title, url):
        embed = discord.Embed(
            title=title,
            color =0xE8D1EA,
        )
        embed.set_image(
            url = url
        )
        await message.channel.send(embed = embed)

    def playlist_create(self, name):
        if not isinstance(name, str):
            return False
        name = " ".join(name.replace(",", " ").split())
        # " -" is reserved by the prefix source-exclusion grammar, while
        # " as " is reserved by playlist copy/merge syntax.
        if (
            not name
            or re.search(r"\s-(?=\S)", name)
            or re.search(r"\s+as\s+", name, re.IGNORECASE)
        ):
            return False

        def create(playlists):
            if name in playlists:
                return False
            playlists[name] = {}
            return True
        return self._mutate_data("playlists", create, default={})

    def playlist_merge(self, source_names, new_name, delete_sources=False):
        """Merge two playlists, optionally deleting their sources after creation."""
        if not isinstance(new_name, str):
            return "invalid_name"
        new_name = " ".join(new_name.replace(",", " ").split())
        if (
            not new_name
            or re.search(r"\s-(?=\S)", new_name)
            or re.search(r"\s+as\s+", new_name, re.IGNORECASE)
        ):
            return "invalid_name"

        source_names = [" ".join(str(name).split()) for name in source_names]
        if len(source_names) != 2 or any(not name for name in source_names):
            return "invalid_sources"

        def merge(playlists):
            if any(name not in playlists for name in source_names):
                return "missing_source"
            # Reusing one of the source names is safe only when source deletion
            # was explicitly requested: the merged data replaces that source in
            # this same atomic mutation, while the other source is removed.
            if new_name in playlists and (
                not delete_sources or new_name not in source_names
            ):
                return "already_exists"

            merged = {}
            for source_name in source_names:
                for song_url, title in playlists[source_name].items():
                    if any(same_video(existing_url, song_url) for existing_url in merged):
                        continue
                    merged[song_url] = title

            playlists[new_name] = merged
            if delete_sources:
                for source_name in set(source_names):
                    if source_name != new_name:
                        del playlists[source_name]
            return len(merged)

        return self._mutate_data("playlists", merge, default={})

    def playlist_rename(self, old_name, new_name):
        """Rename a playlist without changing its contents."""
        if not isinstance(new_name, str):
            return "invalid_name"
        new_name = " ".join(new_name.replace(",", " ").split())
        if (
            not new_name
            or re.search(r"\\s-(?=\\S)", new_name)
            or re.search(r"\\s+as\\s+", new_name, re.IGNORECASE)
        ):
            return "invalid_name"

        old_name = " ".join(str(old_name).split())

        def rename(playlists):
            if old_name not in playlists:
                return "missing_source"
            if old_name == new_name:
                return "same_name"
            if new_name in playlists:
                return "already_exists"
            playlists[new_name] = playlists.pop(old_name)
            return "renamed"

        return self._mutate_data("playlists", rename, default={})

    def playlist_delete(self, name):
        def remove(playlists):
            if name not in playlists:
                return False
            del playlists[name]
            return True
        return self._mutate_data("playlists", remove, default={})

    def add_to_playlist(self, playlist, song):
        def add(playlists):
            if playlist not in playlists:
                raise KeyError(f"Playlist not found: {playlist}")
            video_id = get_video_id(song)
            if video_id is None:
                return False
            if any(same_video(existing_url, song) for existing_url in playlists[playlist]):
                return False
            playlists[playlist][song["webpage_url"]] = song["title"]
            return True
        return self._mutate_data("playlists", add, default={})


    def remove_from_playlist(self, playlist, target):
        def remove(playlists):
            if playlist not in playlists:
                raise KeyError(f"Playlist not found: {playlist}")
            songs = playlists[playlist]
            if isinstance(target, int):
                if target < 1 or target > len(songs):
                    return None
                song_url = list(songs)[target - 1]
            else:
                song_url = next(
                    (url for url in songs if same_video(url, target)),
                    None,
                )
            return songs.pop(song_url) if song_url is not None else None
        return self._mutate_data("playlists", remove, default={})


    def set_playlists_visibility(self, value):
        self.data_update("playlists_visibility", value)

    def create_full_command_alias(self, key, value):
        def create(alias):
            alias[key] = value
        self._mutate_data("full_command_alias", create, default={})

    def delete_full_command_alias(self, key):
        def remove(alias):
            alias.pop(key, None)
        self._mutate_data("full_command_alias", remove, default={})

    def create_ai_dialogue(self, name):
        def create(dialogues):
            if name in dialogues:
                return False
            dialogues[name] = []
            return True
        self._mutate_data("ai_dialogues", create, default={})

    def set_selected_ai_dialogue(self, name):
        if name not in self.ai_dialogues:
            self.create_ai_dialogue(name)
        self.data_update("selected_ai_dialogue", name)

    def clear_selected_ai_dialogue(self):
        dialogues = self.ai_dialogues
        name = self.selected_ai_dialogue
        if not name in dialogues:
            return False
        del dialogues[name]
        self.data_update("ai_dialogues", dialogues)
        self.set_selected_ai_dialogue("Main")
        return True

    def add_message_to_ai_dialogue(self, dialogue_name, message):
        def add_message(dialogues):
            if not dialogue_name in dialogues:
                dialogues[dialogue_name] = []
            dialogues[dialogue_name].append(message)
            return True
        self._mutate_data("ai_dialogues", add_message, default={})

    def add_song_rating(self, song_url, value):
        from functions.database.runtime import get_database_repository

        return get_database_repository().add_song_rating(
            self.id,
            song_url,
            value,
        )

    def get_all_songs(self):
        #optimized to quickly retrieve all songs of an already created User instance
        songs = {}
        for playlist in self.playlists.values():
            songs.update(playlist)
        return songs

    def save_emoji(self, key, value):
        def add(emojis):
            emojis[key] = value
            return 1
        return self._mutate_data("saved_emojis", add, default={})

    def remove_saved_emoji(self, key):
        def remove(emojis):
            if not key in emojis:
                return 0
            del emojis[key]
            return 1
        return self._mutate_data("saved_emojis", remove, default={})
                