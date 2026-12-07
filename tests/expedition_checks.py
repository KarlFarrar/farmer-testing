from pathlib import Path
from types import ModuleType, SimpleNamespace
from collections import Counter
import sys
root=Path(__file__).resolve().parents[1]
def enum(s):return SimpleNamespace(**{x:x for x in s.split()})
Entities=enum('Grass Bush Tree Carrot Pumpkin Dead_Pumpkin Sunflower')
Items=enum('Hay Wood Carrot Water Fertilizer Coal Iron Quartz Pumpkin Mushroom')
Grounds=enum('Grassland Soil Bedrock Coal Iron Quartz Petrified_Pumpkin Mushroom Dirt')
Unlocks=enum('Mining Underground_Senses Coal Iron Quartz Petrified_Pumpkins Mushrooms Prospecting')
Hats=enum('Straw_Hat Mining_Hat')
s=dict(size=6,x=0,y=0,z={},inv=Counter(),tiles={},digs=[],moves=[],pushes=0,probes=0,clears=0,blocked=False,unlocks={x:1 for x in vars(Unlocks)})
dirs={'North':(0,1),'East':(1,0),'South':(0,-1),'West':(-1,0)}
def coord(d=None):
    dx,dy=dirs.get(d,(0,0));return ((s['x']+dx)%s['size'],(s['y']+dy)%s['size'])
def depth(d=None):return s['z'].get(coord(d),0)
def ground(d=None):return s['tiles'].get((*coord(d),depth(d)),'Dirt')
def move(d):
    if s['blocked']:return False
    s['x'],s['y']=coord(d);s['moves'].append(d);return True
def dig():
    g=ground();s['digs'].append(g)
    if g=='Mushroom':raise AssertionError('Dug mushroom')
    item={'Coal':'Coal','Iron':'Iron','Quartz':'Quartz','Petrified_Pumpkin':'Pumpkin'}.get(g)
    if item:s['inv'][item]+=1
    s['z'][coord()]=depth()-1
    return True
def clear():s['x']=s['y']=0;s['z']={};s['clears']+=1
def prospect():s['inv']['Coal']-=1;s['probes']+=1;return None
def push(d):s['pushes']+=1;s['inv']['Mushroom']+=2;return True
api=dict(Entities=Entities,Items=Items,Grounds=Grounds,Unlocks=Unlocks,Hats=Hats,North='North',East='East',South='South',West='West',get_world_size=lambda:s['size'],get_pos_x=lambda:s['x'],get_pos_y=lambda:s['y'],get_pos_z=depth,get_ground_type=ground,move=move,dig=dig,clear=clear,change_hat=lambda h:None,num_items=lambda i:s['inv'][i],num_unlocked=lambda u:s['unlocks'].get(u,0),prospect_iron=prospect,measure=lambda d=None:1,can_push=lambda d:True,push=push,print=lambda *a:None)
mods={}
for name in ['config','mining_navigation','mining_common','quartz_strategy','mushroom_strategy','mine_survey','mine_expedition']:
    mod=ModuleType(name);mod.__dict__.update(api);sys.modules[name]=mod
    exec(compile((root/(name+'.py')).read_text(),name,'exec'),mod.__dict__);mods[name]=mod
c=mods['config'];ex=mods['mine_expedition'];c.MINE_MAX_DEPTH=12;c.MINING_MAX_SHAFTS_PER_WORLD=1;c.MINE_IRON_PROBE_DEPTH=99
# The expedition delegates quartz eligibility and mushroom matching to the strategies.
quartz=mods['quartz_strategy'];mushroom=mods['mushroom_strategy']
old_quartz=quartz.is_enabled
quartz.is_enabled=lambda ground:False
assert not ex.enabled('Quartz')
quartz.is_enabled=old_quartz
assert ex.enabled('Quartz')
old_match=mushroom.match
called=[]
def match_spy(remaining):
    called.append(remaining)
    return old_match(remaining)
mushroom.match=match_spy
# A single descent collects all four ore types and preserves each inventory gain.
s['tiles']={(0,0,0):'Coal',(0,0,-1):'Iron',(0,0,-2):'Quartz',(0,0,-3):'Petrified_Pumpkin'}
r=ex.run_world()
assert r['ok'] and r['gains']=={'coal':1,'iron':1,'quartz':1,'petrified_pumpkins':1,'mushrooms':0}
assert s['clears']==1
# Disabled ore underfoot must not be dug.
s.update(tiles={(0,0,0):'Quartz'},digs=[],inv=Counter());c.MINE_COLLECT['quartz']=False
r=ex.run_world();assert r['ok'] and not s['digs']
c.MINE_COLLECT['quartz']=True
# Neighboring ore is followed across resource types.
s.update(tiles={(1,0,0):'Petrified_Pumpkin'},digs=[],moves=[],inv=Counter())
r=ex.run_world();assert r['gains']['petrified_pumpkins']==1 and 'East' in s['moves']
# Mushroom handoff stops even when repeated worlds are enabled; direct match is pushed once.
s.update(tiles={(0,0,0):'Mushroom',(0,1,-1):'Mushroom'},digs=[],inv=Counter(),pushes=0)
# clear resets depths, so lower the north neighbor in the reset hook.
common=mods['mining_common'];original=common.reset_world
def mushroom_reset():original();s['z'][(0,1)]=-1
common.reset_world=mushroom_reset
r=ex.run_world();assert r['stop_worlds'] and r['gains']['mushrooms']==2 and not s['digs'] and len(called)==1
mushroom.match=old_match
common.reset_world=original
# Coal reserve and bounded paid iron prospecting.
s.update(tiles={},digs=[],inv=Counter(Coal=12),probes=0);c.MINE_IRON_PROBE_DEPTH=0;c.IRON_COAL_RESERVE=10;c.IRON_PROSPECTS_PER_WORLD=20;c.IRON_BLIND_DIGS=1;c.MINE_MAX_DEPTH=8
r=ex.run_world();assert r['ok'] and r['coal_used']==2 and s['inv']['Coal']==10 and r['gains']['coal']==0
# A locked resource is not dug even if enabled.
s.update(tiles={(0,0,0):'Quartz'},digs=[],inv=Counter());s['unlocks']['Quartz']=0
r=ex.run_world();assert r['ok'] and not s['digs']
print('PASS: mixed resources, visible ore routing, disabled resources, mushroom handoff, coal accounting, and unlock guards.')

# Full-field surveys find remote exposed ores, including a block exposed by digging.
s['unlocks']['Quartz']=1
s.update(tiles={(0,0,0):'Dirt',(3,3,0):'Quartz',(3,3,-1):'Coal'},digs=[],moves=[],inv=Counter(),probes=0)
c.MINE_SURVEY_INTERVAL=2;c.MINE_SURVEY_MAX_PASSES=4;c.MINE_SURVEY_MAX_ACTIONS=1000
c.MINE_MAX_ACTIONS=1000;c.MINE_MAX_DEPTH=3;c.MINE_IRON_PROBE_DEPTH=99
r=ex.run_world()
assert r['ok'] and r['gains']['quartz']==1 and r['gains']['coal']==1, r
# The drone revisits the remotely exposed coordinate to collect the second block.
assert s['digs'].count('Quartz')==1 and s['digs'].count('Coal')==1

# Survey pass limit preserves the world and reports an incomplete result.
s.update(tiles={(3,3,0):'Quartz',(3,3,-1):'Coal'},digs=[],moves=[],inv=Counter())
c.MINE_SURVEY_MAX_PASSES=1
r=ex.run_world()
assert r['ok'] and r['stop_worlds'] and 'incomplete' in r['reason'] and r['gains']['quartz']==1

# Action limits stop explicitly before completing the field.
s.update(tiles={(3,3,0):'Quartz'},digs=[],moves=[],inv=Counter())
c.MINE_SURVEY_MAX_PASSES=4;c.MINE_SURVEY_MAX_ACTIONS=3
r=ex.run_world()
assert r['ok'] and r['stop_worlds'] and 'action limit' in r['reason']

# Mushrooms encountered in a survey stop the expedition without digging them.
s.update(tiles={(3,3,0):'Mushroom'},digs=[],moves=[],inv=Counter())
c.MINE_SURVEY_MAX_ACTIONS=1000
r=ex.run_world()
assert r['ok'] and r['stop_worlds'] and 'Mushroom' in r['reason'] and 'Mushroom' not in s['digs']
print('PASS: interval survey finds distant ore, repeats for newly exposed blocks, and stops on limits or mushroom layers.')

# A dense exposed seam needs more than eight passes; zero limits must resume descent.
s['unlocks']['Quartz']=1
s.update(tiles={(3,3,-i):'Quartz' for i in range(10)},digs=[],moves=[],inv=Counter())
c.MINE_SURVEY_INTERVAL=2;c.MINE_SURVEY_MAX_PASSES=0;c.MINE_SURVEY_MAX_ACTIONS=0
c.MINE_MAX_ACTIONS=0;c.MINE_MAX_DEPTH=7;c.MINE_IRON_PROBE_DEPTH=99
r=ex.run_world()
assert r['ok'] and not r['stop_worlds'] and s['z'][(0,0)]== -7, r
assert r['gains']['quartz']==7
# Positive limits still stop rather than falsely reporting a complete scan.
s.update(tiles={(3,3,0):'Quartz',(3,3,-1):'Quartz'},digs=[],moves=[],inv=Counter())
c.MINE_SURVEY_MAX_PASSES=1
r=ex.run_world()
assert r['stop_worlds'] and 'pass limit' in r['reason']
print('PASS: uncapped survey clears dense ore and resumes descent across checkpoints.')
