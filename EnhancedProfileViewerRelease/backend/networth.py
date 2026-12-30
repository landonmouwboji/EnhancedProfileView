"""SkyHelperAPI adapter, or local SkyHelper calculator (no Hypixel key passed)."""
import json, math, os, shutil, subprocess, urllib.request
from pathlib import Path
from urllib.parse import urlsplit

def calculate(member, bank, museum=None):
    if not member: return None
    payload={'profileData':member,'bankBalance':bank,'onlyNetworth':True}
    try:
        endpoint=os.getenv('EPV_SKYHELPER_URL','').strip()
        if endpoint:
            u=urlsplit(endpoint)
            if u.scheme!='https' and not (u.scheme=='http' and u.hostname in ('localhost','127.0.0.1','::1')): raise ValueError('Use HTTPS or loopback HTTP')
            token=os.getenv('EPV_SKYHELPER_TOKEN','')
            req=urllib.request.Request(endpoint.rstrip('/')+'/v2/networth',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Authorization':token})
            with urllib.request.urlopen(req,timeout=8) as response: result=json.load(response).get('data')
        else:
            root=Path(__file__).resolve().parent
            if not (root/'node_modules'/'skyhelper-networth').exists() or not shutil.which('node'): return None
            payload['museumData']=museum
            proc=subprocess.run(['node',str(root/'networth.mjs')],input=json.dumps(payload),text=True,encoding='utf-8',capture_output=True,timeout=15,check=True,env={k:v for k,v in os.environ.items() if k not in ('HYPIXEL_API_KEY','EPV_SKYHELPER_TOKEN')})
            result=json.loads(proc.stdout)
        if not isinstance(result,dict): return None
        value=result.get('networth')
        if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0:
            partial=bool(result.get('noInventory')) or bank is None or museum is None
            return f'{value:,.0f}'+(' (partial)' if partial else '')
    except Exception as exc:
        print('Networth unavailable:',type(exc).__name__,flush=True)
    return None
