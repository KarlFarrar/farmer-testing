"""Offline excavation model. Run: python tests/mining_checks.py"""
from pathlib import Path
from types import ModuleType, SimpleNamespace
from collections import Counter
import ast
import sys

ROOT = Path(__file__).resolve().parents[1]
def enum(names):
    return SimpleNamespace(**{name: name for name in names.split()})
Entities = enum('Grass Bush Tree Carrot Pumpkin Dead_Pumpkin Sunflower')
Items = enum('Hay Wood Carrot Water Fertilizer Coal Iron')
Grounds = enum('Grassland Soil Dirt Clay Rock Coal Iron Bedrock')
Unlocks = enum('Mining Underground_Senses Coal Iron')
Hats = enum('Straw_Hat Mining_Hat')
state = dict(size=6, x=0, y=0, depths={}, inventory=Counter(), resets=0,
             calls=0, failed=False, blocked=False, stalled=False, ore=True,
             bedrock=False, visits=[], unlocks={name:1 for name in vars(Unlocks)})
directions = {'North':(0,1), 'East':(1,0), 'South':(0,-1), 'West':(-1,0)}
def coordinate(direction=None):
    dx,dy = directions.get(direction,(0,0))
    return ((state['x']+dx)%state['size'],(state['y']+dy)%state['size'])
def depth(direction=None):
    return state['depths'].get(coordinate(direction),0)
def ground(direction=None):
    if state['bedrock']: return 'Bedrock'
    z=depth(direction);x,y=coordinate(direction)
    if z==0:return 'Grassland'
    if z > -16:
        if state['ore'] and z==-3 and (x+y*state['size'])%5==0:return 'Coal'
        return 'Dirt'
    if z==-16:return 'Clay'
    if z > -41:
        if state['ore'] and z==-20 and (x+y*state['size'])%4==0:return 'Iron'
        return 'Rock'
    return 'Bedrock'
def move(direction):
    if state['blocked']:return False
    state['x'],state['y']=coordinate(direction)
    return True
def dig():
    state['calls']+=1
    if state['failed']:return False
    if not state['stalled']:
        material=ground()
        if material=='Bedrock':return False
        if material in ['Coal','Iron']:state['inventory'][material]+=1
        state['visits'].append((coordinate(),depth()))
        state['depths'][coordinate()]=depth()-1
    return True
def clear():
    state['resets']+=1;state['x']=0;state['y']=0;state['depths']={}
def fresh():
    state.update(x=0,y=0,depths={},inventory=Counter(),resets=0,calls=0,
                 failed=False,blocked=False,stalled=False,ore=True,bedrock=False,visits=[])
api = dict(Entities=Entities,Items=Items,Grounds=Grounds,Unlocks=Unlocks,Hats=Hats,
           North='North',East='East',South='South',West='West',
           get_world_size=lambda:state['size'],get_pos_x=lambda:state['x'],
           get_pos_y=lambda:state['y'],get_pos_z=depth,get_ground_type=ground,
           move=move,dig=dig,clear=clear,change_hat=lambda hat:None,
           num_items=lambda item:state['inventory'][item],
           num_unlocked=lambda unlock:state['unlocks'].get(unlock,0),print=lambda *args:None)
mods={}
for name in ['config','mining_navigation','mining_common','coal_strategy','iron_strategy','mining']:
    path=ROOT/(name+'.py');source=path.read_text();tree=ast.parse(source)
    assert not any(isinstance(node,(ast.For,ast.ClassDef,ast.ListComp,ast.DictComp,ast.SetComp,ast.GeneratorExp)) for node in ast.walk(tree))
    module=ModuleType(name);module.__dict__.update(api);sys.modules[name]=module
    exec(compile(source,str(path),'exec'),module.__dict__);mods[name]=module
config=mods['config'];mining=mods['mining'];common=mods['mining_common']
config.MINING_WORLDS=1

# Coal collects only the shallow budget and stops above clay.
config.MINING_PRESET='coal'
assert mining.run()
assert state['calls']==6*6*16 and set(state['depths'].values())=={-16}
assert state['inventory']['Coal']==8 and state['inventory']['Iron']==0
assert all(z>-16 for coordinate,z in state['visits'])

# Route reversal covers odd/even layouts; a level finishes before the next.
for size in [6,7,8]:
    fresh();state['size']=size
    for level in [1,2,3]:
        before=len(state['visits'])
        report=common.excavate_layer(size,level,True)
        assert report['ok'] and report['digs']==size*size
        assert len({cell for cell,z in state['visits'][before:]})==size*size
        assert set(state['depths'].values())=={-level}
state['size']=6

# Iron locates actual rock, then mines its configured upper layers.
fresh();config.MINING_PRESET='iron'
assert mining.run()
assert state['inventory']['Iron']==9 and state['inventory']['Coal']==8
assert set(state['depths'].values())=={-33}

# Absolute depth budget fails explicitly if no rock was reached.
fresh();config.IRON_MAX_DEPTH=12
assert not mining.run() and state['calls']==12*36
config.IRON_MAX_DEPTH=64

# No deepening of a tile already lowered by a cave-in.
fresh();state['depths'][(0,0)]=-2
report=common.excavate_layer(6,1,True)
assert report['ok'] and report['digs']==35 and state['depths'][(0,0)]==-2

# Missing senses/research rejected before a reset.
for preset,unlock in [('coal','Underground_Senses'),('coal','Coal'),('iron','Iron')]:
    fresh();config.MINING_PRESET=preset;state['unlocks'][unlock]=0
    assert not mining.run() and state['resets']==0
    state['unlocks'][unlock]=1

# Empty worlds cannot make an indefinite run reset forever.
fresh();state['ore']=False;config.MINING_PRESET='coal';config.MINING_WORLDS=0
assert not mining.run() and state['resets']==config.MINING_MAX_EMPTY_WORLDS
config.MINING_WORLDS=1

# Failed and falsely-successful digging are both bounded.
fresh();state['failed']=True
assert not mining.run() and state['calls']==config.MINING_DIG_ATTEMPTS
fresh();state['stalled']=True
assert not mining.run() and state['calls']==1

# A movement failure or bedrock stops without repeated digs.
fresh();state['blocked']=True
report=common.excavate_layer(6,1,True)
assert not report['ok'] and state['calls']==1
fresh();state['bedrock']=True
assert not mining.run() and state['calls']==0

# Mining report retains ore collected before an interrupted layer.
fresh();state['depths']={(x,y):-3 for x in range(6) for y in range(6)}
state['blocked']=True;state['y']=5
report=common.excavate_layer(6,4,True)
assert not report['ok'] and state['inventory']['Coal']==1

# A mid-layer field-size change stops before another dig.
fresh();original=mods['mining_common'].dig
def resize_after_dig():
    result=dig();state['size']=7;return result
mods['mining_common'].dig=resize_after_dig
report=common.excavate_layer(6,1,True)
assert not report['ok'] and state['calls']==1
mods['mining_common'].dig=original;state['size']=6
print('PASS: coal/iron collection, 6/7/8 field layouts, depth budgets, lowered tiles, unlock guards, empty worlds, failures, and interrupted layers.')
