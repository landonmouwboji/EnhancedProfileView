"""Development reference service. Deploy only after Hypixel application approval."""
import os, json, time, re, threading, urllib.request, urllib.error, concurrent.futures, functools
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from collections import OrderedDict
import details, networth
KEY=os.environ.get('HYPIXEL_API_KEY','')
DEMO=os.environ.get('EPV_DEMO')=='1'
CACHE=OrderedDict(); RAW=OrderedDict(); LOCK=threading.Lock(); LAST=0

def get(url,key=None):
    req=urllib.request.Request(url,headers={'User-Agent':'EnhancedProfileView/0.1','Accept':'application/json',**({'API-Key':key} if key else {})})
    with urllib.request.urlopen(req,timeout=10) as r: return json.load(r)
def at(o,*keys):
    for k in keys:
        if not isinstance(o,dict): return None
        o=o.get(k)
    return o

def row(label,value):
    return {'label':label,'value':'Unavailable' if value is None else (f'{value:,.0f}' if isinstance(value,(int,float)) else str(value))}
def rows(o): return [row(k.replace('_',' ').title(),v) for k,v in o.items() if isinstance(v,(int,float,str))] if isinstance(o,dict) else []
def duration(v,known=True):
    if not isinstance(v,(int,float)) or v<=0: return 'No record' if known else 'Unavailable'
    sec=int(v)//1000
    return f'{sec//60}:{sec%60:02d}.{int(v)%1000:03d}'
FLOORS=['Entrance / Watcher','Bonzo','Scarf','The Professor','Thorn','Livid','Sadan','Necron']
FLOOR_ICONS=['ender_eye','red_wool','book','prismarine_shard','ghast_tear','iron_sword','golden_helmet','wither_skeleton_skull']
SLAYER_ICONS={'zombie':'rotten_flesh','spider':'spider_eye','wolf':'bone','enderman':'ender_pearl','blaze':'blaze_rod','vampire':'redstone'}
def boss_texture(n,master):
    if n==0:return {}
    boss=FLOORS[n].replace('The ','').upper()
    item=('DIAMOND_' if master else 'GOLD_')+boss+'_HEAD'
    data=details.repo('items/'+item+'.json'); match=re.search(r'Value:"([A-Za-z0-9+/=]+)"',data.get('nbttag',''))
    return {'texture':match[1]} if match else {}
def dungeon_rows(m):
    d=at(m,'dungeons','dungeon_types') or {}; dg=d.get('catacombs') or {}; steps=details.repo('constants/leveling.json').get('catacombs',[])
    result=[details.stat('Catacombs',dg.get('experience'),details.level(dg.get('experience'),steps,50))]
    result.extend(details.stat(k.title(),v.get('experience'),details.level(v.get('experience'),steps,50)) for k,v in (at(m,'dungeons','player_classes') or {}).items() if isinstance(v,dict))
    classes=at(m,'dungeons','player_classes') or {}
    levels=[details.level(at(classes,k,'experience'),steps,50) for k in ('archer','berserk','tank','healer','mage')]
    result.append(row('Class Average',f'{sum(levels)/5:.2f}' if all(v is not None for v in levels) else None))
    for key,label,start in [('catacombs','Normal Catacombs',1),('master_catacombs','Master Mode',1)]:
        f=d.get(key) or {}; result.append(details.heading(label))
        for n in range(start,8):
            k=str(n); name='Entrance Floor' if n==0 else ('M' if key=='master_catacombs' else 'F')+k+' / '+FLOORS[n]
            result.append({'label':name,'item':FLOOR_ICONS[n],'short':'E' if n==0 else ('M' if key=='master_catacombs' else 'F')+k,**boss_texture(n,key=='master_catacombs'),'tooltip':[name,'Completions: '+row('',at(f,'tier_completions',k) or 0 if isinstance(m.get('dungeons'),dict) else None)['value'],'Personal best: '+duration(at(f,'fastest_time',k),isinstance(m.get('dungeons'),dict)),'S best: '+duration(at(f,'fastest_time_s',k),isinstance(m.get('dungeons'),dict)),'S+ best: '+duration(at(f,'fastest_time_s_plus',k),isinstance(m.get('dungeons'),dict))]})
    return result

def identity(uuid,username):
    def optional(url,key=None):
        try: return get(url,key)
        except Exception: return {}
    p=optional('https://api.hypixel.net/v2/player?uuid='+uuid,KEY).get('player') or {}
    g=optional('https://api.hypixel.net/v2/guild?player='+uuid,KEY).get('guild') or {}
    skin=optional('https://sessionserver.mojang.com/session/minecraft/profile/'+uuid+'?unsigned=false')
    rank=p.get('rank'); rank=rank if rank and rank!='NORMAL' else p.get('monthlyPackageRank') if p.get('monthlyPackageRank')=='SUPERSTAR' else p.get('newPackageRank') or p.get('packageRank') or 'NONE'
    rank={'SUPERSTAR':'MVP++','MVP_PLUS':'MVP+','VIP_PLUS':'VIP+','NONE':'','NORMAL':''}.get(rank,rank)
    r={'label':p.get('displayname') or skin.get('name') or username,'rank':rank,'plus_color':p.get('rankPlusColor','RED'),'monthly_color':p.get('monthlyRankColor','GOLD'),'guild':g.get('name','Unavailable'),'guild_members':len(g['members']) if isinstance(g.get('members'),list) else None,'guild_capacity':125,'item':'player_head'}
    for prop in skin.get('properties',[]):
        if prop.get('name')=='textures': r['texture']=prop.get('value','');r['signature']=prop.get('signature','')
    return r

def whisper_balance(m,kind):
    aliases={kind+'_whispers',kind+'s_whispers','whispers_'+kind,kind+'_whisper',kind+'s_whisper'}
    def scan(obj,depth=0):
        if not isinstance(obj,dict) or depth>6:return None
        for k,v in obj.items():
            if k.lower() in aliases:
                if isinstance(v,(int,float)) and not isinstance(v,bool):return v
                if isinstance(v,dict):
                    for field in ('available','balance','amount','current'):
                        if isinstance(v.get(field),(int,float)):return v[field]
        for k,v in obj.items():
            if k.lower() in ('spent','total','lifetime','experience','inventory','pets_data'):continue
            found=scan(v,depth+1)
            if found is not None:return found
        return None
    return scan(m)

def skill_average(rows):
    core={'Mining','Foraging','Farming','Combat','Enchanting','Taming','Fishing','Alchemy','Carpentry','Hunting'}
    levels={r['label']:r.get('computed_level') for r in rows if r['label'] in core}
    return f'{sum(levels.values())/len(core):.2f}' if core==levels.keys() and all(v is not None for v in levels.values()) else None

def skill_details(m,garden=None):
    out=details.skills(at(m,'player_data','experience'),m)
    tree=at(m,'skill_tree','experience') or {}; mining=m.get('mining_core') or {}; forest=m.get('foraging_core') or {}
    def first(*xs): return next((x for x in xs if isinstance(x,(int,float))),None)
    def tier(x,thresholds): return sum(x>=t for t in thresholds) if isinstance(x,(int,float)) else None
    hotm=first(tree.get('mining'),tree.get('MINING'),tree.get('mountain'),tree.get('MOUNTAIN'),mining.get('experience'))
    hotf=first(tree.get('foraging'),tree.get('FORAGING'),tree.get('forest'),tree.get('FOREST'),forest.get('experience'))
    gardenxp=first(at(garden,'garden_experience'),at(garden,'experience'),at(m,'garden_player_data','garden_experience'))
    extras={'Mining':[row('Heart of the Mountain',tier(hotm,[0,3000,12000,37000,97000,197000,347000,557000,847000,1247000]))]+[row(k.title()+' powder',mining.get('powder_'+k,0) if isinstance(m.get('mining_core'),dict) or isinstance(m.get('player_data'),dict) else None) for k in ('mithril','gemstone','glacite')], 'Foraging':[row('Heart of the Forest',tier(hotf,[0,3000,12000,37000,97000,197000,347000,547000]))], 'Farming':[row('Garden level',tier(gardenxp,[0,70,140,280,520,1120,2620,4620,7120,10120,20120,30120,40120,50120,60120]))]}
    for r in out:
        if r['label'] in extras:r['extra']=extras[r['label']]
    return out

def slayer_rows(sl):
    out=[]
    for k,v in sorted(sl.items(),key=lambda pair: list(SLAYER_ICONS).index(pair[0]) if pair[0] in SLAYER_ICONS else len(SLAYER_ICONS)):
        if not isinstance(v,dict): continue
        steps=details.repo('constants/leveling.json').get('slayer_xp',{}).get(k,[])
        xp=v.get('xp',0); n=sum(xp>=t for t in steps) if isinstance(xp,(int,float)) and steps else None
        r=details.stat(k.title(),xp,n); r.update(item=SLAYER_ICONS.get(k,'iron_sword'),level=n)
        r['tooltip']=[r['label'],r['value']]
        tiers={int(match[1])+1:value for key,value in v.items() if (match:=re.fullmatch(r'boss_kills_tier_(\d+)',key)) and isinstance(value,(int,float))}
        for tier in range(1,max(5 if k in ('zombie','vampire') else 4,max(tiers,default=0))+1):
            r['tooltip'].append(f'Tier {tier}: '+(f'{tiers[tier]:,}' if tier in tiers else '0'))
        out.append(r)
    return out

MINION_THRESHOLDS=[5,15,30,50,75,100,125,150,175,200,225,250,275,300,350,400,450,500,550,600,650,700]
@functools.lru_cache(maxsize=1)
def collection_catalog():
    try:
        data=get('https://api.hypixel.net/v2/resources/skyblock/collections')
        return {key:max(t['amountRequired'] for t in item['tiers']) for cat in data['collections'].values() for key,item in cat['items'].items() if item.get('tiers')}
    except Exception:return {}
def progression(p,m,catalog=None,items=None):
    members=list((p.get('members') or {}).values()); crafted=set(); known=bool(members)
    for member in members:
        values=at(member,'player_data','crafted_generators')
        if isinstance(values,list):crafted.update(v for v in values if isinstance(v,str))
        else:known=False
    count=len(crafted) if known else None
    maximum=None
    if items:
        generators={k for k in items if re.fullmatch(r'[A-Z0-9_]+_GENERATOR_(?:[1-9]|1[0-2])',k)}
        if len(generators)>=700:maximum=len(generators)
    states=at(p,'community_upgrades','upgrade_states'); bonus=None
    if isinstance(states,list):bonus=max((v.get('tier',0) for v in states if isinstance(v,dict) and v.get('upgrade')=='minion_slots' and isinstance(v.get('tier'),int)),default=0)
    slots=5+sum(count>=t for t in MINION_THRESHOLDS)+bonus if count is not None and bonus is not None else None
    unique=f'{count:,} / {maximum:,} ({count/maximum:.1%})' if count is not None and maximum else (f'{count:,} / Unavailable' if count is not None else 'Unavailable')
    coll=m.get('collection'); maxed=None
    if catalog and isinstance(coll,dict):maxed=f'{sum(isinstance(coll.get(k), (int,float)) and coll[k]>=v for k,v in catalog.items())} / {len(catalog)}'
    isle=m.get('nether_island_player_data') or m.get('crimson_isle') or {}; best=m.get('bestiary') or {}
    # Claimed milestone is a lower bound, not an exact earned milestone.
    bestlevel=best.get('level'); claimed=best.get('last_claimed_milestone')
    if bestlevel is None and isinstance(claimed,(int,float)):bestlevel=f'{claimed:,} (claimed)'
    return {'progression':[row('Faction',isle.get('selected_faction')),row('Mage Rep',isle.get('mages_reputation',isle.get('mage_reputation'))),row('Barbarian Rep',isle.get('barbarians_reputation',isle.get('barbarian_reputation')))]}
def fishing_stats(m):
    return [row('Sea Creatures Killed',(m.get('player_stats') or {}).get('sea_creature_kills',0) if isinstance(m.get('player_stats'),dict) else None),row('Trophy Fish Fished',(m.get('trophy_fish') or {}).get('total_caught',0) if isinstance(m.get('trophy_fish'),dict) else None)]

def transform(p,uuid,garden=None,worth=None,summary=False,catalog=None,items=None):
    m=at(p,'members',uuid) or {}; xp=at(m,'player_data','experience'); sl=at(m,'slayer','slayer_bosses') or {}; dg=at(m,'dungeons','dungeon_types','catacombs') or {}; pets=at(m,'pets_data','pets') or []
    level=at(m,'leveling','experience'); level=int(level//100) if isinstance(level,(int,float)) else None
    return {'name':p.get('cute_name','Unknown'),'selected':p.get('selected',False),'sb_xp':at(m,'leveling','experience'),
      'overview':[row('SkyBlock level',level),row('Networth',worth),row('Purse',at(m,'currencies','coin_purse')),row('Bank',at(p,'banking','balance')),row('Game mode',p.get('game_mode','Normal')),row('Magical power',at(m,'accessory_bag_storage','highest_magical_power'))],
      'profile_id':p.get('profile_id',''), **progression(p,m,catalog,items),'fishing':fishing_stats(m), 'skill_average':skill_average(details.skills(xp,m)), 'skills':skill_details(m,garden),'gear':[] if summary else details.gear(m), 'pets':[] if summary else details.pets(pets),
      'dungeons':[] if summary else dungeon_rows(m),
      'slayer':slayer_rows(sl),
      'accessories':[row('Magical Power',at(m,'accessory_bag_storage','highest_magical_power')),details.heading('Accessory bag')]+([] if summary else details.accessories(m))}

def demo():
    return {'profiles':[{'name':'DEMO / fictional','overview':[row('SkyBlock level',120),row('Networth','1,234,567,890 (demo)'),row('Purse',12345678),row('Bank',50000000)],'skills':[row('Combat XP',1234567),row('Mining XP',7654321)],'pets':[{'label':'Sheep','value':'Level 50 | 1,000,000 XP (demo)','rarity':'LEGENDARY','item':'player_head','tooltip':['Demo Sheep','Legendary','Held item: Textbook','Fictional example']}],'gear':[{'label':'Demo helmet','value':'Armor','rarity':'LEGENDARY','item':'diamond_helmet','tooltip':['Demo helmet','Protection VI','Recombobulated','Fictional example']}],'dungeons':[row('Catacombs XP',500000)],'slayer':[row('Zombie XP',100000)],'accessories':[row('Magical Power',400)]}]}
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): super().log_message(*args)
    def reply(self,status,data):
        b=json.dumps(data).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        global LAST
        match=re.fullmatch(r'/profile/([A-Za-z0-9_]{1,16})(/summary)?',self.path)
        if not match: return self.reply(404,{'error':'Not found'})
        if DEMO: return self.reply(200,demo())
        if not KEY: return self.reply(503,{'error':'Service not configured'})
        name=match[1].lower(); summary=bool(match[2])
        # Share the raw profile snapshot between summary and detail requests.
        # Do not hold the global lock during slow inventory or price processing.
        try:
            with LOCK:
                now=time.monotonic()
                if name in CACHE and now-CACHE[name][0]<10800:
                    return self.reply(200,CACHE[name][1])
                if name in RAW and now-RAW[name][0]<10800:
                    _,uuid,raw=RAW[name]
                else:
                    if now-LAST<2:return self.reply(429,{'error':'Please retry later'})
                    LAST=now
                    uuid=get('https://api.mojang.com/users/profiles/minecraft/'+name)['id']
                    raw=get('https://api.hypixel.net/v2/skyblock/profiles?uuid='+uuid,KEY)
                    if not raw.get('success'):raise ValueError('Upstream rejected request')
                    RAW[name]=(now,uuid,raw)
                    while len(RAW)>32:RAW.popitem(last=False)
            if summary:
                p=[transform(x,uuid,summary=True) for x in raw.get('profiles') or []];p.sort(key=lambda x:not x['selected'])
                return self.reply(200,{'profiles':p,'identity':{'label':name},'uuid':uuid,'loading_details':True})
            catalog=collection_catalog();items=details.official_items()
            p=[]
            for x in raw.get('profiles') or []:
                garden=None; pid=x.get('profile_id','')
                if re.fullmatch('[a-fA-F0-9-]{32,36}',pid):
                    try: garden=get('https://api.hypixel.net/v2/skyblock/garden?profile='+pid,KEY).get('garden')
                    except Exception: pass
                museum=None
                if re.fullmatch('[a-fA-F0-9-]{32,36}',pid) and not os.getenv('EPV_SKYHELPER_URL') and (networth.Path(networth.__file__).parent/'node_modules'/'skyhelper-networth').exists():
                    try: museum=at(get('https://api.hypixel.net/v2/skyblock/museum?profile='+pid,KEY),'members',uuid)
                    except Exception: pass
                worth=networth.calculate(at(x,'members',uuid),at(x,'banking','balance'),museum)
                p.append(transform(x,uuid,garden,worth,catalog=catalog,items=items))
            p.sort(key=lambda x:not x['selected']);data={'profiles':p,'identity':identity(uuid,name),'uuid':uuid}
            with LOCK:
                CACHE[name]=(time.monotonic(),data);CACHE.move_to_end(name)
                while len(CACHE)>64:CACHE.popitem(last=False)
            return self.reply(200,data)
        except urllib.error.HTTPError as e:return self.reply(404 if e.code==404 else 429 if e.code==429 else 502,{'error':'Upstream lookup failed'})
        except Exception as e:
            print('Lookup failed:',type(e).__name__,flush=True);return self.reply(502,{'error':'Upstream lookup failed'})
if __name__=='__main__':
    print('EnhancedProfileView 0.7.7 listening on localhost:8787',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8787),Handler).serve_forever()
