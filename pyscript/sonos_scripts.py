import aiohttp
import asyncio
import aiofiles
from bs4 import BeautifulSoup
import re
import time
import random
import datetime, time
import json
from utils import download_file, fetch,  get_album_art, determine_if_song_exists, media_string_is_valid
import yaml
from pathlib import Path

state.persist('pyscript.media_metadata')
state.persist('pyscript.dab_radio_art_urls')
state.persist('pyscript.sonos_art_urls')
state.persist('pyscript.sonos_media_content_ids')
state.persist("pyscript.retained_audiostream_slugs")

state.persist("pyscript.kokken_media_channel")
state.persist("pyscript.entre_media_channel")
state.persist("pyscript.stue_media_channel")
state.persist("pyscript.spisestue_media_channel")

rayo_media = None
#default_radio_station = "NPO Radio 2"
#default_radio_station = "Random album"
#default_radio_station = "Random station"
default_radio_station = "Default radio preset"

# Group leader
main_media_player = "media_player.kokken"

@service
@time_trigger("cron(0 3 * * *)")
def refresh_sonos_media():
    art_attrs = state.getattr("pyscript.sonos_art_urls") or {}
    media_attrs = state.getattr("pyscript.sonos_media_content_ids") or {}

    playlists = media_player.browse_media(
        entity_id = "media_player.kokken", 
        media_content_type= "favorites_folder", 
        media_content_id= "object.container.playlistContainer"
    )
    streams = media_player.browse_media(
        entity_id = "media_player.kokken", 
        media_content_type= "favorites_folder", 
        media_content_id= "object.item.audioItem.audioBroadcast"
    )

    for media in [streams['media_player.kokken'], playlists['media_player.kokken']]:
        for child in media.children:
            art_attrs[child.title] = child.thumbnail
            media_attrs[child.title] = child.media_content_id

    for slug in get_rayo_media().keys():
        art_attrs[slug] = get_rayo_media()[slug]["image_url"]
        media_attrs[slug] = "x-rincon-mp3radio://" + get_rayo_media()[slug]["premium_url"]
        
    art_attrs["lucky-station"] = "/local/buddha_lucky.png?v1"

    media_attrs["nj16"]= "x-rincon-mp3radio://http://192.168.1.20:8000/nj16.mp3"
    art_attrs["nj16"] = "/local/nj16_logo_v5.jpeg?v1"

    for channel_id,thumbnail in get_radiogarden_media().items():
        title = get_radiogarden_channel_name(channel_id)
        media_attrs[title] = get_radiogarden_media_content_id(channel_id)
        art_attrs[title] = thumbnail

    dab_radio_art_url_attrs = state.getattr("pyscript.dab_radio_art_urls") or {}
    dab_radio_art_url_attrs["DAB/preset/2"] = "/local/p2_logo.png"
    dab_radio_art_url_attrs["DAB/preset/3"] = "/local/p3_logo.png"
    dab_radio_art_url_attrs["DAB/preset/4"] = "/local/p4_logo.png"
    dab_radio_art_url_attrs["DAB/preset/5"] = "/local/p6_logo.png"
    dab_radio_art_url_attrs["DAB/preset/6"] = "/local/p8_logo.png"
    dab_radio_art_url_attrs["DAB/preset/7"] = "/local/p5_logo.png?v=2"

    state.set("pyscript.dab_radio_art_urls", "ok", dab_radio_art_url_attrs)
    state.set("pyscript.sonos_art_urls", "ok", art_attrs)
    state.set("pyscript.sonos_media_content_ids", "ok", media_attrs)

@service
@time_trigger("cron(0 2 * * *)")
def refresh_rayo_media():
    global rayo_media
    service.call("shell_command", "refresh_rayo_media")
    rayo_media = None

def get_radiogarden_media():
    return {
        "mqdXmYNU": "/local/dubshack_logo.png?v1",
        "-KZR7rZZ": "/local/ancient_fm_logo.jpeg?v1",
        "wkqEBcYB": "/local/radio_krimi_logo.jpeg?v1",
        "dN4PocpR": "/local/radio_worm_logo.png?v1",
        "pgQkXK7y": "/local/dance_uk_logo.png?v1",
        "n5mpFntx": "/local/gds_fm_logo.jpg?v1",
        "jQjWE2iN": "/local/radio_swiss_jazz_logo.webp?v1",
        "5pmF2dwi": "/local/le_grigri_logo.jpg?v1",
        "rfVt15jk": "/local/cherie_frency_logo.jpeg?v1",
        "p8U4xGyV": "/local/cherie_2000_culte.webp?v1",
        "vGyshU5F": "/local/cherie_gen_2000.webp?v1",
        "5OyMl3m2": "/local/cherie_cherienouveautes.jpeg?v1",
        "J5ZoSOqo": "/local/radio_neptune_logo.jpg?v1",
        "ijKUlByg": "/local/alpha_boys_logo.jpg?v1",
        "42NInyT6": "/local/radio_c_logo.png?v1",
        "O7ZIYNOX": "/local/feelgood_fm_logo.jpeg?v1",
        "Gk8543C0": "/local/piano_room_logo.webp?v1",
        "HARzTP3k": "/local/radio_swiss_pop_logo.webp?v1",
        "PguXu8jr": "/local/rara_radio_logo.jpg?v1",
        "XMUGf4Ky": "/local/pinguin_radio_logo.jpg?v1",
        "lHgCbYLA": "/local/nts_memory_lane_logo.webp?v2",
        "gduzHpOe": "/local/bob_best_of_rock_logo.jpg?v2",
        "S1tywS1O": "/local/bob_blues_logo.png?v2",
        "26x9NPux": "/local/bob_symphonic_metal_logo.webp?v2",
        "nbTJKl7t": "/local/bob_country_logo.png?v2",
    }

def get_rayo_media():
    global rayo_media
    
    if not rayo_media:
        file_path = "/config/json/rayo/media.json"
    
        async with aiofiles.open(file_path, mode="r", encoding="utf-8") as f:
            content = await f.read()
    
        rayo_media = json.loads(content)
    return rayo_media

def get_media_content_id(media_name):
    return state.getattr("pyscript.sonos_media_content_ids").get(media_name,"")


#def get_radiogarden_media_content_id(channel_id):
#    return f"x-rincon-mp3radio://https://radio.garden/api/ara/content/listen/{channel_id}/channel.mp3"

_RADIOGARDEN_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

async def get_radiogarden_media_content_id(channel_id):
    """
    Resolves a Radio Garden channel id to its actual upstream stream URL
    (following the proxy's redirect) and returns it as a Sonos
    x-rincon-mp3radio:// media_content_id.
    """
    channel_id = channel_id.split("?")[0].strip("/").split("/")[-1]
    listen_url = f"https://radio.garden/api/ara/content/listen/{channel_id}/channel.mp3"

    async with aiohttp.ClientSession() as session:
        async with session.get(
            listen_url,
            headers={
                "User-Agent": _RADIOGARDEN_UA,
                "Referer": "https://radio.garden/",
                "Icy-MetaData": "1",
            },
            allow_redirects=True,
        ) as resp:
            resolved_url = str(resp.url)

    return "x-rincon-mp3radio://" + resolved_url


async def get_radiogarden_channel_name(channel_id):
    url = f"https://radio.garden/api/ara/content/channel/{channel_id}"
    async with aiohttp.ClientSession() as session:
        html = await fetch(session, url)
    data = json.loads(html)
    return data["data"]["title"]

def is_aurral_slug(slug):

    aurral_media = state.getattr("pyscript.aurral_metadata")
    aurral_name = f"{slug}_name"
    
    if aurral_name in aurral_media:
        return True
    else:
        return False

def is_aurral_media_content_id(media_content_id):
    if "192.168.1.20:3002" in media_content_id:
        return True
    else:
        return False
    
def get_aurral_playlist_name(entity_id):
    attrs = state.getattr("pyscript.aurral_playlist_name")
    return attrs[entity_id]

def get_media_name(media_content_id, entity_id = None):
    
    if is_aurral_media_content_id(media_content_id):
        return get_aurral_playlist_name(entity_id)
        
    if is_aurral_slug(media_content_id):
        aurral_media = state.getattr("pyscript.aurral_metadata")
        aurral_name = f"{media_content_id}_name"
        return aurral_media[aurral_name]
    
    sonos_media_inverted = {v:k for k,v in state.getattr("pyscript.sonos_media_content_ids").items()}
    return sonos_media_inverted[media_content_id]

def get_media_art_url(media_content_id, entity_id):
    sonos_art_urls = state.getattr("pyscript.sonos_art_urls")
    
    return sonos_art_urls.get(get_media_name(media_content_id, entity_id=entity_id))
    

def get_media_player(entity_id):
    """
    returns a media player object given its entity ID
    """
    media_players = [
        media_player.kokken,
        media_player.entre,
        media_player.stue,
        media_player.spisestue,
        media_player.kaelder,
    ]

    media_player_dict={player.entity_id: player for player in media_players}
    return media_player_dict[entity_id]

@service
def get_media_players():
    """
    Returns a list of media players to run actions on.
    
    The media players returned depend on the grouping. For example if all
    media players are grouped only a single player will be returned.
    
    If three players are grouped one player in the group will be returned
    as well as the solo player
    
    And so on.
    """
    media_players_accounted_for=[]
    
    media_players = [
        media_player.kokken,
        media_player.entre,
        media_player.stue,
        media_player.spisestue,
        media_player.kaelder,
        ]
        
    media_players_to_return = []
    
    for media_player_obj in media_players:
        group_members = getattr(media_player_obj, "group_members", [])
        if media_player_obj.entity_id not in media_players_accounted_for:
            media_players_accounted_for.append(media_player_obj.entity_id)
            media_players_to_return.append(media_player_obj)
            
        for grouped_media_player in group_members:
            if grouped_media_player not in media_players_accounted_for:
                media_players_accounted_for.append(grouped_media_player)
           
    return media_players_to_return



async def parse_pic(html):
    soup = BeautifulSoup(html, 'html.parser')
    pic = soup.find(class_ = "dre-picture__image")
    return pic["src"]

async def parse_media_header(html):
    soup = BeautifulSoup(html, 'html.parser')
    media_header = soup.find(class_ = re.compile("ChannelPlaylistHead_title.*"))
    return media_header.string


async def scrape_dr_playlist(url):
    async with aiohttp.ClientSession() as session:
        html = await fetch(session, url)
        pic = await parse_pic(html)
        media_header = await parse_media_header(html)

    return pic.split("?")[0], media_header
    
async def get_dr_pic(url):
    async with aiohttp.ClientSession() as session:
        html = await fetch(session, url)
        pic = await parse_pic(html)
    return pic.split("?")[0]

async def get_dr_media_header(url):
    async with aiohttp.ClientSession() as session:
        html = await fetch(session, url)
        media_header = await parse_media_header(html)

    return media_header


def set_media_metadata_attributes(entity_id, **kwargs):
    attrs = state.getattr("pyscript.media_metadata") or {}

    room = entity_id.split('.')[-1]

    for key, value in kwargs.items():
        attrs[f"{room}_{key}"]=value

    state.set("pyscript.media_metadata", "ok", attrs)

def get_media_metadata_attribute(entity_id, attribute):
    
    attrs = state.getattr("pyscript.media_metadata") or {}
    room = entity_id.split('.')[-1]

    return attrs.get(f"{room}_{attribute}")
    
def set_resume_npo_radio_2_after_commercials(entity_id, boolean_state):
    group_members = state.getattr(entity_id).get("group_members",[])
    for grouped_entity_id in set(group_members + [entity_id]):
        set_media_metadata_attributes(grouped_entity_id, resume_npo_radio_2_after_commercials=boolean_state)
        
    if resume_npo_radio_2_after_commercials_is_true_anywhere():
        input_boolean.turn_on(entity_id="input_boolean.resume_npo_radio_2_after_commercials_is_true_anywhere")
    else:
        input_boolean.turn_off(entity_id="input_boolean.resume_npo_radio_2_after_commercials_is_true_anywhere")

def get_resume_npo_radio_2_after_commercials(entity_id):
    return get_media_metadata_attribute(entity_id, "resume_npo_radio_2_after_commercials")
    
def resume_npo_radio_2_after_commercials_is_true_anywhere():
    return any([
        get_media_metadata_attribute("media_player.kokken", "resume_npo_radio_2_after_commercials"),
        get_media_metadata_attribute("media_player.stue", "resume_npo_radio_2_after_commercials"),
        get_media_metadata_attribute("media_player.spisestue", "resume_npo_radio_2_after_commercials"),
        get_media_metadata_attribute("media_player.entre", "resume_npo_radio_2_after_commercials"),
        get_media_metadata_attribute("media_player.kaelder", "resume_npo_radio_2_after_commercials"),
    ])
    
@state_trigger("media_player.kokken.*")
@state_trigger("media_player.stue.*")
@state_trigger("media_player.spisestue.*")
@state_trigger("media_player.entre.*")
def set_meta_data(var_name=None):
    set_sonos_meta_data([var_name])

@state_trigger("media_player.argon_radio_2i_305890754e1c.*")
@state_trigger("media_player.argon_radio_2i_305890754e1c")
def set_sonos_metadata_when_radio_changes_state_or_attribute(var_name = None):
    task.unique("set_sonos_metadata_when_radio_changes_state_or_attribute")

    dab_radio_attrs = state.getattr(var_name)
    dab_media_title = dab_radio_attrs.get("media_title")

    set_sonos_meta_data([
        "media_player.kokken",
        "media_player.stue",
        "media_player.spisestue",
        "media_player.entre",
    ])


def set_sonos_meta_data(entity_ids):
    
    dab_radio_attrs = None
    dr_media_headers = {}
    
    for entity_id in entity_ids:
    
        attrs = state.getattr(entity_id)
        sonos_media_content_id = attrs.get("media_content_id", "")
        sonos_media_artist = attrs.get("media_artist")
        sonos_media_title = attrs.get("media_title")
        sonos_source = attrs.get("source")
        sonos_media_channel = attrs.get("media_channel")
        sonos_media_playlist = attrs.get("media_playlist")
        
        media_header = None
        media_title = None
        media_subtitle = None
        
        if "x-rincon-stream:RINCON_804AF2CAFA8001400" in sonos_media_content_id:
            dab_radio_attrs = dab_radio_attrs or state.getattr("media_player.argon_radio_2i_305890754e1c")

            dab_channel = dab_radio_attrs.get("media_content_id")
            dab_source = dab_radio_attrs.get("source")
            dab_media_title = dab_radio_attrs.get("media_title")
            
            if dab_media_title and dab_media_title.startswith("SomaFM - "):
                dab_media_title = ' - '.join([t.strip() for t in dab_media_title.split(" - ")[1:]])

            if media_player.argon_radio_2i_305890754e1c != "playing":
                media_title = str(media_player.argon_radio_2i_305890754e1c)
                media_subtitle = '-'
            
            elif dab_media_title and " - " in dab_media_title:
                now_playing = ' - '.join([t.strip() for t in dab_media_title.split(" - ")[1:]])
                
                if " / " in now_playing:
                    media_subtitle = now_playing.split(" / ")[0].strip()
                    media_title=now_playing.split(" / ")[1].strip()
                else:
                    if "Nu:" in now_playing and " - " in now_playing:
                        media_subtitle = now_playing.split(" - ")[1].strip()
                    else:
                        media_subtitle = now_playing
                        
            else:
                media_subtitle = dab_media_title or "-"
                
            playlist = None
            
            if dab_source == "AUX in":
                media_header = "Pladespiller"
            elif dab_source == "Internet radio":
                
                if "NPO Radio 2" in dab_media_title:
                    media_header = "NPO Radio 2"
                    media_subtitle = media_subtitle.replace("NPO Radio 2 - ","")
                elif ' - ' in dab_media_title:
                    media_header = dab_media_title.split(' - ')[0].strip()
                else:
                    media_header = "Internet radio"

                if " - " in media_subtitle and media_player.argon_radio_2i_305890754e1c == "playing":
                    media_title = media_subtitle.split(" - ")[0].strip()
                    media_subtitle = media_subtitle.replace(f"{media_title} - ","")
                    

            elif dab_source == "Local Music":
                media_header = getattr(media_player.argon_radio_2i_305890754e1c, "media_album_name", "Apple music playlist")
                media_title = getattr(media_player.argon_radio_2i_305890754e1c, "media_artist", "-")
                media_subtitle = getattr(media_player.argon_radio_2i_305890754e1c, "media_title", "-")                
            elif dab_channel == "DAB/preset/3":
                playlist = "p3"
                media_header = "DR P3"
            elif dab_channel == "DAB/preset/4":
                playlist = "p4aarhus"
                media_header = "DR P4"
            elif dab_channel == "DAB/preset/5":
                playlist = "p6beat"
                media_header = "DR P6"
            else:
                media_header = "DAB Radio"
                
            if playlist and not media_title:
                dr_media_header_url = f"https://www.dr.dk/lyd/playlister/{playlist}"
                if dr_media_header_url in dr_media_headers:
                    media_title = dr_media_headers[dr_media_header_url]
                else:
                    media_title = await get_dr_media_header(dr_media_header_url)
                    dr_media_headers[dr_media_header_url] = media_title
                
        if "bauerdk" in sonos_media_content_id:
            for item in get_rayo_media().values():
                if sonos_media_content_id.split("/")[-1] in item["premium_url"]:
                    media_header = item["name"]
                    break
        
        if "mp3radio" in sonos_media_content_id and not media_header:
            media_header = get_media_name(sonos_media_content_id, entity_id=entity_id)

        if "aac://" in sonos_media_content_id and not media_header:
            media_header = get_media_name(sonos_media_content_id.replace("aac://", "x-rincon-mp3radio://"), entity_id=entity_id)
            
        if is_aurral_media_content_id(sonos_media_content_id) and not media_header:
            media_header = get_aurral_playlist_name(entity_id)

        if not media_header:
            media_header = sonos_media_channel or sonos_media_playlist or sonos_source or "???"
            
        if not media_title:
            media_title = sonos_media_artist or "-"
            
        if not media_subtitle:
            media_subtitle = sonos_media_title or "-"
    
        if get_resume_npo_radio_2_after_commercials(entity_id) and media_header == get_media_name(input_text.npo_radio_2_filler_playlist_id, entity_id=entity_id):
            media_header = "NPO Radio 2 (Reklame)"
            
        set_media_metadata_attributes(
            entity_id=entity_id,
            media_header=media_header,
            media_title=media_title,
            media_subtitle=media_subtitle
        )
    

@state_trigger("pyscript.media_metadata.kokken_media_subtitle")
def add_song_to_kokken_history():
    
    task.unique("add_song_to_kokken_history")
    asyncio.sleep(5) # Only add song when it is playing for 5 seconds or more

    song_title = pyscript.media_metadata.kokken_media_title
    artist_name = pyscript.media_metadata.kokken_media_subtitle

    if media_string_is_valid(artist_name) and media_string_is_valid(song_title):
        input_text.kokken_song_history = f"{song_title} | {artist_name}"

@service
@state_trigger("pyscript.media_metadata.kokken_media_subtitle")
@state_trigger("pyscript.media_metadata.kokken_media_header")
def set_kokken_art():
    set_sonos_art("media_player.kokken")


@state_trigger("media_player.argon_radio_2i_305890754e1c.entity_picture")
def store_dab_radio_preset_image():
    task.unique("store_dab_radio_preset_image")
    asyncio.sleep(4) # Wait for the data to stabilize
    channel = getattr(media_player.argon_radio_2i_305890754e1c, "media_content_id", None)
    entity_picture = getattr(media_player.argon_radio_2i_305890754e1c, "entity_picture", None)
    source = getattr(media_player.argon_radio_2i_305890754e1c, "source", None)
    
    if not channel or not entity_picture:
        return
    
    if source != "Internet radio":
        return
    
    machine_friendly_channel = channel.replace(" ","_").replace("/","-")
    filename = machine_friendly_channel + ".png"
    await download_file(entity_picture, f"/config/www/{filename}")

    attrs = state.getattr("pyscript.dab_radio_art_urls") or {}

    attrs[channel] = f"/local/{filename}?v={time.time()}"
    state.set("pyscript.dab_radio_art_urls", "ok", attrs)

def set_sonos_art(entity_id):

    attrs = state.getattr(entity_id)
    sonos_media_content_id = attrs.get("media_content_id")
    sonos_media_artist = attrs.get("media_artist")
    sonos_media_title = attrs.get("media_title")
    sonos_entity_picture = attrs.get("entity_picture")

    art_url = None
    
    if not sonos_media_content_id:
        return

    if "x-rincon-stream:RINCON_804AF2CAFA8001400" in sonos_media_content_id:
        dab_channel = getattr(media_player.argon_radio_2i_305890754e1c, "media_content_id", None)
        dab_source = getattr(media_player.argon_radio_2i_305890754e1c, "source", None)
        dab_media_title = getattr(media_player.argon_radio_2i_305890754e1c, "media_title", None)
        dab_art_url = getattr(media_player.argon_radio_2i_305890754e1c, "entity_picture", None)

        if dab_source != "DAB":
            playlist = None
        elif dab_channel == "DAB/preset/3":
            playlist = "p3"
        elif dab_channel == "DAB/preset/4":
            playlist = "p4aarhus"
        elif dab_channel == "DAB/preset/5":
            playlist = "p6beat"
        else:
            playlist = None

        if playlist:
            art_url = await get_dr_pic(f"https://www.dr.dk/lyd/playlister/{playlist}")
        elif dab_art_url:
            art_url = dab_art_url
        if not art_url:
            if dab_source == "AUX in":
                art_url = "https://i.pinimg.com/736x/94/ca/e0/94cae02ce1205a5ebefba850c0ccbf47.jpg"
            else:
                art_url = "https://img.freepik.com/premium-vector/retro-radio-receiver-square-vector-icon_92926-93.jpg"
    elif sonos_entity_picture and not "bauerdk" in sonos_media_content_id:
        art_url = sonos_entity_picture
    elif sonos_media_artist and sonos_media_title:
        if "bauerdk" in sonos_media_content_id:
            # Rayo channels switch media_artist and media_title up
            song_title = sonos_media_artist
            artist = sonos_media_title
        else:
            artist = sonos_media_artist
            song_title = sonos_media_title

        # Get album art from iTunes
        art_url = get_album_art(artist, song_title)

    # Radio 100
    if not art_url and "bauerdk" in sonos_media_content_id:
        art_url = "https://play-lh.googleusercontent.com/zx_nqIaKsrcwKVBkqjrAapFyKk1mdA-ZodUyXig-Tt0RDLnuyeQgUPl1sK3SDbnX3A"
        

    if "mp3radio" in sonos_media_content_id and not art_url:
        art_url = get_media_art_url(sonos_media_content_id, entity_id)

    if "aac://" in sonos_media_content_id and not art_url:
        art_url = get_media_art_url(sonos_media_content_id.replace("aac://", "x-rincon-mp3radio://"), entity_id)
        
        

    log.info(f"URL: {art_url}")     
    if art_url and art_url.startswith("/local"):
        set_media_metadata_attributes(
            entity_id=entity_id,
            art_url = art_url
        )
        
    elif art_url:
        filename = "sonos_art.png"
        await download_file(art_url,f"/config/www/{filename}")
        
        set_media_metadata_attributes(
            entity_id=entity_id,
            art_url = f"/local/{filename}?v={time.time()}" # Add a "version" parameter to force a refresh
        )

def get_lucky_station():
       
    now = datetime.datetime.now()
    weekday = now.weekday()
    hour = now.hour
    month=now.month
    
    log.info(f"[get_lucky_station] weekday = {weekday}; hour = {hour}")

    # Everyday mix
    stations_to_choose_from = [
        get_media_content_id("radiovinyl"),
        get_media_content_id("flow"),
        get_media_content_id("10s-hits"),
        get_media_content_id("00s-hits"),
        get_media_content_id("top-100-listen"),
        #get_media_content_id("New Music Daily"),
       ]
       
    if month in [11, 12]:
        stations_to_choose_from += [get_media_content_id("dansk-jul")]
       
    if hour < 10:
        stations_to_choose_from += [get_media_content_id("chillout-lounge")]
    else:
        stations_to_choose_from += [get_media_content_id("mix")]
       
    if weekday == 0: # Monday
        stations_to_choose_from += [get_media_content_id("70er-hits")]
    if weekday == 1: # Tuesday
        stations_to_choose_from += [get_media_content_id("80s-hits")]
    if weekday == 2: # Wednesday
        stations_to_choose_from += [get_media_content_id("90s-hits")]
    if weekday == 3: # Thursday
        stations_to_choose_from += [get_media_content_id("radio-soft-classic")]
    if weekday == 4: # Friday
        if hour >= 18:
            stations_to_choose_from += [get_media_content_id("dennis-weekendmix")]
        else:
            stations_to_choose_from += [get_media_content_id("radio-soft-modern")]
    if weekday == 5: # Saturday
        stations_to_choose_from += [get_media_content_id("myrock-legends-rock")]
    if weekday == 6: # Sunday
        stations_to_choose_from += [get_media_content_id("radio-100")]
        
    current_station = getattr(media_player.kokken, "media_content_id", None)
    
    if len(set(stations_to_choose_from)) > 1:
        stations_to_choose_from = [s for s in stations_to_choose_from if s != current_station]
        
    return random.choice(stations_to_choose_from)


@service
def play_lucky_station(entity_id):
    task.unique(f"play_lucky_station_{entity_id}")
    station_to_play = get_lucky_station()
    media_content_type = "favorite_item_id" if "FV:" in station_to_play else "music"

    media_player.play_media(
        media_content_id=station_to_play, 
        media_content_type=media_content_type,
        entity_id=entity_id
    )
    
    media_player.shuffle_set(entity_id = entity_id, shuffle=True)
    asyncio.sleep(15) # Give automations a chance to reset kokken_feels_lucky
    service.call('timer', 'start', entity_id='timer.lucky_station_change_timer')
    service.call('timer', 'start', entity_id='timer.lucky_station_force_change_timer')
    
    group_members = state.getattr(entity_id).get("group_members",[])
    for grouped_entity_id in set(group_members + [entity_id]):
        set_media_metadata_attributes(grouped_entity_id, feels_lucky=True)
        



@state_trigger("timer.lucky_station_force_change_timer")
@state_trigger("media_player.kokken.media_title")
def change_lucky_station_in_kokken():
    entity_id = "media_player.kokken"
    
    task.unique(f"play_lucky_station_{entity_id}", kill_me=True)
    timer_state = state.get('timer.lucky_station_change_timer')
    force_timer_state = state.get('timer.lucky_station_force_change_timer')
    morning_routine_timer_state = state.get('timer.sonos_morning_routine_running')
    
    media_state = state.get(entity_id)
    kokken_feels_lucky = get_media_metadata_attribute(entity_id, "feels_lucky")
    log.info(f"Running change_lucky_station_in_kokken - timer_state = {timer_state}; "
              f"media_state = {media_state}; kokken_feels_lucky = {kokken_feels_lucky}; "
              f"force_timer_state = {force_timer_state}")
    if (
        kokken_feels_lucky 
        and timer_state == "idle" 
        and media_state == "playing" 
        and morning_routine_timer_state == "idle"
        ):
        log.info("playing lucky station in kokken")
        play_lucky_station(entity_id)


@state_trigger("pyscript.media_metadata.kokken_media_header")
def reset_sonos_feels_lucky_when_kokken_media_header_changes():
    reset_sonos_feels_lucky("kokken")
    
@state_trigger("pyscript.media_metadata.stue_media_header")
def reset_sonos_feels_lucky_when_stue_media_header_changes():
    reset_sonos_feels_lucky("stue")

@state_trigger("pyscript.media_metadata.spisestue_media_header")
def reset_sonos_feels_lucky_when_spisestue_media_header_changes():
    reset_sonos_feels_lucky("spisestue")

@state_trigger("pyscript.media_metadata.entre_media_header")
def reset_sonos_feels_lucky_when_entre_media_header_changes():
    reset_sonos_feels_lucky("entre")

def reset_sonos_feels_lucky(room):
    now = datetime.datetime.now().time()

    if now > datetime.time(4, 30):
        log.info(f"Resetting lucky state for {room}")
        set_media_metadata_attributes(f"media_player.{room}", feels_lucky=False)

@service
def toggle_sonos_feels_lucky(entity_id):
    feels_lucky = get_media_metadata_attribute(entity_id, "feels_lucky")
    
    if feels_lucky:
        set_media_metadata_attributes(entity_id, feels_lucky=False)
    else:
        set_media_metadata_attributes(entity_id, feels_lucky=True)
        service.call('timer', 'start', entity_id='timer.lucky_station_change_timer')
        service.call('timer', 'start', entity_id='timer.lucky_station_force_change_timer')
        
@service
def disable_sonos_feels_lucky(entity_id):
    set_media_metadata_attributes(entity_id, feels_lucky=False)

@service
async def get_npo_radio_2_metadata():

    # URL of the playlist
    url = "https://onlineradiobox.com/nl/radio2/playlist/?lang=en"
    
    # Send HTTP GET request
    headers = {"User-Agent": "Mozilla/5.0"}

    async with aiohttp.ClientSession() as session:
        html = await fetch(session, url, headers=headers)
    
    # Parse the HTML content
    soup = BeautifulSoup(html, 'html.parser')
    
    # Find the playlist table
    playlist_table = soup.find("table", class_="tablelist-schedule")
    
    if not playlist_table:
        log.warning(f"Could not scrape {url}")
        #return None, None, None
        is_active = False
        artist = None
        title = None
    else:
        # Find the first row (usually the currently playing song)
        first_row = playlist_table.find("tr")
        
        # Check if it's marked as currently playing
        is_active = "active" in first_row.get("class", [])
        artist = None
        title = None
        
        text = first_row.find_all("td")[1].text.strip()
        if text.count(" - ") == 1:
            artist = text.split(" - ")[0].strip()
            title = text.split(" - ")[1].strip()
        
    dab_media_title = getattr(media_player.argon_radio_2i_305890754e1c, "media_title", "")
    if artist:
        artist_in_media_title = artist in dab_media_title
    else:
        artist_in_media_title = False
        
    if " - " in dab_media_title:
        dab_media_title_artist = dab_media_title.split(" - ")[-2].strip()
        dab_media_title_title = dab_media_title.split(" - ")[-1].strip()
        try:
            song_exists = determine_if_song_exists(dab_media_title_artist, dab_media_title_title)
        except Exception as e:
            log.warning(f"Error while connecting to itunes: {e}")
            song_exists = False
    else:
        dab_media_title_artist = "-"
        dab_media_title_title = "-"
        song_exists = False
    
    is_playing = artist_in_media_title or (song_exists and npo_radio_2_is_playing())
            
    log.info(
        f"is_playing: {is_playing}, "
        f"is_active: {is_active}, "
        f"artist_in_media_title: {artist_in_media_title}, "
        f"song_exists: {song_exists}, "
        f"artist: {artist}, "
        f"title: {title}, "
        f"dab_media_title: {dab_media_title}, "
        f"dab_media_title_artist: {dab_media_title_artist}, "
        f"dab_media_title_title: {dab_media_title_title}"
        )        
    return is_playing, artist, title
    
def npo_radio_2_is_playing():
    return binary_sensor.npo_radio_2_is_playing == "on"

@task_unique("start_stop_npo_radio_2_commercial_break")
@time_trigger("cron(30,55 * * * *)")    
async def start_npo_radio_2_commercial_break():
 
    now = datetime.datetime.now()
    hour = now.hour
    minute = now.minute
    weekday = now.weekday()
    day = now.day
    month = now.month

    if hour >= 19 and 25 < minute < 45:
        log.info("Not starting half-hour commercial break because the time is past 19:00")
    elif month == 12 and day >= 25 and 25 < minute < 45:
        log.info("Not starting half-hour commercial break because the top2000 is running")
    elif month == 12 and day == 31 and hour == 23:
        log.info("Not starting commercial break because it is newyear and Bohemian Rapshody is playing") 
    else:
        if npo_radio_2_is_playing():
            interval = 30
        else:
            interval = 60
    
        log.info(f"scraping at interval = {interval}s")
    
        is_playing = True 
    
        while is_playing == True:
            is_playing, artist, title = await get_npo_radio_2_metadata()
            
            if is_playing:
                log.info("A song is still playing. Sleeping.")
                
                dab_media_title = getattr(media_player.argon_radio_2i_305890754e1c, "media_title", "")
                for i in range(int(interval/2)):
                    
                    if dab_media_title == getattr(media_player.argon_radio_2i_305890754e1c, "media_title", ""):
                        await asyncio.sleep(2)
                    else:
                        # Break out of sleep in case media title changes
                        break
    
        # Let the song fade out
        await asyncio.sleep(3)
    
        log.info("Starting commercial break")
        service.call('timer', 'start', entity_id='timer.just_switched_to_commercials')
        input_text.commercials_on_npo_radio_2 = "True"

@task_unique("start_stop_npo_radio_2_commercial_break")
@time_trigger("cron(3,35 * * * *)")    
async def stop_npo_radio_2_commercial_break():
    now = datetime.datetime.now()
    minute = now.minute
    
    if minute > 30:
        timeout = 3 * 60
    else:
        timeout = 9 * 60
    
    if resume_npo_radio_2_after_commercials_is_true_anywhere():
        interval = 15
    else:
        interval = 60

    log.info(f"scrape interval = {interval}s")

    is_playing = False
    
    #while is_playing == False:
    for i in range(int(timeout/interval)):
        is_playing, artist, title = await get_npo_radio_2_metadata()
        
        if not is_playing:
            log.info("Commercials are still playing. sleeping.")
            await asyncio.sleep(interval)
        else:
            break
    
    log.info("Stopping commercial break")
    input_text.commercials_on_npo_radio_2 = "False"
    

def start_npo_radio_2_filler_playlist(entity_id):
    set_resume_npo_radio_2_after_commercials(entity_id, True)
    
    if input_text.npo_radio_2_filler_playlist_id.startswith("FV"):
        media_player.play_media(
            media_content_id=input_text.npo_radio_2_filler_playlist_id, 
            media_content_type="favorite_item_id",
            entity_id=entity_id,
            blocking=True
        )
        sonos.play_queue(
            entity_id=entity_id,
            queue_position=random.randint(0, 19),
            blocking=True,
        )
        
        media_player.shuffle_set(entity_id = entity_id, shuffle=True)    
    else:
        service.call(
            "pyscript",
            "play_aurral_on_sonos",
            item=input_text.npo_radio_2_filler_playlist_id,
            shuffle=True,
            entity_id=entity_id)
    
@state_trigger("input_text.commercials_on_npo_radio_2")
async def switch_to_playlist_on_commercial_break(value=None, old_value=None):
    
    for media_player_obj in get_media_players():
        radio_2_is_playing = npo_radio_2_is_playing()
        media_player_state = state.get(media_player_obj.entity_id)
        media_content_id = getattr(media_player_obj, "media_content_id", None)
        
        filler_playlist_title = get_media_name(input_text.npo_radio_2_filler_playlist_id)
        
        if (
            value == "True" 
            and old_value == "False" 
            and radio_2_is_playing 
            and media_player_state == "playing"
            and media_content_id
            and "x-rincon-stream:RINCON_804AF2CAFA8001400" in media_content_id
        ):
            
            log.info(f"Switching to {filler_playlist_title} because of commercials")
            start_npo_radio_2_filler_playlist(media_player_obj.entity_id)
        else:
            log.info(
                f"Not switching to {filler_playlist_title}: "
                f"commercials_on_npo_radio_2 value={value}, "
                f"commercials_on_npo_radio_2 old_value={old_value}, "
                f"npo_radio_2_is_playing={radio_2_is_playing}, "
                f"media_player_state = {media_player_state}, "
                f"media_content_id = {media_content_id}"
            )        

def get_media_playlist(media_player_obj):
    if is_aurral_media_content_id(getattr(media_player_obj, "media_content_id", "")):
        return get_aurral_playlist_name(media_player_obj.entity_id)
    else:
        return getattr(media_player_obj,"media_playlist", None) or getattr(media_player_obj,"media_channel", None)

def get_media_title(media_player_obj):
    return getattr(media_player_obj,"media_title", None)


@state_trigger("media_player.kokken.media_title")
@state_trigger("media_player.entre.media_title")
@state_trigger("media_player.stue.media_title")
@state_trigger("media_player.spisestue.media_title")
@state_trigger("media_player.kaelder.media_title")
def switch_back_to_npo_radio_2(var_name=None):
    media_players = get_media_players()
    
    timer_state = state.get('timer.just_switched_to_commercials')
    
    if timer_state == "active":
        log.info("Not switching back to NPO radio 2 because timer is active")
        return
    
    if var_name not in [m.entity_id for m in media_players]:
        return

    filler_playlist_title = get_media_name(input_text.npo_radio_2_filler_playlist_id)
    no_need_to_switch=[]

    for media_player_obj in media_players:
        
        media_playlist = get_media_playlist(media_player_obj)
        media_title = get_media_title(media_player_obj)
        media_player_state = state.get(media_player_obj.entity_id)
        commercials_on_npo_radio_2 = input_text.commercials_on_npo_radio_2
        resume_npo_radio_2_after_commercials = get_resume_npo_radio_2_after_commercials(media_player_obj.entity_id)
        
        if (
            resume_npo_radio_2_after_commercials
            and commercials_on_npo_radio_2 == "False"
            and media_playlist == filler_playlist_title
            and media_player_state == "playing"
            and media_title
            and media_player_obj.entity_id == var_name
        ):
            log.info("Switching back to NPO Radio 2")
            media_player.play_media(
                media_content_id="x-rincon-stream:RINCON_804AF2CAFA8001400", 
                media_content_type="music",
                entity_id=media_player_obj.entity_id
            )
            set_resume_npo_radio_2_after_commercials(media_player_obj.entity_id, False)
            
            dab_channel = getattr(media_player.argon_radio_2i_305890754e1c, "media_content_id", None)
            if media_player.argon_radio_2i_305890754e1c == "off":
                service.call('timer', 'start', entity_id='timer.radio_turned_on_by_automation')
                play_dab_preset("Internet radio/preset/2")
            elif dab_channel != "Internet radio/preset/2":
                play_dab_preset("Internet radio/preset/2")
            else:
                log.info(f"No need to start the radio or switch channel, dab_channel='{dab_channel}'")
                
            
        elif (
            (media_playlist and media_playlist != filler_playlist_title) 
            or (media_player_state == "playing" and not media_playlist)
        ):
            if media_title and media_player_state != "idle":
                
                if resume_npo_radio_2_after_commercials:
                    log.info(
                        "No need to switch back to NPO Radio 2; "
                        f"playlist = {media_playlist}, "
                        f"media_player_state = {media_player_state}, "
                        f"media_player = {media_player_obj.entity_id}, "
                        f"var_name = {var_name}"
                        f"media_title = {media_title}"
                        )
                no_need_to_switch.append(True)
            else:
                log.info(f"Not setting resume_npo_radio_2_after_commercials to False: media_player_state = {media_player_state}, media_title = {media_title}")
        else:
            log.info(
                f"Not switching to NPO Radio 2: "
                f"resume_npo_radio_2_after_commercials={resume_npo_radio_2_after_commercials}, "
                f"commercials_on_npo_radio_2={commercials_on_npo_radio_2}, "
                f"media_playlist={media_playlist}, "
                f"media_player_state={media_player_state}, "
                f"media_player = {media_player_obj.entity_id}, "
                f"var_name = {var_name}"
            )
    if sum(no_need_to_switch) == len(media_players):
        if resume_npo_radio_2_after_commercials:
            log.info(f"No need to switch back to NPO Radio 2. Setting resume_npo_radio_2_after_commercials to False")
        set_resume_npo_radio_2_after_commercials(var_name, False)
        

@service
def add_media_player_to_group(entity_id):
    global main_media_player
    
    if binary_sensor.someone_is_watching_tv == "on" and entity_id == "media_player.stue":
        return
    if entity_id == main_media_player:
        return

    group_members = state.getattr(main_media_player).get("group_members")

    if group_members and entity_id not in group_members:
        main_player=group_members[0]
        players_to_join = [main_player, entity_id]
    
        log.info(f"Joining {players_to_join} into {main_player}")
    
        media_player.join(entity_id = main_player, group_members=players_to_join)


@service    
def remove_media_player_from_group(entity_id):
    media_player.unjoin(entity_id=entity_id)


@service
def toggle_media_player_in_group(entity_id):
    global main_media_player
    group_members = state.getattr(main_media_player).get("group_members")
    
    if not group_members:
        log.warning(f"{entity_id} has no group_members attribute")
        return
    
    if entity_id in group_members:
        remove_media_player_from_group(entity_id)
    else:
        add_media_player_to_group(entity_id)


@service
@time_trigger("cron(*/5 * * * *)")  
def group_if_same_content():
    global main_media_player

    content_id = state.getattr(main_media_player).get("media_content_id")
    media_playlist = state.getattr(main_media_player).get("media_playlist")
    group_members = state.getattr(main_media_player).get("group_members") or []

    all_media_players = [
        "media_player.kokken",
        "media_player.entre",
        "media_player.stue",
        "media_player.spisestue",
                    ]    

    other_media_player_objects = [get_media_player(e) for e in all_media_players if e != main_media_player]
    main_media_player_obj = get_media_player(main_media_player)
    
    for other_media_player_obj in other_media_player_objects:
        other_content_id = getattr(other_media_player_obj,"media_content_id", None)
        other_media_playlist = getattr(other_media_player_obj,"media_playlist", None)
        
        if (
            ((other_content_id == content_id) or (media_playlist and media_playlist == other_media_playlist))
            and main_media_player_obj == "playing" 
            and other_media_player_obj == "playing"
            and group_members
            and other_media_player_obj.entity_id not in group_members
        ):
            add_media_player_to_group(other_media_player_obj.entity_id)


@state_trigger("media_player.kokken.media_content_id")
@state_trigger("media_player.stue.media_content_id")
@state_trigger("media_player.spisestue.media_content_id")
@state_trigger("media_player.entre.media_content_id")
@state_trigger("media_player.argon_radio_2i_305890754e1c.media_title")
def update_media_channel_when_dab_radio_changes_channel():
    
    task.unique("update_media_channel_when_dab_radio_changes_channel")
    
    media_title = state.getattr("media_player.argon_radio_2i_305890754e1c").get("media_title", "")
    
    if "-" in media_title:
        channel = media_title.split("-")[0]
    else:
        channel = "Radio"
        
    for media_player_obj in [
        media_player.kokken,
        media_player.entre,
        media_player.stue,
        media_player.spisestue
    ]:
        media_content_id = getattr(media_player_obj, "media_content_id", "")
        if "RINCON_804AF2CAFA8001400" in media_content_id:
            
            room = media_player_obj.entity_id.split(".")[-1]
            state.set(f"pyscript.{room}_media_channel", channel)
        
@state_trigger("media_player.kokken.media_content_id")
@state_trigger("media_player.stue.media_content_id")
@state_trigger("media_player.spisestue.media_content_id")
@state_trigger("media_player.entre.media_content_id")
def update_media_channel_when_media_content_id_changes(var_name):
    
    room = var_name.split(".")[-1]
    media_content_id = state.getattr(var_name).get("media_content_id", "")
    
    if "RINCON_804AF2CAFA8001400" in media_content_id:
        return
    else:
        state.set(f"pyscript.{room}_media_channel", media_content_id[:255])
    

def adjust_volume_for_quiet_music(var_name, value, old_value, keywords):
    
    timer_state = state.get('timer.sonos_morning_routine_running')
    
    def keyword_in(value):
        for keyword in keywords:
            if keyword in value:
                return True
        return False

    if timer_state != "idle":
        return
    elif value and old_value and not keyword_in(value) and not keyword_in(old_value):
        return
    elif value and old_value and keyword_in(value) and keyword_in(old_value):
        return
    
    room = var_name.split("_")[0].split(".")[1]
    player = f"media_player.{room}"

    step = 0.05
    
    if value and keyword_in(value):
        current = float(state.get(f"{player}.volume_level") or 0.0)
        new = min(current + step, 1.0)
        log.info(f"Adjusting volume for {player}")
        
        if current > 0:
            service.call("media_player", "volume_set",
                         entity_id=player, volume_level=new)

    elif old_value and keyword_in(old_value):
        current = float(state.get(f"{player}.volume_level") or 0.0)
        if current > 0.05:
            new = current - step
        elif current > 0:
            new = 0.01
        else:
            new = 0
        if new != current:
            log.info(f"Adjusting volume for {player}")
            service.call("media_player", "volume_set",
                         entity_id=player, volume_level=new)
    

@state_trigger("pyscript.entre_media_channel")
@state_trigger("pyscript.stue_media_channel")
@state_trigger("pyscript.spisestue_media_channel")
@state_trigger("pyscript.kokken_media_channel")
def adjust_volume_when_quiet_music_plays(var_name=None, value=None, old_value=None):
    adjust_volume_for_quiet_music(var_name, value, old_value, ["radioklassisk", "P8 Jazz", "nj16.mp3"])

# Commented out because repeat_set occasionally pauses playback
#@state_trigger("media_player.kokken.queue_position")
#@state_trigger("media_player.entre.queue_position")
#@state_trigger("media_player.spisestue.queue_position")
#@state_trigger("media_player.stue.queue_position")
def set_repeat_to_true(var_name=None):
    """
    Makes sure repeat is always set to True
    """
    media_players = get_media_players()
    
    if var_name in [m.entity_id for m in media_players]:
        media_player.repeat_set(entity_id = var_name, repeat="all")

    
@state_trigger("media_player.argon_radio_2i_305890754e1c.source")
def update_last_dab_radio_source():
    dab_source = getattr(media_player.argon_radio_2i_305890754e1c, "source", None)

    if not dab_source:
        return
    
    input_text.last_dab_radio_source = dab_source
    
    
def wait_for(obj, attribute, is_or_is_not, desired_value, timeout=20):
    """
    Waits for an attribute to obtain a certain value and then returns the value
    of the attribute
    """
    value = None
    
    for i in range(timeout*2):

        if attribute == "state":
            value = state.get(obj.entity_id)
        else:
            value = state.getattr(obj.entity_id).get(attribute)        
        
        if is_or_is_not == "is" and value == desired_value:
            return value
        elif is_or_is_not == "is_not" and value != desired_value:
            return value
        log.info(f"{obj.entity_id}.{attribute} {is_or_is_not} {desired_value} == False. It is {value}. Sleeping")
        asyncio.sleep(0.5)
    raise Exception(f"Timeout while waiting for {obj.entity_id}.{attribute}  {is_or_is_not} {desired_value}")
    
    
def play_dab_preset(preset):
    media_player.play_media(
        entity_id="media_player.argon_radio_2i_305890754e1c",
        media_content_id=preset,
        media_content_type="channel"
    )


@service
def handle_radio_playback(trigger_entity_id):
    global default_radio_station
    log.info(f"Handling radio playback for {trigger_entity_id}")
    media_player_obj = get_media_player(trigger_entity_id)
    media_content_id = wait_for(media_player_obj, "media_content_id", "is_not", None)

    if "x-rincon-stream:RINCON_804AF2CAFA8001400" not in media_content_id:
        log.info(f"{media_player_obj} is not playing line-in. Returning")
        return
    
    retained_audiostream_slug = get_retained_audiostream_slug(trigger_entity_id)
    
    # Only play retained slugs when the radio is off. Otherwise we
    # end up in a loop when the radio is turned on manually
    if retained_audiostream_slug and media_player.argon_radio_2i_305890754e1c == "off":
        log.info(f"A rayo slug was retained. Playing {retained_audiostream_slug}")
        play_audiostream_on_sonos(retained_audiostream_slug, trigger_entity_id, update_last_selected_audiostream_slug=False)
        return
    
    if media_player.argon_radio_2i_305890754e1c == "off":
        service.call('timer', 'start', entity_id='timer.radio_turned_on_by_automation')
        
        if input_text.reset_radio == "True":
            log.info(f"Resetting radio to {default_radio_station}. It is probably the first time it is turned on today")

            now = datetime.datetime.now()
            weekday = now.weekday()

            if default_radio_station == "NPO Radio 2":
                if weekday in [5, 6]: # weekend
                    play_dab_preset("Internet radio/preset/7") # KYA
                else:
                    play_dab_preset("Internet radio/preset/2") # NPO Radio 2

            elif default_radio_station == "Random album":
            
                if weekday in [5, 6]: # weekend
                    play_dab_preset("Internet radio/preset/5") # Paradise radio
                else:
                    if input_text.apple_music_provider_status == "OK":
                        music_assistant.play_media(entity_id= "media_player.argon_radio_2i_305890754e1c_3", media_id = pyscript.music_assistant_metadata.random_album_uri)
                        return
                    else:
                        play_dab_preset("Internet radio/preset/5") # Paradise radio

            elif default_radio_station == "Random station":
                station_to_play=random.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
                play_dab_preset(f"Internet radio/preset/{station_to_play}")

            elif default_radio_station == "Default radio preset":
                play_dab_preset(input_text.default_radio_preset)

            else:
                log.warning(f"Unsupported value for default_radio_station: {default_radio_station}; Playing p3")
                play_dab_preset("DAB/preset/3")

            input_text.reset_radio = "False"
        else:
            if input_text.last_dab_radio_source == "Local Music" and input_text.apple_music_provider_status == "OK":
                log.info("Resuming Music Assistant playback")
                media_player.media_play(entity_id="media_player.argon_radio_2i_305890754e1c_3")
                return
            else:
                log.info("Turning on radio")
                media_player.turn_on(entity_id="media_player.argon_radio_2i_305890754e1c")
        
        dab_source = wait_for(media_player.argon_radio_2i_305890754e1c, "source", "is_not", None)
        
        log.info(f"Obtained DAB source: {dab_source}")
        
        if media_player.argon_radio_2i_305890754e1c.media_title == getattr(media_player.argon_radio_2i_305890754e1c_3, "media_title", ""):
            log.info("DAB radio is playing Music Assistant. Returning")
            return
        
        dab_source = media_player.argon_radio_2i_305890754e1c.source
        if dab_source != "Internet radio" and dab_source != "DAB":
            log.info("DAB radio is neither playing internet radio or DAB; Defaulting to P3")
            play_dab_preset("DAB/preset/3")
        elif (
            dab_source == "Internet radio" 
            and input_text.commercials_on_npo_radio_2 == "True" 
            and binary_sensor.npo_radio_2_is_playing == "on"
        ):
            log.info("DAB radio is playing NPO radio 2 but there are commercials. Starting filler playlist")
            start_npo_radio_2_filler_playlist(media_player_obj.entity_id)
        log.info("Handled radio playback successfully")

    elif media_player.argon_radio_2i_305890754e1c == "unavailable":
        play_audiostream_on_sonos("top-100-listen", trigger_entity_id, update_last_selected_audiostream_slug=False)
    elif (
        input_text.commercials_on_npo_radio_2 == "True" 
        and binary_sensor.npo_radio_2_is_playing == "on"
        and get_resume_npo_radio_2_after_commercials(trigger_entity_id)
    ):
        # We end up here if:
        # - The radio is already playing
        # - It is playing NPO radio 2
        # - Commercials are playing
        # 
        # This can happen if, for example, NPO Radio 2 is playing in the entre, but nowhere else.
        # Then when pressing play on another speaker, the radio does not need to be turned on.
        # But rather than play the radio signal, we would like to play the filler playlist.
        # Because there are commercials on the radio.
        log.info("Starting filler playlist because NPO radio 2 is already playing and we are in a commercial break")
        start_npo_radio_2_filler_playlist(media_player_obj.entity_id)
        wait_for(media_player_obj, "media_playlist", "is_not", None)
        wait_for(media_player_obj, "state", "is", "playing")
        group_if_same_content()
    

# Turned off because this is now aurral-based
#@state_trigger("media_player.argon_radio_2i_305890754e1c")
#@state_trigger("media_player.argon_radio_2i_305890754e1c.media_content_id")
#@state_trigger("media_player.argon_radio_2i_305890754e1c_3.media_content_id")
def reset_album_added_to_queue():
    if media_player.argon_radio_2i_305890754e1c != "playing":
        input_boolean.turn_off(entity_id="input_boolean.album_added_to_queue")
    elif getattr(media_player.argon_radio_2i_305890754e1c, "source", "") != "Local Music":
        input_boolean.turn_off(entity_id="input_boolean.album_added_to_queue")
    else:
        album_name = getattr(media_player.argon_radio_2i_305890754e1c_3, "media_album_name", "")
        next_album_name=getattr(pyscript.music_assistant_metadata, input_text.next_album + "_name")
        
        if album_name == next_album_name:
            input_boolean.turn_off(entity_id="input_boolean.album_added_to_queue")
            

@service
def play_music_assistant_on_sonos(entity_id, album, enqueue=None):
    
    # We use task.unique because the wait_for() call sometimes takes a while.
    task.unique(f"play_music_assistant_on_sonos_{entity_id}")

    media_id = getattr(pyscript.music_assistant_metadata, album+ "_uri")
    timer.start(entity_id= "timer.radio_turned_on_by_automation")
    
    if enqueue and media_player.argon_radio_2i_305890754e1c_3 == "playing":
        music_assistant.play_media(
            entity_id="media_player.argon_radio_2i_305890754e1c_3",
            media_id = media_id, 
            enqueue=enqueue
        )
        input_boolean.turn_off(entity_id="input_boolean.allow_aurral_popup_on_shelly")
        input_boolean.turn_on(entity_id="input_boolean.album_added_to_queue")
        input_text.set_value(entity_id="input_text.next_album", value=album)
    else:
        music_assistant.play_media(
            entity_id="media_player.argon_radio_2i_305890754e1c_3",
            media_id = media_id
        )
        input_boolean.turn_off(entity_id="input_boolean.album_added_to_queue")
            
        wait_for(media_player.argon_radio_2i_305890754e1c_3, "state", "is", "playing", timeout = 60)
    
        script.force_play_media(
            target_media_player=entity_id,
            media_content_id="x-rincon-stream:RINCON_804AF2CAFA8001400",
            media_content_type="music"
        )
        
        input_boolean.turn_off(entity_id="input_boolean.allow_aurral_popup_on_shelly")
    
@pyscript_compile
def update_scene_file(media_content_id, media_content_type):
    SCENES_FILE = "/config/scenes.yaml"
    TARGET_SCENE = "kokken_paused_and_set_to_default_media"

    scenes_path = Path(SCENES_FILE)

    with scenes_path.open("r") as f:
        scenes = yaml.safe_load(f)

    for scene in scenes:
        if scene.get("name") == TARGET_SCENE:
            entity = scene["entities"]["media_player.kokken"]

            entity["media_content_id"] = media_content_id
            entity["media_content_type"] = media_content_type
            entity["state"] = "paused"
            break
    else:
        raise ValueError(f"Scene '{TARGET_SCENE_ID}' not found")

    with scenes_path.open("w") as f:
        yaml.safe_dump(
            scenes,
            f,
            allow_unicode=True,
            sort_keys=False,
        )
    
@service
@time_trigger("cron(0 2 * * *)")
async def set_default_media():
    """
    Updates the scene yaml which sets the default media (kokken_paused_and_set_to_default_media)
    """
    possible_defaults = [f"Internet radio/preset/{s}" for s in range(1,11)]
    #possible_defaults += [get_media_content_id("New Music Daily")]

    possible_defaults += ["the-voice"]
    possible_defaults += ["radio-100"]
    possible_defaults += ["nova-top-40"]
    possible_defaults += ["myrock"]
    possible_defaults += ["radiovinyl"]
    possible_defaults += ["flow"]
    possible_defaults += ["radio-soft-modern"]
    possible_defaults += ["radio-soft-classic"]
    possible_defaults += ["nj16"]
    
    # This is how to add DAB presets
    #possible_defaults += ["DAB/preset/1"] # Radio SOLO
    
    default_media = random.choice(possible_defaults)
    if "preset" in default_media:
        media_content_id = "x-rincon-stream:RINCON_804AF2CAFA8001400"
        input_text.default_radio_preset = default_media
        set_retained_audiostream_slug("media_player.kokken", None)
        set_retained_audiostream_slug("media_player.entre", None)
        set_retained_audiostream_slug("media_player.stue", None)
        set_retained_audiostream_slug("media_player.spisestue", None)
    elif "mp3radio" in get_media_content_id(default_media):
        media_content_id = "x-rincon-stream:RINCON_804AF2CAFA8001400"
        set_retained_audiostream_slug("media_player.kokken", default_media)
        set_retained_audiostream_slug("media_player.entre", default_media)
        set_retained_audiostream_slug("media_player.stue", default_media)
        set_retained_audiostream_slug("media_player.spisestue", default_media)
    else:
        media_content_id = default_media
        
    media_content_type = "favorite_item_id" if "FV:" in media_content_id else "music"

    await task.executor(
        update_scene_file,
        media_content_id,
        media_content_type,
    )

    await service.call("scene", "reload")

    log.info(
        f"Updated default media scene: "
        f"{media_content_type=} {media_content_id=}"
    )

def set_retained_audiostream_slug(entity_id, slug):
    attrs = state.getattr("pyscript.retained_audiostream_slugs") or {}
    attrs[entity_id] = slug
    state.set("pyscript.retained_audiostream_slugs", "ok", attrs)


def get_retained_audiostream_slug(entity_id):
    attrs = state.getattr("pyscript.retained_audiostream_slugs") or {}
    return attrs.get(entity_id)

    
@service
def play_audiostream_on_sonos(slug, entity_id, update_last_selected_audiostream_slug=True):
    
    if slug == "lucky-station":
        play_lucky_station(entity_id)
    else:
        media_content_id = get_media_content_id(slug)
        script.force_play_media(
            target_media_player=entity_id,
            media_content_id=media_content_id,
            media_content_type="favorite_item_id" if media_content_id.startswith("FV:") else "music"
        )    
    input_boolean.turn_off(entity_id="input_boolean.allow_sonos_popup_on_shelly")
    set_resume_npo_radio_2_after_commercials(entity_id, False)
    
    # Radio 100 and Radio vinyl are always shown on the main screen.
    if slug not in ["radio-100", "radiovinyl"] and update_last_selected_audiostream_slug:
        input_text.last_selected_audiostream_slug_2 = slug

    set_retained_audiostream_slug(entity_id, slug)
    attrs = state.getattr(entity_id)
    for grouped_entity_id in attrs.get("group_members", []):
        set_retained_audiostream_slug(grouped_entity_id, slug)
        

@state_trigger("media_player.kokken.*")
@state_trigger("media_player.stue.*")
@state_trigger("media_player.spisestue.*")
@state_trigger("media_player.entre.*")
@state_trigger("media_player.kokken")
@state_trigger("media_player.stue")
@state_trigger("media_player.spisestue")
@state_trigger("media_player.entre")
def reset_retained_audiostream_slug(var_name=None, value = None):
    
    task.unique(f"reset_retained_audiostream_slug_{var_name}")
    asyncio.sleep(30) # Sleep for 30 seconds to allow the media content ID to stabilize
    
    if value == "playing":
        attrs = state.getattr(var_name)
        sonos_media_content_id = attrs.get("media_content_id", "")

        if "bauerdk" not in sonos_media_content_id and "mp3radio" not in sonos_media_content_id:
            log.info(f"Resetting retained rayo slug - sonos_media_content_id={sonos_media_content_id}")
            set_retained_audiostream_slug(var_name, None)




@service
def play_npo_radio_2_on_sonos(entity_id):
    
    if input_text.commercials_on_npo_radio_2 == "True":
        start_npo_radio_2_filler_playlist(entity_id)
    else:
        script.play_npo_radio_2()
        script.force_play_media(
            target_media_player=entity_id,
            media_content_id="x-rincon-stream:RINCON_804AF2CAFA8001400",
            media_content_type="music"
        )    
    
    input_boolean.turn_off(entity_id="input_boolean.allow_radio_popup_on_shelly")


@state_trigger("media_player.argon_radio_2i_305890754e1c.media_content_id")
def set_resume_npo_radio_2_to_false():
    """
    Sets resume_npo_radio_2 to false when a new station is played.
    Because it should never be True if a station which is not NPO radio 2 is playing.
    """
    media_content_id = getattr(media_player.argon_radio_2i_305890754e1c, "media_content_id", None)
    
    if not media_content_id:
        return
    if media_content_id == "Internet radio/preset/2":
        return
    
    log.info("Setting resume_npo_radio_2_after_commercials to False")
    for media_player_obj in get_media_players():
        set_resume_npo_radio_2_after_commercials(media_player_obj.entity_id, False)










    
    
    
    
    
    
    