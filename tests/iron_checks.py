"""Offline prospecting model. Run: python tests/iron_checks.py"""
from pathlib import Path
from types import ModuleType, SimpleNamespace
from collections import Counter
import ast
import sys

ROOT=Path(__file__).resolve().parents[1]
def enum(names):return SimpleNamespace(**{name:name for name in names.split()})
Entities=enum('Grass Bush Tree Carrot Pumpkin Dead_Pumpkin Sunflower')
Items=enum('Hay Wood Carrot Water Fertilizer Coal Iron')
Grounds=enum('Grassland Soil Dirt Clay Rock Coal Iron Bedrock')
Unlocks=enum('Mining Underground_Senses Coal Iron Prospecting')
Hats=enum('Straw_Hat Mining_Hat')
state={}
ways={'North':(0,1),'East':(1,0),'South':(0,-1),'West':(-1,0)}
def coord(direction=None):
    dx,dy=ways.get(direction,(0,0))
    return ((state['x']+dx)%state['size'],(state['y']+dy)%state['size'])
def depth(direction=None):return state['depths'].get(coord(direction),state['start_z'])
def ground(direction=None):
    x,y=coord(direction);point=(x,y,depth(direction))
    if point in state['ores'] and point not in state['mined']:return 'Iron'
    if point in state['coal'] and point not in state['mined']:return 'Coal'
    if depth(direction)<=-40:return 'Bedrock'
    return 'Rock' if depth(direction)<=-2 else 'Dirt'
def move(direction):
    if state['blocked']:return False
    state['x'],state['y']=coord(direction);state['moves'].append(direction)
    return True
def dig():
    state['digs']+=1
    if state['dig_failed']:return False
    material=ground()
    if material=='Bedrock':return False
    if not state['stalled']:
        if material in ['Iron','Coal']:
            state['inventory'][material]+=1
            state['mined'].add((*coord(),depth()))
        state['depths'][coord()]=depth()-1
    return True
def clear():
    state.update(x=0,y=0,depths=dict(state['initial_depths']),mined=set())
    state['resets']+=1
def prospect():
    assert state['mode']!='forbidden', 'The fallback called prospect_iron().'
    if state['inventory']['Coal']<1:return None
    state['inventory']['Coal']-=1;state['probes']+=1
    if state['mode']=='none':return None
    if state['mode']=='invalid':return 'Up'
    if state['mode']=='resize':state['size']=7;return None
    if state['mode']=='blocked':state['blocked']=True;return 'East'
    if state['mode']=='east':return 'East'
    if state['mode']=='east_once':return 'East' if state['probes']==1 else None
    remaining=[p for p in state['ores'] if p not in state['mined']]
    if not remaining:return None
    size=state['size'];x,y=coord()
    def distance(point):
        px,py,pz=point
        return min((px-x)%size,(x-px)%size)+min((py-y)%size,(y-py)%size)+abs(pz-depth())
    px,py,pz=min(remaining,key=distance)
    if x!=px:return 'East' if (px-x)%size<=(x-px)%size else 'West'
    if y!=py:return 'North' if (py-y)%size<=(y-py)%size else 'South'
    return None
def fresh(coal=100):
    state.clear();state.update(size=6,x=0,y=0,start_z=0,depths={},initial_depths={},mined=set(),
        inventory=Counter(Coal=coal),ores={(2,2,-6)},coal=set(),digs=0,probes=0,moves=[],
        resets=0,blocked=False,dig_failed=False,stalled=False,mode='nearest',
        unlocks={name:1 for name in vars(Unlocks)})
fresh()
api=dict(Entities=Entities,Items=Items,Grounds=Grounds,Unlocks=Unlocks,Hats=Hats,
    North='North',East='East',South='South',West='West',
    get_world_size=lambda:state['size'],get_pos_x=lambda:state['x'],get_pos_y=lambda:state['y'],
    get_pos_z=depth,get_ground_type=ground,move=move,dig=dig,clear=clear,
    prospect_iron=prospect,num_items=lambda item:state['inventory'][item],
    num_unlocked=lambda unlock:state['unlocks'].get(unlock,0),change_hat=lambda hat:None,print=lambda *args:None)
mods={}
for name in ['config','resources','mining_navigation','mining_common','coal_strategy','iron_strategy',
             'under_crop_common','rice_strategy','bamboo_strategy','pet_pumpkin_strategy','quartz_strategy','mushroom_strategy','mine_survey','mine_expedition','mining']:
    path=ROOT/(name+'.py');source=path.read_text();tree=ast.parse(source)
    assert not any(isinstance(n,(ast.For,ast.ClassDef,ast.ListComp,ast.SetComp,ast.DictComp,ast.GeneratorExp)) for n in ast.walk(tree))
    mod=ModuleType(name);mod.__dict__.update(api);sys.modules[name]=mod
    exec(compile(source,str(path),'exec'),mod.__dict__);mods[name]=mod
config=mods['config'];iron=mods['iron_strategy'];common=mods['mining_common']
config.MINING_MAX_SHAFTS_PER_WORLD=1
config.IRON_COAL_RESERVE=0
config.IRON_MAX_DEPTH=18

# Guidance finds a buried deposit off the original shaft's line.
report=iron.collect_world()
assert report['ok'] and report['gain']==1 and report['prospects']>0
assert report['coal_used']==report['prospects']==state['probes']
guided_digs=state['digs']
fresh();config.IRON_USE_PROSPECTING=False
report=iron.collect_world()
assert report['ok'] and report['gain']==0 and state['probes']==0
config.IRON_USE_PROSPECTING=True

# Exactly one paid call per decision: one East hint, then one None hint.
fresh();state.update(start_z=-2,mode='east_once',ores=set())
old_depth=config.IRON_MAX_DEPTH;config.IRON_MAX_DEPTH=8
report=iron.collect_world()
assert report['ok'] and state['probes']==2 and state['moves']==['East']
config.IRON_MAX_DEPTH=old_depth

# None while directly above ore still leads to digging and collecting it.
fresh();state['ores']={(0,0,-6)}
report=iron.collect_world()
assert report['ok'] and report['gain']==1
assert state['probes']<state['digs']

# Visible ore is free to identify and is mined before any paid prospecting.
fresh();state.update(start_z=-2,ores={(0,0,-2)})
old_actions=config.MINING_SHAFT_ACTIONS;config.MINING_SHAFT_ACTIONS=1
report=iron.collect_world()
assert report['gain']==1 and state['probes']==0
fresh();state.update(start_z=-2,ores={(0,1,-2)})
config.MINING_SHAFT_ACTIONS=2
report=iron.collect_world()
assert report['gain']==1 and state['probes']==0
config.MINING_SHAFT_ACTIONS=old_actions

# Reserve is respected, including a stricter shared reserve.
fresh(coal=11);config.IRON_COAL_RESERVE=10
report=iron.collect_world()
assert report['ok'] and report['coal_used']==1 and state['inventory']['Coal']==10
fresh(coal=16);config.RESOURCE_RESERVES[Items.Coal]=15
report=iron.collect_world()
assert report['ok'] and report['coal_used']==1 and state['inventory']['Coal']==15
config.RESOURCE_RESERVES.pop(Items.Coal);config.IRON_COAL_RESERVE=0
fresh(coal=0)
report=iron.collect_world()
assert report['ok'] and state['probes']==0

# Coal gained during the descent does not hide prospecting expenditure.
fresh();state['coal']={(0,0,-1)}
report=iron.collect_world()
assert report['ok'] and report['coal_used']==state['probes']
assert state['inventory']['Coal']==100+1-report['coal_used']

# A single prospecting budget is shared by all shafts, not reset per shaft.
fresh();state['mode']='east';config.MINING_MAX_SHAFTS_PER_WORLD=0
old_probes=config.IRON_PROSPECTS_PER_WORLD;config.IRON_PROSPECTS_PER_WORLD=3
report=iron.collect_world()
assert report['ok'] and state['probes']==3 and report['prospects']==3
config.IRON_PROSPECTS_PER_WORLD=old_probes;config.MINING_MAX_SHAFTS_PER_WORLD=1

# Locked/disabled prospecting falls back without calling the paid function.
fresh();state['mode']='forbidden';state['unlocks']['Prospecting']=0
assert iron.collect_world()['ok'] and state['probes']==0
fresh();state['mode']='forbidden';config.IRON_USE_PROSPECTING=False
assert iron.collect_world()['ok'] and state['probes']==0
config.IRON_USE_PROSPECTING=True

# Cyclic or inconclusive hints remain bounded by action/depth budgets.
fresh();state.update(start_z=-2,mode='east')
config.MINING_SHAFT_ACTIONS=5
report=iron.collect_world()
assert report['ok'] and state['digs']+len(state['moves'])+state['probes']<=5
config.MINING_SHAFT_ACTIONS=old_actions
fresh();state.update(mode='none',ores=set())
assert iron.collect_world()['ok'] and state['probes']<state['digs']

# Guidance never moves the drone to a neighbor below the depth limit.
fresh();state.update(start_z=-2,mode='east',initial_depths={(1,0):-30})
assert iron.collect_world()['ok'] and not state['moves']

# Explicit failures retain coal-spend reports and avoid extra actions.
for mode in ['blocked','invalid','resize']:
    fresh();state.update(start_z=-2,mode=mode)
    report=iron.collect_world()
    assert not report['ok'] and report['coal_used']==1 and state['digs']==0
fresh();state.update(start_z=-2,dig_failed=True,mode='none')
assert not iron.collect_world()['ok'] and state['digs']==config.MINING_DIG_ATTEMPTS
fresh();state.update(start_z=-2,stalled=True,mode='none')
assert not iron.collect_world()['ok'] and state['digs']==1

# Invalid settings fail before a world reset.
for setting,bad in [('IRON_COAL_RESERVE',-1),('IRON_PROSPECTS_PER_WORLD',-1),('IRON_BLIND_DIGS',0)]:
    fresh();config.MINING_PRESET='iron';old=getattr(config,setting);setattr(config,setting,bad)
    assert not mods['mining'].run() and state['resets']==0
    setattr(config,setting,old)
print('PASS: off-shaft guidance; single-call decisions; None handling; visible ore priority; coal reserves/accounting; shared budget; fallbacks; bounded hints and failures.')
