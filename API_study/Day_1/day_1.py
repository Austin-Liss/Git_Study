import requests
from functools import lru_cache
import pandas as pd
from pathlib import Path
r = requests.get("https://pokeapi.co/api/v2/pokemon/pikachu")
import time

def get_data(pokemon) :
    r = requests.get(f"https://pokeapi.co/api/v2/pokemon/{pokemon}")
    r.raise_for_status()
    return r.json()
# print(type(r))  
# print(r.status_code)
# print(r.headers['Content-Type'])

@lru_cache(maxsize=None)
def get_json(url):
    """Fetch and parse a URL, caching by URL so repeats are free."""
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.json()
# print(r.text[:200]) # the first 200 characters from the RESPONSE 'r'
data = r.json() # r.json() takes the JSON text and converts it to Python objects. JSON objects become dicts, JSON arrays become lists, and from there it's ordinary Python. 
# print(type(data)) 
# print(data['id'])
# print(data['name'])
# print(data['types'])

# A. Deep navigation
    # A1 — Get all type names for a dual-type Pokémon
    # Do this: Request charizard and produce a list of its type names: ['fire', 'flying'].
def get_type(name) :
    data = get_data(name)
    return [t['type']['name'] for t in data['types']]
# print(get_type('pikachu'))

    # A2 — Pull the base stats into the shape you already know
    # Do this: Produce a dict like {'hp': 78, 'attack': 84, ...} for any Pokémon.
def get_stat(name) :
    data = get_data(name)
    return {t['stat']['name']:t['base_stat'] for t in data['stats']}
# print(get_stat('greninja'))

    # A3 — Count moves and find the hidden ability
    # Do this: Print how many moves the Pokémon can learn, the first five move names, and whether it has a hidden ability.
def get_moveset(name) :
    data = get_data(name)
    moves = [t['move']['name'] for t in data['moves']]
    hidden = next((a['ability']['name'] for a in data['abilities'] if a['is_hidden']),'None')
    return {'name':data['name'],
            'move_count':len(moves),
            'first_five': moves[:5],
            'hidden_abilities':hidden}
sample = get_moveset('bulbasaur')
# print(sample['name'])
# print(sample['move_count'])
# print(sample['first_five'])
# print(sample['hidden_abilities'])

# B. Following links — the real step up
    # B1 — Chain two requests
    # Do this: Get Pikachu's first ability, then make a second request to fetch that ability's details, and print its effect description.
# My version
# def check_ability_detail(name,index,lang='en') :
#     pokemon = get_data(name)
#     if (index <= len(pokemon['abilities']) & index > 0) :
#         url = pokemon['abilities'][index - 1]['ability']['url']
#         r = requests.get(url,timeout=10)
#         r.raise_for_status()
#         data = r.json() 
#         entry = next((e for e in data['effect_entries'] if e['language']['name'] == lang),None)
#         if entry is None :
#             return None,None,None
#         return pokemon['abilities'][index - 1]['ability']['name'],entry['short_effect'],entry['effect']
#     else :
#         print(f"{name} only has {len(pokemon['abilities'])} abilities, please try again!")
#         return None,None,None
# name,short,full = check_ability_detail('Blastoise',1)
# print(f"{name} : {short}")
# Claude version

# def get_ability_detail(name, index=1, lang='en'):
#     """Detail for one of a Pokémon's abilities. `index` is 1-based.

#     Returns (ability_name, short_effect, effect); the effects are None if the
#     ability has no entry in `lang`.
#     """
#     name = name.strip().lower()
#     abilities = get_json(f"https://pokeapi.co/api/v2/pokemon/{name}")['abilities']

#     if not 1 <= index <= len(abilities):
#         raise IndexError(f"{name} has {len(abilities)} abilities; index {index} is out of range")

#     ability = abilities[index - 1]['ability']
#     entries = get_json(ability['url'])['effect_entries']
#     entry = next((e for e in entries if e['language']['name'] == lang), None)

#     if entry is None:
#         return ability['name'], None, None
#     return ability['name'], entry['short_effect'], entry['effect']
# name, short, full = get_ability_detail('Blastoise', 4)
# print(f"{name}: {short}")

# B2 — Build a comparison table with a loop
# Do this: For five Pokémon of your choice, build a DataFrame with columns: name, height, weight, first type, and total base stats.
# How: Loop over a list of names.
    # Inside the loop: make the request, check status_code, build a dict for that Pokémon, append it to a list. 
    # After the loop, pd.DataFrame(rows).
    # A list of dicts is the standard shape to hand to pd.DataFrame — one dict per row, keys become columns.
    # Add time.sleep(0.5) inside the loop. Five rapid requests won't break anything, but build the habit now.
    # You're done when: You have a 5-row DataFrame and you can sort it by total stats.

def types_of(data):    return [t['type']['name'] for t in data['types']]
def stats_of(data):    return {s['stat']['name']: s['base_stat'] for s in data['stats']}
def total_stats(data): return sum(stats_of(data).values())
def make_rows(data) :
    typs = types_of(data)
    return {
        'id':          data['id'],
        'name':        data['name'],
        'height_m':    data['height'] / 10,
        'weight_kg':   data['weight'] / 10,
        'type_1':      typs[0],
        'type_2':      typs[1] if len(typs) > 1 else None,
        'total_stats': total_stats(data),
    }

def build_table_for_five(pokes,pause=0.5) :
    rows = []
    for index,name in enumerate(pokes) :
        data = get_data(name.strip().lower())
        rows.append(make_rows(data))
        if index < len(pokes) : time.sleep(pause)
    return pd.DataFrame(rows).sort_values('id',ascending=True).reset_index(drop=True)
# test = build_table_for_five(['squirtle','gastly','abra','metapod','amoonguss'])
# print(test)

# E. Not everything is JSON
    # E1 — Download an image
    # Do this: Get a Pokémon's sprite image and save it to disk as a .png you can actually open.
    # How: Find the sprite URL inside the Pokémon response — explore data['sprites'] 
    # and look for a front-facing default. Request that URL.
    # Now the important part: the response body is binary, not text.\
def download_sprite(url, path):
    """Save a binary URL to disk. Returns the Path written."""
    r = requests.get(url, timeout=10)
    r.raise_for_status()

    ctype = r.headers.get('Content-Type', '')
    if not ctype.startswith('image/'):
        raise ValueError(f"expected an image, got {ctype!r}")

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)          # bytes, not text
    return path
d = get_data('greninja')
url  = d['sprites']['front_shiny']
download_sprite(url, f"sprites/{d['name']}.png")