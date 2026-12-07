"""Offline crop/hover model; this does not run the game's interpreter."""
from pathlib import Path
from types import ModuleType, SimpleNamespace
from collections import Counter
import ast
import sys

ROOT = Path(__file__).resolve().parents[1]
def enum(names):
    return SimpleNamespace(**{name:name for name in names.split()})
Entities=enum('Grass Bush Tree Carrot Pumpkin Dead_Pumpkin Sunflower Rice Bamboo')
Items=enum('Hay Wood Carrot Water Fertilizer Coal Iron Pumpkin Rice Bamboo')
Grounds=enum('Grassland Soil Dirt Clay Rice_Terrace Dry_Rice_Terrace Rock Iron Coal Bedrock Petrified_Pumpkin')
Unlocks=enum('Mining Underground_Senses Coal Iron Rice Bamboo Petrified_Pumpkins Prospecting')
Hats=enum('Straw_Hat Mining_Hat')
state=dict(size=6,x=0,y=0,z={},plants={},ground_override={},inventory=Counter(),
           now=0,hover=1,resets=0,events=[],no_clay=False,frozen=False,blocked=False,
           hover_failed=False,fossil_depth=22,bedrock_depth=30,
           unlocks={name:1 for name in vars(Unlocks)})
directions={'North':(0,1),'East':(1,0),'South':(0,-1),'West':(-1,0)}
def coord(direction=None):
    dx,dy=directions.get(direction,(0,0))
    return ((state['x']+dx)%state['size'],(state['y']+dy)%state['size'])
def z(direction=None):return state['z'].get(coord(direction),0)
def tick(amount=0.2):
    state['now']+=amount
    if state['frozen']:return
    for point,plant in state['plants'].items():
        if plant['kind']=='Bamboo' and point!=coord():
            plant['height']=min(plant['target'],plant['height']+amount)
def ground(direction=None):
    point=coord(direction)
    if point in state['ground_override']:
        plant=state['plants'].get(point)
        if plant and plant['kind']=='Rice' and not state['frozen'] and state['now']-plant['born']>=1:
            return 'Dry_Rice_Terrace'
        return state['ground_override'][point]
    depth=-z(direction);x,y=point
    if depth==0:return 'Grassland'
    if depth<3:return 'Dirt'
    if depth<5 and not state['no_clay']:return 'Clay'
    if depth<20:return 'Rock'
    if state['fossil_depth']<=depth<state['fossil_depth']+3 and x<3 and y<3:return 'Petrified_Pumpkin'
    if depth>=state['bedrock_depth']:return 'Bedrock'
    return 'Dirt'
def entity():
    plant=state['plants'].get(coord())
    return plant['kind'] if plant else None
def ready():
    plant=state['plants'].get(coord())
    if not plant or state['frozen']:return False
    if plant['kind']=='Rice':return state['now']-plant['born']>=1
    return plant['stage']==2 and plant['height']>=plant['target']
def move(direction):
    if state['blocked']:return False
    tick();state['x'],state['y']=coord(direction)
    plant=state['plants'].get(coord())
    if plant and plant['kind']=='Bamboo':
        if state['hover']==1 and ready():
            state['inventory']['Bamboo']+=int(plant['height']-1)**2
            state['events'].append(('partial',coord()))
            plant.update(height=1,stage=0,target=2)
        elif state['hover']==plant['target'] and plant['height']>=plant['target'] and plant['stage']<2:
            plant['stage']+=1;plant['target']+=2
            state['events'].append(('fruit',coord()))
    return True
def hover(height):
    if state['hover_failed'] or not 0<=height<=18:return False
    plant=state['plants'].get(coord())
    if plant and plant['kind']=='Bamboo' and height<plant['height']:return False
    state['hover']=height
    return True
def cost(entity):
    return {'Rice':{'Hay':2},'Bamboo':{'Rice':4}}.get(entity,{})
def plant(entity):
    tick();point=coord()
    if point in state['plants']:return False
    required='Clay' if entity=='Rice' else 'Soil'
    if ground()!=required:return False
    if any(state['inventory'][item]<value for item,value in cost(entity).items()):return False
    for item,value in cost(entity).items():state['inventory'][item]-=value
    if entity=='Rice':
        state['plants'][point]=dict(kind='Rice',born=state['now'])
        state['ground_override'][point]='Rice_Terrace'
    else:state['plants'][point]=dict(kind='Bamboo',height=0,stage=0,target=2)
    state['hover']=1;state['events'].append(('plant',entity,point))
    return True
def harvest():
    tick();point=coord();kind=entity()
    if kind=='Rice' and ready():
        state['inventory']['Rice']+=8
        state['ground_override'][point]='Dry_Rice_Terrace'
    state['plants'].pop(point,None);state['hover']=1
    state['events'].append(('harvest',kind,point))
    return True
def dig():
    if ground()=='Bedrock':return False
    tick();material=ground()
    if material=='Petrified_Pumpkin':state['inventory']['Pumpkin']+=1
    state['events'].append(('dig',coord(),sum(p['kind']=='Rice' for p in state['plants'].values())))
    state['z'][coord()]=z()-1
    state['ground_override'].pop(coord(),None);state['hover']=1
    return True
def clear():
    state.update(x=0,y=0,z={},plants={},ground_override={},hover=1)
    state['resets']+=1
def fresh(size=6):
    state.update(size=size,x=0,y=0,z={},plants={},ground_override={},inventory=Counter(Hay=10000,Rice=10000),
                 now=0,hover=1,resets=0,events=[],no_clay=False,frozen=False,blocked=False,
                 hover_failed=False,fossil_depth=22,bedrock_depth=30)
api=dict(Entities=Entities,Items=Items,Grounds=Grounds,Unlocks=Unlocks,Hats=Hats,
         North='North',East='East',South='South',West='West',
         get_world_size=lambda:state['size'],get_pos_x=lambda:state['x'],get_pos_y=lambda:state['y'],
         get_pos_z=z,get_ground_type=ground,get_entity_type=entity,can_harvest=ready,
         move=move,hover=hover,get_hover=lambda:state['hover'],plant=plant,harvest=harvest,dig=dig,clear=clear,
         till=lambda:state['ground_override'].update({coord():'Soil'}),
         change_hat=lambda hat:None,get_cost=cost,num_items=lambda item:state['inventory'][item],
         num_unlocked=lambda unlock:state['unlocks'].get(unlock,0),do_a_flip=lambda:tick(1),
         measure=lambda:state['plants'][coord()]['target'] if entity()=='Bamboo' else None,
         print=lambda *args:None)
mods={}
for name in ['config','resources','mining_navigation','mining_common','coal_strategy','iron_strategy',
             'under_crop_common','rice_strategy','bamboo_strategy','pet_pumpkin_strategy','quartz_strategy','mushroom_strategy','mine_survey','mine_expedition','mining']:
    path=ROOT/(name+'.py');source=path.read_text();tree=ast.parse(source)
    assert not any(isinstance(n,(ast.For,ast.ClassDef,ast.ListComp,ast.SetComp,ast.DictComp,ast.GeneratorExp)) for n in ast.walk(tree))
    mod=ModuleType(name);mod.__dict__.update(api);sys.modules[name]=mod
    exec(compile(source,str(path),'exec'),mod.__dict__);mods[name]=mod
config=mods['config'];mining=mods['mining'];config.MINING_WORLDS=1

# Consume successive clay layers, never excavating beside a planted rice crop.
fresh();config.MINING_PRESET='rice'
assert mining.run()
assert state['inventory']['Rice']==10000+2*36*8
assert len([e for e in state['events'] if e[0]=='plant'])==72
assert all(e[2]==0 for e in state['events'] if e[0]=='dig')
assert not state['plants']

# The next sheet is not planted when the entire batch is unaffordable.
fresh();state['inventory']['Hay']=2
assert not mining.run()
assert not [e for e in state['events'] if e[0]=='plant']
fresh();state['inventory']['Hay']=0
assert not mining.run() and state['resets']==0

# A never-growing rice batch stops with living plants preserved.
fresh();state['frozen']=True;old=config.RICE_MAX_PASSES;config.RICE_MAX_PASSES=1
assert not mining.run() and len(state['plants'])==36
assert not [e for e in state['events'] if e[0]=='harvest']
config.RICE_MAX_PASSES=old
fresh();state['no_clay']=True
report=mods['rice_strategy'].collect_world()
assert report['ok'] and report['gain']==0 and not state['plants']

# Bamboo plucks fruits, retains stems, and spends rice only at initial planting.
fresh();config.MINING_PRESET='bamboo'
assert mining.run()
assert state['inventory']['Rice']==10000-18*4
assert len([e for e in state['events'] if e[0]=='plant'])==18
assert len([e for e in state['events'] if e[0]=='partial'])==18*config.BAMBOO_HARVESTS_PER_PLANT
assert state['inventory']['Bamboo']>0 and len(state['plants'])==18
assert all(y%2==1 for x,y in state['plants'])
for size in [2,6,7,8,32]:
    layout=mods['bamboo_strategy'].layout(size)
    assert len(layout)==size*(size//2)
    assert all(p['lane_y']==p['y']-1 and p['lane_y']%2==0 for p in layout)

# Full-layout affordability and a rice reserve are checked before resetting.
fresh();state['inventory']['Rice']=18*4-1
assert not mining.run() and state['resets']==0
fresh();state['inventory']['Rice']=18*4;config.BAMBOO_RICE_RESERVE=1
assert not mining.run() and state['resets']==0
config.BAMBOO_RICE_RESERVE=0
fresh(1)
assert not mining.run() and state['resets']==0

# Hover and growth failures are bounded without destroying bamboo stems.
fresh();state['hover_failed']=True
assert not mining.run()
fresh();state['frozen']=True;old=config.BAMBOO_MAX_PASSES;config.BAMBOO_MAX_PASSES=1
assert not mining.run() and len(state['plants'])==18
assert state['inventory']['Bamboo']==0
config.BAMBOO_MAX_PASSES=old

# Petrified blocks give ordinary Pumpkin items and use a separate action budget.
fresh();config.MINING_PRESET='petrified_pumpkins'
assert mining.run() and state['inventory']['Pumpkin']>0
fresh();state['fossil_depth']=270;state['bedrock_depth']=290
old_depth=config.PETRIFIED_MAX_DEPTH;config.PETRIFIED_MAX_DEPTH=280
old_shafts=config.MINING_MAX_SHAFTS_PER_WORLD;config.MINING_MAX_SHAFTS_PER_WORLD=1
assert mining.run() and state['inventory']['Pumpkin']>0
config.PETRIFIED_MAX_DEPTH=old_depth;config.MINING_MAX_SHAFTS_PER_WORLD=old_shafts

# Research validation and invalid budgets happen before a world reset.
for preset,unlock in [('rice','Rice'),('bamboo','Bamboo'),('petrified_pumpkins','Petrified_Pumpkins')]:
    fresh();config.MINING_PRESET=preset;state['unlocks'][unlock]=0
    assert not mining.run() and state['resets']==0
    state['unlocks'][unlock]=1
for preset,setting in [('rice','RICE_MAX_PASSES'),('bamboo','BAMBOO_MAX_PASSES'),('petrified_pumpkins','PETRIFIED_SHAFT_ACTIONS')]:
    fresh();config.MINING_PRESET=preset;old=getattr(config,setting);setattr(config,setting,0)
    assert not mining.run() and state['resets']==0
    setattr(config,setting,old)
print('PASS: clay cycles and excavation barrier; batch costs; bamboo fruit/hover, access lanes and retained stems; growth limits; petrified yields; unlock and budget guards.')
