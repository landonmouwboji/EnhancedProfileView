import urllib.parse,base64,gzip,io,struct,json,re,urllib.request,functools,time,concurrent.futures
from pathlib import Path
ROOT='https://raw.githubusercontent.com/NotEnoughUpdates/NotEnoughUpdates-REPO/master/'
CACHE=Path(__file__).parent/'data-cache'
@functools.lru_cache(maxsize=2048)
def repo(path):
    f=CACHE/path.replace('/','_')
    try:
        if f.exists() and time.time()-f.stat().st_mtime<86400: return json.loads(f.read_text('utf-8'))
        with urllib.request.urlopen(ROOT+path,timeout=5) as r: d=json.load(r)
        CACHE.mkdir(exist_ok=True); f.write_text(json.dumps(d),'utf-8'); return d
    except Exception:
        try: return json.loads(f.read_text('utf-8'))
        except Exception: return {}
def level(x,steps,cap=None,start=0):
    if not isinstance(x,(int,float)) or not steps: return None
    n=start
    for cost in steps:
        if cap is not None and n>=cap or x<cost: break
        x-=cost; n+=1
    return n

def title(s): return str(s).replace('_',' ').title()
def stat(label,x,n):
    return {'label':label,'value':(f'Level {n} | ' if n is not None else '')+(f'{x:,.0f} XP' if isinstance(x,(int,float)) else 'Unavailable')}
def skills(x,m):
    c=repo('constants/leveling.json'); out=[]
    for k,v in (x or {}).items():
        s=k.lower().removeprefix('skill_');
        if s in ('dungeoneering','dungeons','catacombs'): continue
        if s.endswith('_cap') or s.endswith('_level_cap'): continue
        cap=c.get('leveling_caps',{}).get(s); steps=c.get('leveling_xp',[])
        if s=='runecrafting': steps=c.get('runecrafting_xp',[])
        elif s in ('social','social2'): s='social'; cap=25; steps=[50,100,150,250,500,750,1000,1250,1500,2000,2500,3000,3750,4500,6000,8000,10000,12500,15000,20000,25000,30000,35000,40000,50000]
        elif s not in c.get('leveling_caps',{}): steps=[]
        if s=='foraging':
            cap=57
            if len(steps)>=50:
                steps=list(steps[:50])+[4300000,4600000,4900000,5200000,5500000,5800000,6100000]
        elif s=='farming':
            unlock=((m.get('jacobs_contest') or {}).get('perks') or {}).get('farming_level_cap')
            cap=min(60,50+unlock) if isinstance(unlock,int) else 60
        elif s=='taming':
            unlock=((m.get('pets_data') or {}).get('pet_care') or {}).get('pet_types_sacrificed')
            cap=min(60,50+len(set(unlock))) if isinstance(unlock,list) else 60
        r=stat(title(s),v,level(v,steps,cap)); r['computed_level']=level(v,steps,cap); r['item']={'mining':'diamond_pickaxe','foraging':'oak_sapling','farming':'golden_hoe','combat':'diamond_sword','enchanting':'enchanting_table','taming':'ghast_spawn_egg','fishing':'fishing_rod','alchemy':'brewing_stand','carpentry':'crafting_table','hunting':'lead','social':'emerald','runecrafting':'magma_cream'}.get(s,'book'); r['tooltip']=[title(s),r['value']]
        if s in ('farming','taming') and cap==60 and unlock is None: r['value']=r['value'].replace('Level ','XP level ',1)
        out.append(r)
    return sorted(out,key=lambda r:{"Mining":0,"Foraging":1,"Farming":2}.get(r["label"],3))

def pet(p):
    typ=p.get('type','UNKNOWN'); tier=p.get('tier','COMMON'); x=p.get('exp'); c=repo('constants/pets.json'); off=c.get('pet_rarity_offset',{}).get(tier); custom=c.get('custom_pet_leveling',{}).get(typ,{})
    steps=c.get('pet_levels',[]); cap=custom.get('max_level',100)
    if off is not None:
        steps=steps[off:off+99]
        if custom.get('type')==1: steps+=custom.get('pet_levels',[])
        elif custom: steps=[] # unknown custom scheme: do not guess
    else: steps=[]
    n=level(x,steps,cap,1); label=title(typ); r=stat(label,x,n); r['level']=n; r['rarity']=tier; r['item']='player_head'; r['tooltip']=[label, tier, r['value']]
    for key,label in [('heldItem','Held item'),('skin','Skin'),('candyUsed','Candy used')]:
        if p.get(key): r['tooltip'].append(label+': '+title(p[key]))
    if p.get('active'): r['tooltip'].append('Active pet')
    rank=['COMMON','UNCOMMON','RARE','EPIC','LEGENDARY','MYTHIC'].index(tier) if tier in ['COMMON','UNCOMMON','RARE','EPIC','LEGENDARY','MYTHIC'] else 4
    if re.fullmatch('[A-Z0-9_]+',typ):
        skin=p.get('skin'); d=repo('items/'+skin+'.json') if isinstance(skin,str) and re.fullmatch('[A-Z0-9_]+',skin) else {}
        if not d: d=repo('items/'+typ+'%3B'+str(rank)+'.json')
        match=re.search(r'Value:"([A-Za-z0-9+/=]+)"',d.get('nbttag',''))
        if match:
            r['texture']=match[1]
            sig=re.search(r'Signature:"([A-Za-z0-9+/=]+)"',d.get('nbttag',''))
            if sig: r['signature']=sig[1]
    return r

def pets(ps):
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool: return sorted(pool.map(pet,[p for p in ps if isinstance(p,dict)]),key=lambda r:(rarity_rank(r),r.get('level') or 0),reverse=True)

# Bounded reader for legacy Java NBT inventories returned by Hypixel.
class NBT:
    def __init__(self,b): self.f=io.BytesIO(b)
    def read(self,n):
        if n<0 or n>8000000: raise ValueError('NBT size')
        b=self.f.read(n)
        if len(b)!=n: raise EOFError()
        return b
    def num(self,f): return struct.unpack('>'+f,self.read(struct.calcsize(f)))[0]
    def text(self): return self.read(self.num('H')).decode('utf-8','replace')
    def payload(self,t,depth=0):
        if depth>64: raise ValueError('NBT depth')
        if t in (1,2,3,4,5,6): return self.num({1:'b',2:'h',3:'i',4:'q',5:'f',6:'d'}[t])
        if t==8: return self.text()
        if t==10:
            d={}
            while (k:=self.num('B')): 
                name=self.text(); d[name]=self.payload(k,depth+1)
            return d
        if t==9:
            k,n=self.num('B'),self.num('i')
            if n<0 or n>100000: raise ValueError('NBT list')
            return [self.payload(k,depth+1) for _ in range(n)]
        if t in (7,11,12):
            n=self.num('i'); return self.read(n*{7:1,11:4,12:8}[t]).hex()
        raise ValueError('NBT tag')
    def root(self):
        t=self.num('B'); self.text(); return self.payload(t)
def unpack(blob):
    if not isinstance(blob,dict) or not blob.get('data'): return []
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(blob['data']))) as z: data=z.read(8000001)
    if len(data)>8000000: raise ValueError('inventory too large')
    return NBT(data).root().get('i',[])
LEGACY={298:'leather_helmet',299:'leather_chestplate',300:'leather_leggings',301:'leather_boots',302:'chainmail_helmet',303:'chainmail_chestplate',304:'chainmail_leggings',305:'chainmail_boots',306:'iron_helmet',307:'iron_chestplate',308:'iron_leggings',309:'iron_boots',310:'diamond_helmet',311:'diamond_chestplate',312:'diamond_leggings',313:'diamond_boots',314:'golden_helmet',315:'golden_chestplate',316:'golden_leggings',317:'golden_boots',397:'player_head',276:'diamond_sword',267:'iron_sword',268:'wooden_sword',272:'stone_sword',283:'golden_sword',261:'bow',346:'fishing_rod',278:'diamond_pickaxe',279:'diamond_axe',277:'diamond_shovel',359:'shears',369:'blaze_rod',280:'stick',340:'book',339:'paper',399:'nether_star',388:'emerald',264:'diamond',345:'compass',287:'string',417:'iron_horse_armor',418:'golden_horse_armor',419:'diamond_horse_armor'}
LEGACY.update({1:'stone',2:'grass_block',3:'dirt',4:'cobblestone',5:'oak_planks',6:'oak_sapling',17:'oak_log',18:'oak_leaves',20:'glass',35:'white_wool',38:'poppy',39:'brown_mushroom',40:'red_mushroom',46:'tnt',49:'obsidian',50:'torch',54:'chest',57:'diamond_block',58:'crafting_table',65:'ladder',79:'ice',80:'snow_block',81:'cactus',85:'oak_fence',86:'pumpkin',89:'glowstone',95:'white_stained_glass',98:'stone_bricks',103:'melon',106:'vine',116:'enchanting_table',120:'end_portal_frame',121:'end_stone',122:'dragon_egg',130:'ender_chest',133:'emerald_block',145:'anvil',152:'redstone_block',155:'quartz_block',159:'white_terracotta',160:'white_stained_glass_pane',173:'coal_block',174:'packed_ice',175:'sunflower',256:'iron_shovel',257:'iron_pickaxe',258:'iron_axe',259:'flint_and_steel',260:'apple',262:'arrow',263:'coal',265:'iron_ingot',266:'gold_ingot',269:'wooden_shovel',270:'wooden_pickaxe',271:'wooden_axe',273:'stone_shovel',274:'stone_pickaxe',275:'stone_axe',281:'bowl',282:'mushroom_stew',284:'golden_shovel',285:'golden_pickaxe',286:'golden_axe',288:'feather',289:'gunpowder',290:'wooden_hoe',291:'stone_hoe',292:'iron_hoe',293:'diamond_hoe',294:'golden_hoe',295:'wheat_seeds',296:'wheat',297:'bread',318:'flint',319:'porkchop',320:'cooked_porkchop',321:'painting',322:'golden_apple',323:'oak_sign',325:'bucket',326:'water_bucket',327:'lava_bucket',329:'saddle',331:'redstone',332:'snowball',334:'leather',336:'brick',337:'clay_ball',338:'sugar_cane',341:'slime_ball',344:'egg',347:'clock',348:'glowstone_dust',349:'cod',350:'cooked_cod',351:'ink_sac',352:'bone',353:'sugar',354:'cake',356:'repeater',357:'cookie',358:'filled_map',360:'melon_slice',361:'pumpkin_seeds',362:'melon_seeds',363:'beef',364:'cooked_beef',365:'chicken',366:'cooked_chicken',367:'rotten_flesh',368:'ender_pearl',370:'ghast_tear',371:'gold_nugget',372:'nether_wart',373:'potion',374:'glass_bottle',375:'spider_eye',376:'fermented_spider_eye',377:'blaze_powder',378:'magma_cream',379:'brewing_stand',380:'cauldron',381:'ender_eye',382:'glistering_melon_slice',383:'pig_spawn_egg',384:'experience_bottle',385:'fire_charge',386:'writable_book',387:'written_book',389:'item_frame',390:'flower_pot',391:'carrot',392:'potato',393:'baked_potato',394:'poisonous_potato',395:'map',396:'golden_carrot',398:'carrot_on_a_stick',400:'pumpkin_pie',401:'firework_rocket',402:'firework_star',403:'enchanted_book',404:'comparator',405:'nether_brick',406:'quartz',409:'prismarine_shard',410:'prismarine_crystals',411:'rabbit',412:'cooked_rabbit',413:'rabbit_stew',414:'rabbit_foot',415:'rabbit_hide',416:'armor_stand',420:'lead',421:'name_tag',425:'white_banner',427:'spruce_door',431:'dark_oak_door'})
def plain(s): return re.sub('§.','',str(s))
def flatten(d,prefix=''):
    for k,v in d.items():
        if k in ('uuid','timestamp','id','uniqueId','originTag','spawnedFor','bossId'): continue
        label=(prefix+' '+title(k)).strip()
        if isinstance(v,dict): yield from flatten(v,label)
        elif v not in (None,False,0,'',[]): yield label+': '+(json.dumps(v,ensure_ascii=False) if isinstance(v,list) else str(v))
RARITIES=['COMMON','UNCOMMON','RARE','EPIC','LEGENDARY','MYTHIC','DIVINE','SPECIAL','VERY SPECIAL','SUPREME','ULTIMATE']
def rarity_rank(r):
    try: return RARITIES.index(r.get('rarity'))
    except ValueError: return -1

@functools.lru_cache(maxsize=1)
def official_items():
    f=CACHE/'hypixel_items.json'
    try:
        if f.exists() and time.time()-f.stat().st_mtime<86400: data=json.loads(f.read_text('utf-8'))
        else:
            with urllib.request.urlopen('https://api.hypixel.net/v2/resources/skyblock/items',timeout=10) as response: data=json.load(response)
            CACHE.mkdir(exist_ok=True); f.write_text(json.dumps(data),'utf-8')
    except Exception:
        try: data=json.loads(f.read_text('utf-8'))
        except Exception: return {}
    return {i['id']:i for i in data.get('items',[]) if isinstance(i,dict) and 'id' in i}

def texture_value(value):
    if isinstance(value,dict):
        for key in ('value','Value','texture','skin','textures','properties','Properties','profile','SkullOwner'):
            if key in value:
                t=texture_value(value[key])
                if t:return t
    elif isinstance(value,list):
        for entry in value:
            t=texture_value(entry)
            if t:return t
    elif isinstance(value,str):
        if re.fullmatch(r'(?:https?://textures\.minecraft\.net/texture/)?[a-fA-F0-9]{32,128}',value):
            url='https://textures.minecraft.net/texture/'+value.rsplit('/',1)[-1]
            return base64.b64encode(json.dumps({'textures':{'SKIN':{'url':url}}}).encode()).decode()
        try:
            d=json.loads(base64.b64decode(value+'===')); url=d['textures']['SKIN']['url']
            if re.fullmatch(r'https?://textures\.minecraft\.net/texture/[a-fA-F0-9]+',url):return value
        except Exception: pass
    return None

def model_id(value):
    if isinstance(value,dict):
        value=value.get('id') or value.get('model') or value.get('value')
    if not isinstance(value,str):return None
    value=value.strip().lower()
    if ':' not in value:value='minecraft:'+value
    return value if re.fullmatch(r'[a-z0-9_.-]+:[a-z0-9_./-]+',value) else None

def model_data(value):
    if isinstance(value,(int,float)):return {'floats':[float(value)]}
    if not isinstance(value,dict):return None
    out={}
    for key in ('floats','flags','strings','colors'):
        vals=value.get(key)
        if isinstance(vals,list):out[key]=vals
    return out or None

def item_row(item,section):
    if not isinstance(item,dict) or not item.get('id'): return None
    tag=item.get('tag') or {}; modern=item.get('components') or {}; extra=tag.get('ExtraAttributes') or modern.get('minecraft:custom_data') or {}; extra=extra.get('ExtraAttributes',extra); display=tag.get('display') or {}; label=display.get('Name') or title(extra.get('id',item['id'])); lore=display.get('Lore') or []
    iid=item['id']; icon=LEGACY.get(iid,'barrier') if isinstance(iid,int) else iid.removeprefix('minecraft:'); icon='player_head' if icon=='skull' else icon
    r={'label':plain(label),'value':section,'item':icon,'tooltip':[label]+lore}
    for line in reversed(lore):
        match=re.search(r'\b(VERY SPECIAL|SPECIAL|DIVINE|MYTHIC|LEGENDARY|EPIC|RARE|UNCOMMON|COMMON)\b',plain(line))
        if match: r['rarity']=match[1]; break
    tex=((tag.get('SkullOwner') or {}).get('Properties') or {}).get('textures') or []
    if isinstance(tex,list) and tex and isinstance(tex[0],dict) and tex[0].get('Value'):
        r['texture']=tex[0]['Value']
        if tex[0].get('Signature'): r['signature']=tex[0]['Signature']
    # Newer inventory encodings and repository fallback for missing custom heads.
    modern=item.get('components') or {}; profile=modern.get('minecraft:profile') or {}
    props=profile.get('properties') or [] if isinstance(profile,dict) else []
    if isinstance(props,list):
        for prop in props:
            if isinstance(prop,dict) and prop.get('name')=='textures' and prop.get('value'):
                r['texture']=prop['value']; r['item']='player_head'
    sbid=extra.get('id')
    definition=official_items().get(sbid,{}) if isinstance(sbid,str) else {}
    # Prefer the exact stack model; the official catalog fills legacy API snapshots.
    model=next((v for raw in (modern.get('minecraft:item_model'),modern.get('item_model'),tag.get('item_model'),tag.get('ItemModel'),extra.get('item_model'),definition.get('item_model'),definition.get('model_override'),definition.get('model')) if (v:=model_id(raw))),None)
    if isinstance(sbid,str):r['skyblock_id']=sbid
    r['base_item']=icon
    if model:r['item_model']=model
    cmd=model_data(modern.get('minecraft:custom_model_data',tag.get('CustomModelData',definition.get('custom_model_data'))))
    if cmd:r['custom_model_data']=cmd
    # Keep original material for model predicates; legacy texture remains a fallback.

    if not r.get('texture') and (icon in ('player_head','paper','barrier','skull','head') or icon.startswith('leather_')) and isinstance(sbid,str) and re.fullmatch(r'[A-Za-z0-9_:;.-]+',sbid):
        d=repo('items/'+urllib.parse.quote(sbid,safe='')+'.json'); match=re.search(r'[Vv]alue[\"\']?\s*:\s*[\"\']([A-Za-z0-9+/=]+)[\"\']',d.get('nbttag',''))
        if match:
            r['texture']=match[1];r['item']='player_head'
            sig=re.search(r'Signature:\s*"([A-Za-z0-9+/=]+)"',d.get('nbttag',''))
            if sig:r['signature']=sig[1]
        elif d.get('itemid'):
            candidate=d['itemid'].removeprefix('minecraft:');r['item']='player_head' if candidate=='skull' else candidate
    if not r.get('texture'):
        t=texture_value(profile) or texture_value(tag.get('SkullOwner'))
        if t:r['texture']=t
    if not r.get('texture') and isinstance(sbid,str) and r['item'] in ('paper','barrier','player_head','skull','head'):
        definition=official_items().get(sbid,{})
        t=texture_value(definition.get('skin')) or texture_value(definition.get('texture'))
        if t:r['texture']=t
        else:
            material=definition.get('material','').lower().removeprefix('minecraft:')
            if material and material not in ('paper','skull_item','skull','player_head','head'):r['item']=material
    if r.get('texture'): r['item']='player_head' 
    color=modern.get('minecraft:dyed_color',display.get('color'))
    if isinstance(color,dict): color=color.get('rgb')
    if not isinstance(color,int):
        raw=extra.get('color')
        if isinstance(raw,str) and re.fullmatch(r'\d{1,3}:\d{1,3}:\d{1,3}',raw):
            rgb=list(map(int,raw.split(':')))
            if all(0<=v<=255 for v in rgb): color=(rgb[0]<<16)|(rgb[1]<<8)|rgb[2]
    if isinstance(color,int):r['dye_color']=color & 0xffffff
    r['count']=item.get('Count',item.get('count',1))
    if r['count']>1: r['tooltip'].append('Stack count: '+str(r['count']))
    return r

def inventory_rows(blob,section):
    try:
        items=unpack(blob)
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool: return [r for r in pool.map(lambda item:item_row(item,section),items) if r is not None]
    except Exception as e:
        print('Inventory decode:',type(e).__name__,flush=True); return []

def slots_rows(blob,section):
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool: return [r or {'kind':'empty'} for r in pool.map(lambda item:item_row(item,section),unpack(blob))]
    except Exception: return []
def heading(label): return {'label':label,'kind':'heading'}
def container(label,icon,contents):
    if icon in ('chest','ender_chest') and contents:
        capacity=45 if icon=='ender_chest' else ((len(contents)+8)//9)*9
        contents=list(contents)+[{'kind':'empty'} for _ in range(max(0,capacity-len(contents)))]
    return {'label':label,'item':icon,'kind':'container','contents':contents,'tooltip':[label,f'{sum(r.get("kind")!="empty" for r in contents)} items','Click to inspect']}
def wardrobe_container(label,items):
    result=container(label,'leather_chestplate',items)
    result['wardrobe']=True
    helmet=next((r for r in items if re.search(r'\b(HELMET|HAT|MASK|CROWN|HEAD|BONNET)\b',plain(r.get('label','')).upper()) or r.get('item','').endswith('_helmet') or any(re.search(r'\bHELMET\b',plain(l)) for l in r.get('tooltip',[]) if isinstance(l,str))),None)
    if helmet:
        for key in ('item','base_item','skyblock_id','item_model','custom_model_data','texture','signature','dye_color','rarity'):
            if key in helmet: result[key]=helmet[key]
    return result

def gear(m):
    inv=m.get('inventory') or {}; result=[]
    result.append(heading('Inventory'))
    current=slots_rows(inv.get('inv_contents') or m.get('inv_contents'),'Inventory')
    if len(current)>=36: current=current[9:36]+current[:9]+current[36:]
    result.extend(current)
    for key,section in [('inv_armor','Active Armor'),('equipment_contents','Active Equipment')]:
        result.append(heading(section)); slots=slots_rows(inv.get(key) or m.get(key),section)
        result.extend((slots+[{'kind':'empty'} for _ in range(4)])[:4])
    result.append(heading('Loadouts'))
    load=m.get('loadout') or {}; saved=load.get('loadouts') or {}; armor=load.get('armor') or {}; equipment=load.get('equipment') or {}
    def set_rows(d,keys,section):
        return [dict(r,wardrobe_section=section,wardrobe_slot=i) for i,key in enumerate(keys) for r in inventory_rows(d.get(key),'Wardrobe')]
    for k,v in saved.items():
        if not isinstance(v,dict): continue
        items=set_rows(armor.get(str(v.get('armor_set_id'))) or {},['HELMET','CHESTPLATE','LEGGINGS','BOOTS'],'Armor')+set_rows(equipment.get(str(v.get('equipment_set_id'))) or {},['EQUIPMENT_SLOT_1','EQUIPMENT_SLOT_2','EQUIPMENT_SLOT_3','EQUIPMENT_SLOT_4'],'Equipment')
        if items: result.append(wardrobe_container(v.get('name') or 'Wardrobe slot '+k,items))
    if not any(r.get('kind')=='container' for r in result):
        try: slots=unpack(inv.get('wardrobe_contents') or m.get('wardrobe_contents'))
        except Exception: slots=[]
        for page in range(0,len(slots),36):
            for col in range(9):
                items=[dict(r,wardrobe_section='Armor',wardrobe_slot=i) for i in range(4) if page+i*9+col<len(slots) and (r:=item_row(slots[page+i*9+col],'Wardrobe'))]
                if items: result.append(wardrobe_container('Wardrobe slot '+str(page//36*9+col+1),items))
    # Independent saved sets, including sets not referenced by a loadout.
    groups=[]
    for label,sets,keys,section in [('Saved Armor',armor,['HELMET','CHESTPLATE','LEGGINGS','BOOTS'],'Armor'),('Saved Equipment',equipment,['EQUIPMENT_SLOT_1','EQUIPMENT_SLOT_2','EQUIPMENT_SLOT_3','EQUIPMENT_SLOT_4'],'Equipment')]:
        entries=[]
        for k,v in sets.items():
            if not isinstance(v,dict):continue
            items=set_rows(v,keys,section)
            if items:entries.append(wardrobe_container(v.get('name') or section+' set '+k,items))
        if section=='Armor' and not entries:
            for r in result:
                if r.get('wardrobe'):
                    items=[i for i in r['contents'] if i.get('wardrobe_section')=='Armor']
                    if items:entries.append(wardrobe_container(r['label'],items))
        group=container(label,'leather_chestplate' if section=='Armor' else 'armor_stand',entries)
        group['set_browser']=True;groups.append(group)
    result.append(heading('Storage'))
    blob=inv.get('ender_chest_contents') or inv.get('ender_chest') or m.get('ender_chest_contents')
    if blob:
        ec=slots_rows(blob,'Ender Chest')
        for i in range(0,len(ec),45): result.append(container('Ender Chest' if len(ec)<=45 else 'Ender Chest '+str(i//45+1),'ender_chest',ec[i:i+45]))
    packs=inv.get('backpack_contents') or m.get('backpack_contents') or {}
    for k,blob in sorted(packs.items(),key=lambda kv:int(kv[0]) if kv[0].isdigit() else 999):
        label='Backpack '+str(int(k)+1 if k.isdigit() else k)
        r=container(label,'chest',slots_rows(blob,label))
        icons=inv.get('backpack_icons') or m.get('backpack_icons') or {}
        actual=inventory_rows(icons.get(k),label) if isinstance(icons,dict) and icons.get(k) else []
        if actual:
            for field in ('item','base_item','skyblock_id','item_model','custom_model_data','texture','signature','dye_color','rarity'):
                if field in actual[0]:r[field]=actual[0][field]
        result.append(r)
    result.append(heading('Saved Sets'));result.extend(groups)
    return result

def accessories(m):
    inv=m.get('inventory') or {}; bags=inv.get('bag_contents') or {}
    blob=bags.get('talisman_bag') or inv.get('talisman_bag') or m.get('talisman_bag')
    return sorted(inventory_rows(blob,'Accessory bag'),key=rarity_rank,reverse=True)
