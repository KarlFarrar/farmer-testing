from pathlib import Path
from types import ModuleType, SimpleNamespace
from collections import Counter
import ast
import sys

root = Path(__file__).resolve().parents[1]
def enum(names):
    return SimpleNamespace(**{name:name for name in names.split()})
Entities=enum('Grass Bush Tree Carrot Pumpkin Dead_Pumpkin Sunflower')
Items=enum('Hay Wood Carrot Water Fertilizer Power')
Grounds=enum('Grassland Soil Bedrock Rock Iron')
Unlocks=enum('Mining Underground_Senses Coal Iron Prospecting')
Hats=enum('Straw_Hat Mining_Hat')
state={'size':6,'x':0,'y':0,'tiles':{},'harvests':[], 'cost_reads':Counter(),
       'inventory':dict(Hay=100000,Wood=100000,Carrot=100000,Water=0,Fertilizer=0),
       'unlocks':{'Mining':0,'Underground_Senses':0},'blocked':False,'dig_calls':0,
       'dig_success':True,'clears':0,'hat':'Straw_Hat'}
def tile():
    return state['tiles'].setdefault((state['x'],state['y']),
        dict(entity=None,ready=False,petals=7,ground='Soil',water=0.5))
def move(direction):
    if state['blocked']: return False
    dx,dy={'East':(1,0),'West':(-1,0),'North':(0,1),'South':(0,-1)}[direction]
    state['x']=(state['x']+dx)%state['size'];state['y']=(state['y']+dy)%state['size']
    return True
def costs(entity):
    return {'Carrot':{'Hay':2,'Wood':3},'Pumpkin':{'Carrot':2},'Sunflower':{'Carrot':1}}.get(entity,{})
def get_cost(entity):
    state['cost_reads'][entity]+=1
    return costs(entity)
def plant(entity):
    if tile()['entity'] not in [None,'Dead_Pumpkin']: return False
    if any(state['inventory'].get(item,0)<value for item,value in costs(entity).items()):return False
    for item,value in costs(entity).items(): state['inventory'][item]-=value
    tile().update(entity=entity,ready=False,petals=7)
    return True
def harvest():
    state['harvests'].append((tile()['entity'],tile()['petals'],tile()['ready']))
    tile().update(entity=None,ready=False)
    return True
def use_item(item):
    if state['inventory'].get(item,0)<1:return False
    state['inventory'][item]-=1
    if item=='Water':tile()['water']=min(1,tile()['water']+0.25)
    return True
def clear():
    state['clears']+=1;state['tiles']={};state['x']=0;state['y']=0
def dig():
    state['dig_calls']+=1
    return state['dig_success']
api=dict(Entities=Entities,Items=Items,Grounds=Grounds,Unlocks=Unlocks,Hats=Hats,
         East='East',West='West',North='North',South='South',
         get_world_size=lambda:state['size'],get_pos_x=lambda:state['x'],get_pos_y=lambda:state['y'],get_pos_z=lambda:0,
         move=move,plant=plant,harvest=harvest,get_cost=get_cost,
         get_entity_type=lambda:tile()['entity'],get_ground_type=lambda:tile()['ground'],
         till=lambda:tile().update(ground='Grassland' if tile()['ground']=='Soil' else 'Soil'),
         can_harvest=lambda:tile()['ready'],measure=lambda:tile()['petals'],
         num_items=lambda item:state['inventory'].get(item,0),get_water=lambda:tile()['water'],use_item=use_item,
         num_unlocked=lambda unlock:state['unlocks'].get(unlock,0),
         change_hat=lambda hat:state.update(hat=hat),clear=clear,dig=dig)
names=['config','resources','farm_navigation','farm_layout','crop_care',
       'pumpkin_strategy','sunflower_strategy','farm','mining_navigation',
       'mining_common','coal_strategy','iron_strategy','under_crop_common',
       'rice_strategy','bamboo_strategy','pet_pumpkin_strategy','quartz_strategy','mushroom_strategy','mine_survey','mine_expedition','mining']
mods={}
for name in names:
    path=root/(name+'.py');source=path.read_text();tree=ast.parse(source)
    assert not any(isinstance(node,(ast.For,ast.ClassDef,ast.ListComp,ast.SetComp,ast.DictComp,ast.GeneratorExp)) for node in ast.walk(tree))
    mod=ModuleType(name);mod.__dict__.update(api);sys.modules[name]=mod
    exec(compile(source,str(path),'exec'),mod.__dict__);mods[name]=mod
ast.parse((root/'main.py').read_text())
config=mods['config'];layout=mods['farm_layout'];farm=mods['farm'];care=mods['crop_care'];sun=mods['sunflower_strategy']

# Data-driven layouts and complete supporting patterns at current/future sizes.
layouts=0
for size in [6,7,8,9,12,16,24,32]:
    state['size']=size
    for mode in config.FARM_PRESETS:
        for support in [False,True]:
            config.FARM_PRESET=mode;config.SUPPORT_INPUTS=support
            assert layout.validate() is None
            plan=layout.build();counts=Counter(plan['tiles'].values())
            assert len(plan['tiles'])==size*size and sum(plan['counts'].values())==size*size
            assert dict(counts)=={key:value for key,value in plan['counts'].items() if value}
            patch=plan['pumpkin']
            assert counts['pumpkin']==(patch['side']**2 if patch else 0)
            if mode=='balanced' or (support and mode in ['carrots','pumpkins','power']):
                assert all(counts[key]>0 for key in ['grass','wood','carrot'])
            layouts+=1
state.update(size=6,x=0,y=0,tiles={});config.FARM_PRESET='balanced';config.SUPPORT_INPUTS=True
plan=layout.build()
assert plan['counts']==dict(grass=4,wood=4,carrot=7,pumpkin=9,sunflower=12)
config.FARM_PRESET='grass'
assert plan['counts']['pumpkin']==9
config.FARM_PRESET='balanced'

# Planting costs cached once per entity per pass and refreshed next pass.
ctx=farm.new_context(plan);state['inventory']['Carrot']=18
assert not mods['resources'].can_afford('Sunflower',ctx['sunflower_reserves'],ctx['costs'])
state['inventory']['Carrot']=19
assert mods['resources'].can_afford('Sunflower',ctx['sunflower_reserves'],ctx['costs'])
assert state['cost_reads']['Sunflower']==1
ctx=farm.new_context(plan)
mods['resources'].can_afford('Sunflower',ctx['sunflower_reserves'],ctx['costs'])
assert state['cost_reads']['Sunflower']==2
state['inventory']['Carrot']=100000

# End-to-end fresh scan visits all coordinates, plants the intended crop,
# and does not harvest newly planted pumpkins or immature sunflowers.
ctx=farm.run_pass(plan)
assert ctx is not None and not ctx['pumpkins_ready']
assert len(ctx['sunflowers'])==12 and not state['harvests']
actual=Counter()
for coordinate,expected in plan['tiles'].items():
    actual_entity=state['tiles'][coordinate]['entity']
    assert care.key_for_entity(actual_entity)==expected

# Mature sunflower ordering, with newly planted maximum stopping smaller ones.
state['tiles']={(4,0):dict(entity='Sunflower',petals=15,ready=True,ground='Soil',water=0.5),
                (5,0):dict(entity='Sunflower',petals=14,ready=True,ground='Soil',water=0.5)}
ctx=farm.new_context(plan)
ctx['sunflowers']=[dict(x=4,y=0,petals=15,ready=True),dict(x=5,y=0,petals=14,ready=True)]
original=care.plant_crop
def replant_max(crop,context):
    tile().update(entity='Sunflower',petals=15,ready=False)
    return True
care.plant_crop=replant_max
assert sun.finish(plan,ctx)
assert ctx['sunflower_harvests']==1 and [entry[1] for entry in state['harvests']]==[15]
care.plant_crop=original
assert sun.select([dict(petals=15,ready=False),dict(petals=14,ready=True)])==-1

# Old sunflowers stay in the global record even in a new grass preset.
config.FARM_PRESET='grass';grass_plan=layout.build();ctx=farm.new_context(grass_plan)
state.update(x=5,y=0);farm.visit(grass_plan,ctx)
assert len(ctx['sunflowers'])==1
assert not care.clear_old(ctx)

# Dead pumpkin replacement and no premature healthy pumpkin harvesting.
config.FARM_PRESET='balanced';state.update(x=0,y=0,harvests=[])
tile().update(entity='Dead_Pumpkin',ready=False)
ctx=farm.new_context(plan)
assert mods['pumpkin_strategy'].tend(ctx) is False
assert tile()['entity']=='Pumpkin'
state['harvests']=[]
assert mods['pumpkin_strategy'].tend(ctx) is False and not state['harvests']

# Water targets stop topping up; no inventory means no waiting loop.
state['inventory']['Water']=4;tile()['water']=0
care.maintain('carrot',ctx)
assert tile()['water']==0.5 and ctx['water_used']==2
care.maintain('carrot',ctx)
assert ctx['water_used']==2
state['inventory']['Water']=0;tile()['water']=0
care.maintain('carrot',ctx)

# Both navigation modules stop on a blocked move, rather than spinning.
state.update(x=0,y=0,blocked=True)
assert not mods['farm_navigation'].go_to(1,0)
assert not mods['mining_navigation'].go_to(1,0)
state['blocked']=False

# Mining guard before any reset; successful bounded world; failed digs bounded.
config.MINING_PRESET='blocks'
assert mods['mining'].run() is False and state['clears']==0
state['unlocks']['Mining']=1
config.MINING_WORLDS=1;config.MINING_SWEEPS_PER_WORLD=2
assert mods['mining'].run() is True
assert state['clears']==1 and state['dig_calls']==72 and state['hat']=='Mining_Hat'
state['dig_success']=False;before=state['dig_calls']
assert mods['mining'].run() is False
assert state['dig_calls']-before==config.MINING_DIG_ATTEMPTS

# Unlock toggles remove only the corresponding planned special areas.
config.PUMPKINS_ENABLED=False;config.SUNFLOWERS_ENABLED=False
assert layout.validate() is None
plain=layout.build()
assert plain['counts']['sunflower']==0 and plain['counts']['pumpkin']==0
print(f'PASS: {layouts} layouts; stable plans; full farm pass; cost cache/reserves; sunflower ordering/transitions; pumpkin repair; watering; blocked movement; bounded mining and unlock guards.')
