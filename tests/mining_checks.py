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
Unlocks = enum('Mining Underground_Senses Coal Iron Prospecting')
Hats = enum('Straw_Hat Mining_Hat')
state = dict(size=6, x=0, y=0, depths={}, inventory=Counter(), resets=0,
             calls=0, failed=False, blocked=False, stalled=False, ore=True,
             bedrock=False, visits=[], first_ore={}, materials={}, unlocks={name:1 for name in vars(Unlocks)})
# Keep baseline shaft tests on the no-Prospecting fallback.
state['unlocks']['Prospecting']=0

directions = {'North':(0,1), 'East':(1,0), 'South':(0,-1), 'West':(-1,0)}
def coordinate(direction=None):
    dx,dy = directions.get(direction,(0,0))
    return ((state['x']+dx)%state['size'],(state['y']+dy)%state['size'])
def depth(direction=None):
    return state['depths'].get(coordinate(direction),0)
def ground(direction=None):
    if state['bedrock']: return 'Bedrock'
    z=depth(direction);x,y=coordinate(direction)
    if (x,y,z) in state['materials']:return state['materials'][(x,y,z)]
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
        if material in ['Coal','Iron']:
            state['inventory'][material]+=1
            if material not in state['first_ore']:state['first_ore'][material]=state['calls']
        state['visits'].append((coordinate(),depth()))
        state['depths'][coordinate()]=depth()-1
    return True
def clear():
    state['resets']+=1;state['x']=0;state['y']=0;state['depths']={}
def fresh():
    state.update(x=0,y=0,depths={},inventory=Counter(),resets=0,calls=0,
                 failed=False,blocked=False,stalled=False,ore=True,bedrock=False,visits=[],first_ore={},materials={})
api = dict(Entities=Entities,Items=Items,Grounds=Grounds,Unlocks=Unlocks,Hats=Hats,
           North='North',East='East',South='South',West='West',
           get_world_size=lambda:state['size'],get_pos_x=lambda:state['x'],
           get_pos_y=lambda:state['y'],get_pos_z=depth,get_ground_type=ground,
           move=move,dig=dig,clear=clear,change_hat=lambda hat:None,
           num_items=lambda item:state['inventory'][item],
           num_unlocked=lambda unlock:state['unlocks'].get(unlock,0),print=lambda *args:None)
mods={}
for name in ['config','resources','mining_navigation','mining_common','coal_strategy','iron_strategy','under_crop_common',
       'rice_strategy','bamboo_strategy','pet_pumpkin_strategy','quartz_strategy','mushroom_strategy','mine_survey','mine_expedition','mining']:
    path=ROOT/(name+'.py');source=path.read_text();tree=ast.parse(source)
    assert not any(isinstance(node,(ast.For,ast.ClassDef,ast.ListComp,ast.DictComp,ast.SetComp,ast.GeneratorExp)) for node in ast.walk(tree))
    module=ModuleType(name);module.__dict__.update(api);sys.modules[name]=module
    exec(compile(source,str(path),'exec'),module.__dict__);mods[name]=module
config=mods['config'];mining=mods['mining'];common=mods['mining_common']
config.MINING_WORLDS=1

# Compare first collection against the old full-layer baseline in this model.
first_collection = {}
for preset,item in [('coal','Coal'),('iron','Iron')]:
    fresh();config.MINING_PRESET=preset
    assert mining.run()
    first_collection[item]=state['first_ore'][item]
    assert state['inventory'][item]>0
    assert len(state['depths'])<state['size']**2
    budget=config.COAL_MAX_DEPTH if preset=='coal' else config.IRON_MAX_DEPTH
    assert min(state['depths'].values())>=-budget
    fast_digs=state['calls']
    fresh()
    level=1
    while item not in state['first_ore']:
        assert common.excavate_layer(6,level,True)['ok']
        level+=1
    assert first_collection[item]<state['first_ore'][item]
    assert fast_digs<state['calls']
assert first_collection=={'Coal':4,'Iron':21}

# Spaced starts remain unique and in bounds as the farm grows.
for size in [1,6,7,8,12,32]:
    starts=common.shaft_starts(size)
    assert len(starts)==len(set(starts))
    assert all(0<=x<size and 0<=y<size for x,y in starts)
config.MINING_MAX_SHAFTS_PER_WORLD=2
assert len(common.shaft_starts(12))==2
config.MINING_MAX_SHAFTS_PER_WORLD=0

# Follow visible lateral ore before digging another ordinary block.
fresh();state['depths']={(0,0):-4,(0,1):-3};state['materials'][(0,1,-3)]='Coal'
report=common.search_shaft(6,'Coal',5,0,['Clay','Rock'],{})
assert report['ok'] and state['inventory']['Coal']==1
assert state['visits'][0][0]==(0,1)

# Do not follow an ore neighbor below the allowed depth.
fresh();state['depths']={(0,0):-3,(0,1):-9}
state['materials'][(0,1,-9)]='Coal'
report=common.search_shaft(6,'Coal',5,0,['Clay','Rock'],{})
assert report['ok'] and state['depths'][(0,1)]==-9

# Never re-enter a stale ore state already explored in another shaft.
fresh();state['depths']={(0,0):-4,(0,1):-3};state['materials'][(0,1,-3)]='Coal'
report=common.search_shaft(6,'Coal',5,0,['Clay','Rock'],{(0,1,-3):True})
assert report['ok'] and state['inventory']['Coal']==0

# Coal stops at the shallow seam boundary; iron bounds depth below rock.
fresh();state['depths'][(0,0)]=-16
report=common.search_shaft(6,'Coal',30,0,['Clay','Rock'],{})
assert report['ok'] and report['digs']==0
fresh();state['depths'][(0,0)]=-17
report=common.search_shaft(6,'Iron',64,3,[],{})
assert report['ok'] and report['rock_seen'] and state['depths'][(0,0)]==-20

# Both movement and digging count against the shaft action budget.
fresh();original_budget=config.MINING_SHAFT_ACTIONS;config.MINING_SHAFT_ACTIONS=2
report=common.search_shaft(6,'Coal',16,0,['Clay','Rock'],{})
assert report['ok'] and state['calls']==2
config.MINING_SHAFT_ACTIONS=original_budget

# Depth budget that cannot reach rock reports failure, rather than spinning.
fresh();config.MINING_PRESET='iron';config.IRON_MAX_DEPTH=12
assert not mining.run() and state['calls']<=len(common.shaft_starts(6))*12
config.IRON_MAX_DEPTH=64

# Missing senses/research rejected before resetting anything.
for preset,unlock in [('coal','Underground_Senses'),('coal','Coal'),('iron','Iron')]:
    fresh();config.MINING_PRESET=preset;state['unlocks'][unlock]=0
    assert not mining.run() and state['resets']==0
    state['unlocks'][unlock]=1

# Empty worlds are bounded even when indefinite operation is selected.
fresh();state['ore']=False;config.MINING_PRESET='coal';config.MINING_WORLDS=0
assert not mining.run() and state['resets']==config.MINING_MAX_EMPTY_WORLDS
config.MINING_WORLDS=1

# Failed or non-progressing digs terminate, preserving partial gains.
fresh();state['failed']=True
assert not mining.run() and state['calls']==config.MINING_DIG_ATTEMPTS
fresh();state['stalled']=True
assert not mining.run() and state['calls']==1
fresh();state['depths']={(0,0):-4,(0,1):-3};state['materials'][(0,1,-3)]='Coal';state['blocked']=True
report=common.search_shaft(6,'Coal',5,0,['Clay','Rock'],{})
assert not report['ok'] and state['calls']==0
fresh();state['bedrock']=True
assert mining.run() and state['calls']==0

# Preserve block-preset full-layer traversal and lower-tile handling.
for size in [6,7,8]:
    fresh();state['size']=size
    for level in [1,2,3]:
        before=len(state['visits'])
        report=common.excavate_layer(size,level,True)
        assert report['ok'] and report['digs']==size*size
        assert len({cell for cell,z in state['visits'][before:]})==size*size
state['size']=6
fresh();state['depths'][(0,0)]=-2
report=common.excavate_layer(6,1,True)
assert report['ok'] and report['digs']==35 and state['depths'][(0,0)]==-2

# A resize during digging is detected before another action.
fresh();original=common.dig
def resize_after_dig():
    result=dig();state['size']=7;return result
common.dig=resize_after_dig
report=common.search_shaft(6,'Coal',16,0,['Clay','Rock'],{})
assert not report['ok'] and state['calls']==1
common.dig=original;state['size']=6

# Reject invalid shaft controls before resetting the world.
for name,bad in [('MINING_SHAFT_SPACING',0),('MINING_SHAFT_ACTIONS',0),('MINING_MAX_SHAFTS_PER_WORLD',-1)]:
    fresh();old=getattr(config,name);setattr(config,name,bad)
    assert not mining.run() and state['resets']==0
    setattr(config,name,old)
print('PASS: shaft search, first-ore excavation reduction, lateral detection, depth/action limits, stale states, unlock guards, empty worlds, failures, and block regressions.')
