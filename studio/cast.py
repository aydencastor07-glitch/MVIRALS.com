"""The recurring cast of Midnight Tales."""
import os, subprocess, sys
from kit import *
from actors import Actor, RB
HERE = os.path.dirname(os.path.abspath(__file__))


def hero(name='milo'):
    """Milo: 25, shaved head, purple hoodie with a moon badge."""
    out = f'{HERE}/build/milo_head'; os.makedirs(f'{HERE}/build', exist_ok=True)
    if not os.path.exists(out + '_color.png'):
        subprocess.run([sys.executable, f'{HERE}/shave.py', f'{RB}/Assets/Avatars/Adults/Male_Adult_07/Textures/m013_head', out], check=True)
    a = Actor(name, 'Male_Adult_20')
    a.swap_head(Actor(name + '_h', 'Male_Adult_07'), out)
    a.round_skull()
    a.outfit((.24, .06, .62), (1.0, .70, .10), skin_gain=(.86, .70, .56))
    return a
