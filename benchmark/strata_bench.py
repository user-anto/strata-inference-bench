#!/usr/bin/env python3
"""Serial, restart-isolated Strata benchmark runner (Python 3.10+, Linux/WSL2)."""
import argparse
import copy
import csv
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import random
import re
import signal
import socket
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

BASE = {'--max-context': '32768', '--pool-workers': '7', '--vram-reserve-mib': '768',
        '--spec': '6', '--draft-conf': '0.35', '--adapt-async': None}
SWEEPS = {'context': ('--max-context', ['16384','65536','131072']),
          'workers': ('--pool-workers', ['3','5','11','15','23']),
          'reserve': ('--vram-reserve-mib', ['256','512','1024']),
          'window': ('--spec', ['2','4','8']),
          'confidence': ('--draft-conf', ['0.20','0.50','0.65']),
          'swapping': ('--adapt-async', ['0','1'])}

def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def load(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def save(p, obj):
    p = Path(p); tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8'); tmp.replace(p)
def append(p, obj):
    with Path(p).open('a', encoding='utf-8') as f: f.write(json.dumps(obj, ensure_ascii=False)+'\n')
def digest(obj): return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
def filehash(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()
def cmd(args, cwd=None):
    try:
        r = subprocess.run(args, cwd=cwd, text=True, capture_output=True, timeout=10)
        return {'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    except (OSError, subprocess.TimeoutExpired) as e: return {'error':str(e)}
def opt(args, key, value):
    result=[]; i=0
    while i<len(args):
        if args[i]==key:
            if i+1>=len(args) or args[i+1].startswith('--'): raise ValueError(f'Missing value for {key}')
            i+=2
        elif args[i].startswith(key+'='): i+=1
        else: result.append(args[i]); i+=1
    if value is not None: result += [key,str(value)]
    return result

def get_opt(args,key):
    for i,s in enumerate(args):
        if s==key: return args[i+1]
        if s.startswith(key+'='): return s.split('=',1)[1]
    return None

def conditions(groups, occupied=False, only_baseline=False):
    out=[{'name':'baseline','group':'baseline','params':BASE.copy()}]
    if not only_baseline:
        for group,(key,vals) in SWEEPS.items():
            if group in groups:
                for val in vals:
                    p=BASE.copy(); p[key]=val
                    out.append({'name':f'{group}_{val}','group':group,'params':p})
        if occupied:
            for target in (8192,24576,57344,114688):
                p=BASE.copy(); p['--max-context']='131072'
                out.append({'name':f'occupied_{target}','group':'occupied','params':p,'target_prompt_tokens':target})
    return out

def plan(a):
    cases=conditions(a.groups, bool(a.corpus), a.only_baseline); runs=[]
    for rep in range(1,a.repeats+1):
        tail=cases[1:].copy(); random.Random(a.seed+rep).shuffle(tail)
        for case in [cases[0]]+tail: runs.append({**case,'repeat':rep,'id':f'r{rep:02d}_{case["name"]}'})
    return runs

def resolve_suite(path):
    path=Path(path).expanduser().resolve(); suite=load(path)
    for r in suite.get('requests',[]):
        if 'prompt_file' in r:
            r['prompt']=(path.parent/r.pop('prompt_file')).read_text(encoding='utf-8')
    return validate_suite(suite)

def validate_suite(s):
    if s.get('mode') not in ('independent','conversation'): raise ValueError('mode must be independent or conversation')
    reqs=s.get('requests',[])
    if len(reqs)!=5: raise ValueError('Exactly five requests required')
    names=set()
    for r in reqs:
        name=r.get('id','')
        if not re.fullmatch(r'[A-Za-z0-9_-]+',name) or name in names: raise ValueError('Request IDs must be unique safe names')
        names.add(name)
        if not isinstance(r.get('max_tokens'),int) or not 0<r['max_tokens']<=32768: raise ValueError(f'{name}: set positive max_tokens <=32768')
        if 'messages' in r:
            if s['mode']!='independent' or not r['messages'] or any(not isinstance(m.get('content'),str) or not m['content'].strip() or m.get('role') not in ('user','assistant','system') for m in r['messages']): raise ValueError(f'{name}: invalid fixed messages')
            if r['messages'][-1]['role']!='user': raise ValueError(f'{name}: last message must be user')
        elif not isinstance(r.get('prompt'),str) or not r['prompt'].strip(): raise ValueError(f'{name}: paste the prompt first')
    return s

class API:
    def __init__(self, port, key=None): self.base=f'http://127.0.0.1:{port}'; self.key=key
    def call(self, path, data=None, timeout=5):
        headers={'Accept':'application/json'}
        if self.key: headers['Authorization']='Bearer '+self.key
        if data is not None: headers['Content-Type']='application/json'
        req=urllib.request.Request(self.base+path, data=None if data is None else json.dumps(data).encode(), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r: return json.load(r)
        except urllib.error.HTTPError as e: raise RuntimeError(f'HTTP {e.code} {path}: {e.read().decode(errors="replace")[:3000]}') from e
    def safe(self,path):
        try: return self.call(path)
        except Exception as e: return {'_error':str(e)}

class Monitor:
    def __init__(self,api,d,interval):
        self.api=api; self.d=d; self.interval=interval; self.stop=threading.Event(); self.phase='startup'; self.thread=threading.Thread(target=self.loop,daemon=True)
    def loop(self):
        last_gpu=-1e9
        while not self.stop.is_set():
            t=time.monotonic(); phase=self.phase
            record={'at':now(),'phase':phase,'metrics':self.api.safe('/metrics')}
            # Linux/WSL host memory and swap; preserve original kernel fields.
            for name,path in [('meminfo','/proc/meminfo'),('vmstat','/proc/vmstat')]:
                try:
                    lines=Path(path).read_text().splitlines()
                    if name=='vmstat': lines=[l for l in lines if l.split()[0] in ('pswpin','pswpout','pgmajfault')]
                    record[name]='\n'.join(lines)
                except OSError: pass
            if t-last_gpu>=5:
                record['nvidia_smi']=gpu(); last_gpu=t
            append(self.d/'monitor.jsonl',record)
            self.stop.wait(max(0,self.interval-(time.monotonic()-t)))
    def start(self): self.thread.start()
    def close(self): self.stop.set(); self.thread.join(timeout=20)

def gpu():
    return cmd(['nvidia-smi','--query-gpu=index,name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu,power.draw,clocks.sm,clocks.mem','--format=csv,noheader,nounits'])
def wait_ready(proc,api,seconds,model):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        if proc.poll() is not None: raise RuntimeError(f'Server exited with {proc.returncode}; inspect logs')
        m=api.safe('/v1/models')
        if any(x.get('id')==model for x in m.get('data',[])): return
        time.sleep(2)
    raise TimeoutError('Startup timeout')

def port_free(port):
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        try: sock.bind(('127.0.0.1',port))
        except OSError as e: raise RuntimeError(f'Port {port} is occupied. Stop your existing Strata server first.') from e

def stop_process(proc):
    # Own process group only; never kill unrelated GPU processes.
    if proc is None: return
    for sig,wait in [(signal.SIGINT,12),(signal.SIGTERM,5),(signal.SIGKILL,2)]:
        try: os.killpg(proc.pid,sig)
        except ProcessLookupError: break
        deadline=time.monotonic()+wait
        while time.monotonic()<deadline:
            proc.poll()
            try: os.killpg(proc.pid,0)
            except ProcessLookupError: return
            time.sleep(.2)
    proc.wait(timeout=5)
    try: os.killpg(proc.pid,0)
    except ProcessLookupError: return
    raise RuntimeError('Owned process group still exists after SIGKILL')

def padded_messages(api, model, messages, corpus, target):
    # Anthropic token-count endpoint is a sizing estimate, not the final OpenAI count.
    if any(m['role'] not in ('user','assistant') for m in messages): raise ValueError('Occupied sweep supports user/assistant messages only')
    def make(n):
        m=copy.deepcopy(messages)
        m[-1]['content']='Reference material (background only):\n'+corpus[:n]+'\n\nTask:\n'+m[-1]['content']
        return m
    def count(n):
        v=api.call('/v1/messages/count_tokens',{'model':model,'messages':make(n)},timeout=120)
        return int(v['input_tokens'])
    lo,hi=0,len(corpus); low=count(lo)
    if low>target: raise ValueError('Prompt already exceeds target occupancy')
    if count(hi)<target: raise ValueError('Corpus too short for requested occupied context')
    best=(abs(low-target),0,low)
    for _ in range(18):
        mid=(lo+hi)//2; n=count(mid)
        if abs(n-target)<best[0]: best=(abs(n-target),mid,n)
        if abs(n-target)<=max(32,target*.005): break
        if n<target: lo=mid+1
        else: hi=mid-1
        if lo>hi: break
    if best[0]>max(128,target*.02): raise ValueError('Could not size prompt within 2%')
    return make(best[1]),best[2]

def number(x): return isinstance(x,(int,float)) and not isinstance(x,bool)
def ratio(a,b,scale=1): return a/b*scale if number(a) and number(b) and b>0 else None

def row_from_response(r, body, response, before, after, elapsed, target, estimate):
    t=response.get('timings') or {}; u=response.get('usage') or {}
    # Match the sole new completed request by total counter; don't borrow stale stats.
    b=(before.get('totals') or {}).get('requests'); a=(after.get('totals') or {}).get('requests')
    hist=after.get('requests') or []; h=hist[0] if number(a) and number(b) and a==b+1 and hist and isinstance(hist[0],dict) else {}
    offered=t.get('draft_n',h.get('drafts_offered')); accepted=t.get('draft_n_accepted',h.get('drafts_accepted'))
    prompt=u.get('prompt_tokens'); out=u.get('completion_tokens'); cached=(u.get('prompt_tokens_details') or {}).get('cached_tokens',t.get('cache_n',h.get('reused')))
    decode_n=t.get('predicted_n'); decode_ms=t.get('predicted_ms'); prompt_ms=t.get('prompt_ms')
    fresh=prompt-cached if number(prompt) and number(cached) and prompt>=cached else None
    return {'request':r['id'],'max_tokens':body['max_tokens'],'prompt_tokens':prompt,'completion_tokens':out,
            'reasoning_tokens':(u.get('completion_tokens_details') or {}).get('reasoning_tokens'),'cached_tokens':cached,
            'fresh_tokens':fresh,'decode_tokens':decode_n,'decode_ms':decode_ms,'prompt_ms':prompt_ms,
            'decode_tps':ratio(decode_n,decode_ms,1000),'fresh_prefill_tps':ratio(fresh,prompt_ms,1000),
            'draft_offered':offered,'draft_accepted':accepted,'draft_acceptance_pct':ratio(accepted,offered,100),
            'hit_rate':h.get('hit_rate'),'pcie_share':h.get('pcie_share'),'ram_blobs':h.get('ram_blobs'),
            'file_blobs':h.get('file_blobs'),'file_mb':h.get('file_mb'),'monitor_correlated':bool(h),
            'client_wall_s':elapsed,'finish_reason':response['choices'][0].get('finish_reason'),
            'target_prompt_tokens':target,'count_estimate':estimate,
            'occupied_end_estimate':prompt+out if number(prompt) and number(out) else None}

def run_case(a, base, suite, case, d, corpus):
    d.mkdir(parents=True); cfg=copy.deepcopy(base); args=cfg['args'][:]
    for key,val in case['params'].items(): args=opt(args,key,val)
    # Each case uses an identical private copy of the original expert ranking.
    profile=Path(get_opt(args,'--expert-profile')); import shutil
    shutil.copyfile(profile,d/'expert-profile.bin'); args=opt(args,'--expert-profile',str(d/'expert-profile.bin'))
    args=opt(args,'--expert-profile-save',None); args=opt(args,'--expert-profile-save-every',None)
    for key in ('expert_profile_save','expert_profile_save_every'): cfg.pop(key,None)
    cfg.update(args=args,log=str(d/'engine.log'),api_monitor=True,fit_max_tokens=False,lazy_load=False)
    save(d/'config.json',cfg); save(d/'case.json',case)
    state={'status':'running','started':now(),'case':case,'completed_requests':0}; save(d/'state.json',state)
    api=API(a.port,cfg.get('api_key') or os.environ.get('STRATA_API_KEY')); monitor=Monitor(api,d,a.interval); proc=None
    try:
        port_free(a.port); save(d/'gpu_before.json',gpu()); start=time.monotonic()
        with (d/'server.log').open('w') as log:
            proc=subprocess.Popen([sys.executable,'-u',str(Path(cfg['cwd'])/'terminal/serve/server.py'),'--engine','strata','--config',str(d/'config.json'),'--host','127.0.0.1','--port',str(a.port)],cwd=cfg['cwd'],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            monitor.start(); wait_ready(proc,api,a.startup_timeout,cfg['model_name']); state['startup_s']=time.monotonic()-start
            ready={p:api.safe(p) for p in ('/metrics','/props','/health','/v1/models','/status','/slots')}; save(d/'ready.json',ready)
            actual=(ready['/metrics'].get('engine') or {}).get('max_context')
            if number(actual) and actual!=int(case['params']['--max-context']): raise RuntimeError(f'Engine reported context {actual}, not requested capacity')
            time.sleep(a.settle); history=[]
            for i,r in enumerate(suite['requests'],1):
                rd=d/f'{i:02d}_{r["id"]}'; rd.mkdir(); monitor.phase=r['id']
                messages=copy.deepcopy(r['messages']) if 'messages' in r else [{'role':'user','content':r['prompt']}]
                if suite['mode']=='conversation': messages=copy.deepcopy(history)+messages
                target=case.get('target_prompt_tokens'); estimate=None
                if target: messages,estimate=padded_messages(api,cfg['model_name'],messages,corpus,target)
                body={'model':cfg['model_name'],'messages':messages,'temperature':0,'max_tokens':r['max_tokens'],'stream':False}
                if 'reasoning_effort' in r: body['reasoning_effort']=r['reasoning_effort']
                save(rd/'request.json',body); before=api.safe('/metrics'); save(rd/'metrics_before.json',before)
                if proc.poll() is not None: raise RuntimeError('Server died before request')
                t=time.monotonic(); response=api.call('/v1/chat/completions',body,timeout=a.request_timeout); elapsed=time.monotonic()-t
                save(rd/'response.json',response)
                if not response.get('choices'): raise RuntimeError('Completion response has no choices')
                after=api.safe('/metrics')
                # History may be finalized just after the response was emitted.
                for _ in range(5):
                    b=(before.get('totals') or {}).get('requests'); n=(after.get('totals') or {}).get('requests')
                    if not number(b) or (number(n) and n>b): break
                    time.sleep(.2); after=api.safe('/metrics')
                save(rd/'metrics_after.json',after); save(rd/'status_after.json',{p:api.safe(p) for p in ('/status','/slots','/api/requests')})
                save(rd/'gpu_after.json',gpu()); row=row_from_response(r,body,response,before,after,elapsed,target,estimate); save(rd/'summary.json',row)
                if suite['mode']=='conversation':
                    history=messages+[{'role':'assistant','content':response['choices'][0]['message'].get('content') or ''}]
                if target and (not number(row['prompt_tokens']) or abs(row['prompt_tokens']-target)>max(256,target*.03)):
                    raise RuntimeError(f'Actual prompt size outside 3% tolerance: {row["prompt_tokens"]} vs {target}')
                if row['finish_reason'] not in ('stop','length'): raise RuntimeError(f'Unexpected finish_reason {row["finish_reason"]}')
                state['completed_requests']=i; save(d/'state.json',state)
                print(f'  {i}/5 {r["id"]}: {row["decode_tps"]} tok/s, {row["completion_tokens"]} tokens',flush=True)
            monitor.phase='final'; save(d/'metrics_final.json',api.safe('/metrics')); save(d/'api_requests_final.json',api.safe('/api/requests'))
            state['status']='complete'
    except KeyboardInterrupt:
        state.update(status='interrupted',error='KeyboardInterrupt'); raise
    except Exception as e:
        state.update(status='failed',error=f'{type(e).__name__}: {e}'); print('  FAILED:',state['error'],flush=True)
    finally:
        monitor.close() if monitor.thread.ident is not None else None
        try: stop_process(proc)
        except Exception as e: state.update(status='failed',error='Cleanup failed: '+str(e)); raise
        finally:
            state['ended']=now(); save(d/'state.json',state); save(d/'gpu_after_shutdown.json',gpu())
    return state


def aggregate(rows):
    def total(k): return sum(r[k] for r in rows) if rows and all(number(r.get(k)) for r in rows) else None
    def mean(k):
        xs=[r[k] for r in rows if number(r.get(k))]; return statistics.mean(xs) if len(xs)==len(rows) and xs else None
    return {'decode_tps':ratio(total('decode_tokens'),total('decode_ms'),1000), 'prefill_tps':ratio(total('fresh_tokens'),total('prompt_ms'),1000),
            'output_tokens':total('completion_tokens'),'prompt_tokens':total('prompt_tokens'),'prompt_reuse_pct':ratio(total('cached_tokens'),total('prompt_tokens'),100),
            'acceptance_pct':ratio(total('draft_accepted'),total('draft_offered'),100),'mean_hit_rate_pct':100*mean('hit_rate') if mean('hit_rate') is not None else None,
            'file_mb':total('file_mb'),'client_wall_s':total('client_wall_s'), 'max_prompt':max((r['prompt_tokens'] for r in rows if number(r.get('prompt_tokens'))),default=None),
            'length_stops':sum(r.get('finish_reason')=='length' for r in rows)}
def resource_summary(d):
    # Decode/request-phase samples only; startup and cooldown do not enter peaks.
    values={'peak_vram_mib':[], 'min_free_vram_mib':[], 'peak_gpu_temp_c':[], 'mean_gpu_power_w':[], 'min_mem_available_gib':[], 'pswpin':[], 'pswpout':[]}
    path=d/'monitor.jsonl'
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            try: r=json.loads(line)
            except json.JSONDecodeError: continue
            if r.get('phase') in ('startup','final'): continue
            for row in (r.get('nvidia_smi') or {}).get('stdout','').splitlines():
                parts=next(csv.reader([row]));
                if len(parts)!=10 or parts[0].strip()!='0': continue
                for key,idx in [('peak_vram_mib',3),('min_free_vram_mib',4),('peak_gpu_temp_c',6),('mean_gpu_power_w',7)]:
                    try: values[key].append(float(parts[idx]))
                    except ValueError: pass
            m=re.search(r'^MemAvailable:\s+(\d+)\s+kB',r.get('meminfo',''),re.M)
            if m: values['min_mem_available_gib'].append(int(m.group(1))/1048576)
            for key in ('pswpin','pswpout'):
                m=re.search(r'^'+key+r' (\d+)',r.get('vmstat',''),re.M)
                if m: values[key].append(int(m.group(1)))
    out={}
    for k,v in values.items():
        if k.startswith('pswp'): out[k+'_delta_pages']=v[-1]-v[0] if len(v)>1 else None
        else: out[k]=(min(v) if k.startswith('min_') else statistics.mean(v) if k.startswith('mean_') else max(v)) if v else None
    return out

def write_csv(p,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with p.open('w',newline='',encoding='utf-8') as f:
        if keys: w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(rows)
def fmt(x): return f'{x:,.2f}' if number(x) else ('—' if x is None else str(x).replace('|','\\|').replace('\n',' '))
def table(rows,keys): return '\n'.join(['| '+' | '.join(keys)+' |','| '+' | '.join(['---']*len(keys))+' |']+['| '+' | '.join(fmt(r.get(k)) for k in keys)+' |' for r in rows])

def report(root):
    manifest=load(root/'manifest.json'); req_rows=[]; run_rows=[]; all_attempts=[]
    for case in manifest['plan']:
        dirs=sorted((root/'runs'/case['id']).glob('attempt-*'))
        if not dirs:
            run_rows.append({'case':case['name'],'repeat':case['repeat'],'group':case['group'],'status':'pending'}); continue
        for d in dirs:
            state=load(d/'state.json') if (d/'state.json').exists() else {'status':'incomplete'}
            all_attempts.append({'case':case['name'],'repeat':case['repeat'],'attempt':d.name,'status':state['status'],'error':state.get('error')})
        d=dirs[-1]; state=load(d/'state.json') if (d/'state.json').exists() else {'status':'incomplete'}
        rows=[load(p) for p in sorted(d.glob('*/summary.json'))]
        for r in rows: req_rows.append({'case':case['name'],'repeat':case['repeat'],'group':case['group'],'status':state['status'],**r})
        rec={'case':case['name'],'repeat':case['repeat'],'group':case['group'],'status':state['status'],'error':state.get('error'),'startup_s':state.get('startup_s'),'completed_requests':len(rows),**{k.removeprefix('--'):v for k,v in case['params'].items()}}
        if state['status']=='complete' and len(rows)==5: rec.update(aggregate(rows)); rec.update(resource_summary(d))
        run_rows.append(rec)
    summaries=[]; baseline={r['repeat']:r for r in run_rows if r['case']=='baseline' and r['status']=='complete'}
    for name in dict.fromkeys(c['name'] for c in manifest['plan']):
        runs=[r for r in run_rows if r['case']==name]; good=[r for r in runs if r['status']=='complete' and number(r.get('decode_tps'))]; speeds=[r['decode_tps'] for r in good]
        deltas=[(r['decode_tps']/baseline[r['repeat']]['decode_tps']-1)*100 for r in good if r['repeat'] in baseline and number(baseline[r['repeat']].get('decode_tps')) and baseline[r['repeat']]['decode_tps']>0 and r['group']!='occupied']
        def avg(key):
            vals=[r[key] for r in good if number(r.get(key))]; return statistics.mean(vals) if vals and len(vals)==len(good) else None
        summaries.append({'case':name,'group':runs[0]['group'],'valid':len(good),'planned':len(runs),'mean_decode_tps':statistics.mean(speeds) if speeds else None,'sd_decode_tps':statistics.stdev(speeds) if len(speeds)>1 else None,'paired_delta_pct':statistics.mean(deltas) if deltas else None,'mean_prefill_tps':avg('prefill_tps'),'mean_acceptance_pct':avg('acceptance_pct'),'mean_reuse_pct':avg('prompt_reuse_pct'),'mean_hit_pct':avg('mean_hit_rate_pct'),'mean_file_mb':avg('file_mb'),'mean_startup_s':avg('startup_s'),'mean_max_prompt':avg('max_prompt'),'mean_output_tokens':avg('output_tokens'),'mean_client_wall_s':avg('client_wall_s'),'mean_peak_vram_mib':avg('peak_vram_mib'),'mean_min_free_vram_mib':avg('min_free_vram_mib'),'mean_peak_temp_c':avg('peak_gpu_temp_c'),'mean_gpu_power_w':avg('mean_gpu_power_w'),'mean_min_mem_available_gib':avg('min_mem_available_gib'),'mean_swapout_pages':avg('pswpout_delta_pages')})
    write_csv(root/'requests.csv',req_rows); write_csv(root/'runs.csv',run_rows); write_csv(root/'conditions.csv',summaries); write_csv(root/'attempts.csv',all_attempts)
    ranking=sorted([r for r in summaries if r['group']!='occupied' and r['valid']==r['planned'] and number(r['mean_decode_tps'])],key=lambda r:r['mean_decode_tps'],reverse=True)
    text=['# Strata benchmark analysis',f'Generated: {now()}',f"Mode: {manifest['suite']['mode']}; five requests per run; repeats: {manifest['repeats']}; seed: {manifest['seed']}.",
          f"Completed runs: {sum(r['status']=='complete' for r in run_rows)}/{len(run_rows)}. Failed and partial runs are not used in condition means.",
          '## Condition results',table(summaries,['case','valid','planned','mean_decode_tps','sd_decode_tps','paired_delta_pct','mean_prefill_tps','mean_acceptance_pct','mean_reuse_pct','mean_max_prompt','mean_output_tokens','mean_client_wall_s']),
          '## Resource / startup results',table(summaries,['case','mean_hit_pct','mean_file_mb','mean_startup_s','mean_peak_vram_mib','mean_min_free_vram_mib','mean_peak_temp_c','mean_gpu_power_w','mean_min_mem_available_gib','mean_swapout_pages']),
          '## Preliminary throughput ranking',table(ranking[:10],['case','mean_decode_tps','paired_delta_pct','mean_output_tokens']) if ranking else 'No fully measured conditions yet.',
          '## Run outcomes',table(run_rows,['case','repeat','status','completed_requests','decode_tps','error']),
          '## Interpretation and limitations',
          '- Each run uses a fresh server and the same starting expert profile; adaptive cache learning can occur across its five requests. OS cache and thermal state are not reset. No profiling flags are added.',
          '- Decode throughput per run = sum of engine predicted tokens / sum of engine predicted seconds. Condition mean and sample SD are over complete runs. Paired delta uses the same repeat baseline. Prefill uses fresh tokens only. Missing metrics are not replaced with zero. Cache-hit percentages are unweighted means of request rates, not global expert-lookup ratios.',
          '- Context capacity sweeps hold workload fixed. Optional occupied sweep holds capacity at 128K and adds supplied reference text; measured OpenAI prompt token counts are reported. Actual end context is an estimate. Occupied runs are excluded from the normal throughput ranking because the workload changes.',
          '- Five fixed requests need not yield identical text or output lengths. In conversation mode generated history can differ between conditions. Review finish reasons, output lengths, per-prompt results and response quality before declaring a winner. Length stops may indicate budget truncation.',
          '- One-factor sweeps do not prove the combined best configuration. Confirm promising combinations with a new held-out workload and repeats. No automatic quality scoring or statistical significance claim.',
          '- GPU 0 nvidia-smi is sampled approximately every 5 seconds, and Linux memory/swap counters at the monitor interval. Peaks can miss transients; swap deltas are system-wide sampled changes. GPU power is a sample mean, not integrated energy. Raw Monitor snapshots (monitor.jsonl), request/response JSON, engine/server logs, and GPU snapshots are stored under runs/. Missing or unsupported endpoint data is saved as an error; hardware snapshots are sampled rather than continuous.',
          '- Original reference: 70.1 tok/s aggregate on RTX 3060 Ti, 128K capacity, different workload/engine/OS. Not a controlled comparison.',
          '## Per-request results',table(req_rows,['case','repeat','request','status','prompt_tokens','completion_tokens','decode_tps','draft_acceptance_pct','finish_reason'])]
    (root/'report.md').write_text('\n\n'.join(text)+'\n',encoding='utf-8')
    print(f'Report updated: {root / "report.md"}',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('action',choices=['plan','run','report']); p.add_argument('--config',default='strata-atomic-4070.json'); p.add_argument('--suite',default='requests.json'); p.add_argument('--out',default='strata-benchmark-results'); p.add_argument('--repeats',type=int,default=2); p.add_argument('--seed',type=int,default=4070); p.add_argument('--groups',nargs='+',choices=list(SWEEPS),default=list(SWEEPS)); p.add_argument('--only-baseline',action='store_true'); p.add_argument('--corpus',help='Optional long UTF-8 reference corpus for occupied-context tests'); p.add_argument('--port',type=int,default=8080); p.add_argument('--interval',type=float,default=2); p.add_argument('--startup-timeout',type=float,default=600); p.add_argument('--request-timeout',type=float,default=3600); p.add_argument('--settle',type=float,default=3); p.add_argument('--cooldown',type=float,default=15); p.add_argument('--retry-failed',action='store_true'); a=p.parse_args()
    root=Path(a.out).expanduser().resolve()
    if a.action=='report': report(root); return
    if a.repeats<1 or a.interval<.5 or min(a.startup_timeout,a.request_timeout)<=0 or min(a.settle,a.cooldown)<0: p.error('Invalid repeats, interval or timeout')
    cases=plan(a)
    if a.action=='plan':
        for c in cases: print(c['id'],c['params'],c.get('target_prompt_tokens',''))
        print(f'{len(cases)} server launches, {len(cases)*5} requests'); return
    suite=resolve_suite(a.suite); base=load(a.config); corpus=Path(a.corpus).read_text(encoding='utf-8') if a.corpus else None
    if corpus is not None and (suite['mode']!='independent' or any('messages' in r and any(m['role']=='system' for m in r['messages']) for r in suite['requests'])): raise ValueError('Occupied tests require independent user/assistant messages')
    if a.corpus and not corpus.strip(): raise ValueError('Empty corpus')
    base['cwd']=str(Path(base['cwd']).expanduser().resolve()); base['exe']=str(Path(base['exe']).expanduser().resolve()); base['tokenizer']=str(Path(base['tokenizer']).expanduser().resolve())
    for f in ('--expert-profile','--pack','--native','--ple-gguf','--draft-model','--mtp-draft-vocab'):
        v=get_opt(base['args'],f)
        if not v or not Path(v).is_absolute() or not Path(v).exists(): raise ValueError(f'Expected existing absolute path for {f}: {v}')
    for x in (base['exe'],base['tokenizer'],str(Path(base['cwd'])/'terminal/serve/server.py')):
        if not Path(x).exists(): raise ValueError(f'Missing {x}')
    env={k:v for k,v in os.environ.items() if k.startswith(('STRATA_','CUDA_')) and not re.search('KEY|TOKEN|SECRET|PASSWORD',k,re.I)}
    # Fail rather than silently mix inherited tuning settings between sessions.
    meta={'plan':cases,'suite':suite,'base_config_hash':digest(base),'engine_hash':filehash(base['exe']),'server_hash':filehash(Path(base['cwd'])/'terminal/serve/server.py'),'profile_hash':filehash(get_opt(base['args'],'--expert-profile')),'corpus_hash':digest(corpus) if corpus else None,'repeats':a.repeats,'seed':a.seed,'interval':a.interval,'settle':a.settle,'cooldown':a.cooldown,'port':a.port,'request_timeout':a.request_timeout,'startup_timeout':a.startup_timeout,'tuning_env':env}
    root.mkdir(parents=True,exist_ok=True); (root/'runs').mkdir(exist_ok=True)
    with (root/'.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        manifest=root/'manifest.json'
        if manifest.exists():
            if load(manifest)!=meta: raise ValueError('Experiment inputs changed; use a new --out directory')
        else:
            save(manifest,meta); save(root/'environment.json',{'at':now(),'git':cmd(['git','rev-parse','HEAD'],base['cwd']),'git_status':cmd(['git','status','--short'],base['cwd']),'git_diff':cmd(['git','diff'],base['cwd']),'gpu':gpu(),'cpu':cmd(['lscpu']),'kernel':cmd(['uname','-a']),'limits':Path('/proc/self/limits').read_text(),'memory':Path('/proc/meminfo').read_text()})
        port_free(a.port)
        try:
            for i,case in enumerate(cases,1):
                parent=root/'runs'/case['id']; parent.mkdir(exist_ok=True); old=sorted(parent.glob('attempt-*'))
                if old and (old[-1]/'state.json').exists():
                    prev=load(old[-1]/'state.json')['status']
                    if prev=='complete' or (prev=='failed' and not a.retry_failed): print(f'Skip {case["id"]} ({prev})'); continue
                d=parent/f'attempt-{len(old)+1:03d}'; print(f'[{i}/{len(cases)}] {case["id"]}',flush=True)
                run_case(a,base,suite,case,d,corpus); report(root); time.sleep(a.cooldown); port_free(a.port)
        finally: report(root)

if __name__=='__main__':
    def on_term(signum,frame): raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,on_term)
    try: main()
    except KeyboardInterrupt: print('\nInterrupted; rerun same command to resume.',file=sys.stderr); sys.exit(130)
    except Exception as e: print(f'ERROR: {e}',file=sys.stderr); sys.exit(1)
