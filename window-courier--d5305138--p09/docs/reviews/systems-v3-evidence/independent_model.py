"""Reviewer-owned finite-wire reference. No product module is imported.

Time-indexed FIFO buckets (arrivals, expirations, timers) replace the product
heap/endpoint objects. All endpoint interpretation starts from decoded bytes.
This small oracle supports deterministic scripts and bound guarded witnesses;
random-channel runs are checked separately against actual original bytes.
"""
from collections import defaultdict, deque
import base64
import hashlib
import json
from pathlib import Path
import struct
import zlib

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def encode(kind, epoch, seq, payload=b''):
    head=struct.pack('>2sBBIHH',b'WC',1,{'DATA':1,'FIN':2,'ACK':3}[kind],epoch,seq,len(payload))
    body=head+payload
    return body+struct.pack('>I',zlib.crc32(body)&0xffffffff)

def decode(raw, config):
    if len(raw)<16 or int.from_bytes(raw[-4:],'big')!=(zlib.crc32(raw[:-4])&0xffffffff):
        return None
    magic,version,kind,e,s,n=struct.unpack('>2sBBIHH',raw[:12])
    if magic!=b'WC' or version!=1 or kind not in (1,2,3) or n!=len(raw)-16:return None
    if e>=2**config['epoch_bits'] or s>=2**config['seq_bits'] or n>config['chunk_size']:return None
    if (kind==1)!=(n>0) or(config['identity']=='seq-only' and e!=0):return None
    return ('DATA','FIN','ACK')[kind-1],e,s,raw[12:-4]

def exact_signature(source, recovered):
    if source==recovered:return None
    mismatch=next((i for i in range(min(len(source),len(recovered))) if source[i]!=recovered[i]),min(len(source),len(recovered)))
    return {'predicate':'exact-completed-output-v1',
            'failure_class':'length_shortfall' if len(recovered)<len(source) else 'length_excess' if len(recovered)>len(source) else 'byte_substitution',
            'input_bytes':len(source),'recovered_bytes':len(recovered),'recovered_sha256':sha(recovered),
            'first_mismatch':mismatch,'expected_byte':source[mismatch] if mismatch<len(source) else None,
            'actual_byte':recovered[mismatch] if mismatch<len(recovered) else None}

def guards(spec):
    counts=defaultdict(int);records={};catalog=[]
    clean=spec['clean_copies']
    for row in spec['baseline']['decisions']:
        raw=bytes.fromhex(row['wire_hex']);counts[raw]+=1
        oid=f"d{row['tx']:06d}" if canonical(row['copies'])!=canonical(clean) else None
        records[(raw,counts[raw])]=(oid,row)
        if oid:catalog.append({'id':oid,'wire_hex':row['wire_hex'],'wire_nth':counts[raw],'original_tx':row['tx'],'copies':row['copies']})
    return records,catalog

def simulate(source, config, script=None, spec=None, selected=None):
    c=config;space=2**c['seq_bits'];width=c['window'];chunk=c['chunk_size']
    count=(len(source)+chunk-1)//chunk+1
    assert width<=space//2
    assert c['identity']!='epoch' or count<=space*2**c['epoch_bits']
    assert script is None or spec is None
    if spec is None:
        assert c['delay_min']==c['delay_max'] and not any(c[k] for k in ('data_loss','ack_loss','duplicate','corrupt'))
    record_map,catalog=guards(spec) if spec else ({},[])
    selected=set(spec['selected'] if selected is None and spec else selected or [])
    calendar={};now=0;processed=0;tx=0;last_channel=0
    decisions=[];wire_counts=defaultdict(int);address_counts=defaultdict(int);matches=[]
    pending={};base=next_index=0;sender_done=False;completion=None
    frontier=0;buffer={};closed=False;receiver_completion=None;output=bytearray();delivered=[]
    termination='drained'

    def address(index):return (index//space if c['identity']=='epoch' else 0,index%space)
    def schedule(t,priority,kind,value):
        if t not in calendar:calendar[t]=[deque(),deque(),deque()]
        calendar[t][priority].append((kind,value))
    def transmit(raw):
        nonlocal tx,last_channel
        parsed=decode(raw,c);assert parsed is not None
        kind,e,s,_=parsed;tx+=1;last_channel=now
        address_counts[(kind,e,s)]+=1;wire_counts[raw]+=1
        facts={'tx':tx,'at':now,'wire_hex':raw.hex(),'kind':kind,'epoch':e,'seq':s,'nth':address_counts[(kind,e,s)]}
        copies=[{'delay':c['delay_min']}];label=None
        if spec is not None:
            item=record_map.get((raw,wire_counts[raw]))
            if item is not None and(item[0] is None or item[0] in selected):
                oid,original=item;copies=original['copies'];label=original['rule']
                if oid:matches.append({'id':oid,'tx':tx,'wire_nth':wire_counts[raw]})
        else:
            for number,rule in enumerate((script or {'rules':[]})['rules'],1):
                if all(facts[k]==v for k,v in rule['match'].items()):
                    copies=rule['copies'];label=rule.get('label','rule-'+str(number));break
        decisions.append({**facts,'copies':copies,'rule':label})
        for plan in copies:
            if plan['delay']>c['lifetime']:
                schedule(now+c['lifetime'],1,'expire',None)
            else:
                changed=bytearray(raw)
                if 'flip_byte' in plan:changed[plan['flip_byte']]^=1
                schedule(now+plan['delay'],0,'arrive',(kind,bytes(changed)))
    def send(index):
        pending[index]['generation']+=1
        transmit(pending[index]['raw'])
        schedule(now+c['timeout'],2,'timer',(index,pending[index]['generation']))
    def fill():
        nonlocal next_index
        while next_index<min(count,base+width):
            i=next_index;next_index+=1;e,s=address(i)
            raw=encode('FIN',e,s) if i==count-1 else encode('DATA',e,s,source[i*chunk:(i+1)*chunk])
            pending[i]={'raw':raw,'address':(e,s),'generation':0,'acked':False};send(i)
    def arrival(route,raw):
        nonlocal base,sender_done,completion,frontier,closed,receiver_completion
        packet=decode(raw,c)
        if packet is None:return
        kind,e,s,data=packet
        if route=='ACK':
            if kind!='ACK':return
            candidates=[i for i in sorted(pending) if pending[i]['address']==(e,s)]
            if not candidates:return
            i=candidates[0]
            if pending[i]['acked']:return
            pending[i]['acked']=True
            while base in pending and pending[base]['acked']:
                del pending[base];base+=1
            if base==count:sender_done=True;completion=now
            else:fill()
            return
        if kind=='ACK':return
        distance=e*space+s-frontier if c['identity']=='epoch' else (s-frontier%space)%space
        previous=(-width<=distance<0) if c['identity']=='epoch' else (1<=(frontier%space-s)%space<=width)
        if previous:
            transmit(encode('ACK',e,s));return
        if closed or not 0<=distance<width:return
        if (e,s) not in buffer:buffer[(e,s)]=(kind,data)
        transmit(encode('ACK',e,s))
        while address(frontier) in buffer:
            current=address(frontier);k,payload=buffer.pop(current)
            if k=='FIN':
                closed=True;receiver_completion=now;frontier+=1;break
            delivered.append({'at':now,'epoch':current[0],'seq':current[1],'offset':len(output),'payload_hex':payload.hex()})
            output.extend(payload);frontier+=1
    fill()
    while calendar:
        if processed>=c['max_events']:termination='event_limit';break
        t=min(calendar)
        if t>c['max_time']:now=c['max_time'];termination='time_limit';break
        now=t;queues=calendar[t];priority=next(i for i in range(3) if queues[i]);kind,value=queues[priority].popleft()
        if not any(queues):del calendar[t]
        processed+=1
        if kind=='timer':
            index,generation=value
            if index in pending and not pending[index]['acked'] and pending[index]['generation']==generation:send(index)
        elif kind=='expire':last_channel=now
        else:last_channel=now;arrival(*value)
    recovered=bytes(output);complete=sender_done and closed;signature=exact_signature(source,recovered)
    outcome='unknown' if termination!='drained' or not complete else 'pass' if signature is None else 'target_failure' if spec is None or canonical(signature)==canonical(spec['target']) else 'different_failure'
    return {'recovered':recovered,'decisions':decisions,'delivered':delivered,'signature':signature,'outcome':outcome,
            'matches':matches,'unmatched':sorted(selected-{row['id'] for row in matches}),
            'stats':{'termination':termination,'protocol_complete':complete,'completion_tick':completion,
                     'receiver_complete_tick':receiver_completion,'last_tick':now,'processed_events':processed,
                     'quiescence_tick':last_channel if termination=='drained' else None}}

def check_bundle(folder, external_source, expected=None):
    """Read raw files; no product verify/oracle or parser supplies expected data."""
    folder=Path(folder);manifest=json.loads((folder/'manifest.json').read_text());config=manifest['config']
    source=(folder/'input.bin').read_bytes();assert source==external_source
    recovered=(folder/'recovered.bin').read_bytes()
    for filename,identifier in manifest['files'].items():assert sha((folder/filename).read_bytes())==identifier
    decisions=json.loads((folder/'decisions.json').read_text())['decisions']
    for tx,row in enumerate(decisions,1):
        assert row['tx']==tx
        raw=bytes.fromhex(row['wire_hex']);parsed=decode(raw,config);assert parsed is not None
        kind,e,s,data=parsed;assert(kind,e,s)==(row['kind'],row['epoch'],row['seq'])
        assert len(raw)==16+len(data)
        if kind=='DATA' and config['identity']=='epoch':
            index=e*2**config['seq_bits']+s;assert data==source[index*config['chunk_size']:(index+1)*config['chunk_size']]
    events=[json.loads(line) for line in (folder/'events.jsonl').read_text().splitlines()]
    stream=bytearray();deliveries=[];closed=send_closed=0;previous=-1
    for index,row in enumerate(events):
        assert row['id']==index and row['at']>=previous;previous=row['at']
        if row['event']=='deliver':
            raw=base64.b64decode(row['payload_b64'],validate=True)
            assert not closed and row['offset']==len(stream) and len(raw)==row['payload_bytes'] and raw
            deliveries.append({'at':row['at'],'epoch':row['epoch'],'seq':row['seq'],'offset':len(stream),'payload_hex':raw.hex()});stream.extend(raw)
        if row['event']=='receiver_complete':closed+=1;assert row['bytes']==len(stream)
        if row['event']=='sender_complete':send_closed+=1
    assert bytes(stream)==recovered and events[-1]['event']=='finish'
    if manifest['stats']['protocol_complete']:assert closed==send_closed==1
    if expected is not None:
        assert recovered==expected['recovered']
        assert canonical(decisions)==canonical(expected['decisions'])
        assert deliveries==expected['delivered']
        for key,value in expected['stats'].items():assert manifest['stats'][key]==value,(key,manifest['stats'][key],value)
    return {'recovered_hex':recovered.hex(),'recovered_sha256':sha(recovered),'source_sha256':sha(source),
            'wire_count':len(decisions),'delivery_count':len(deliveries),'signature':exact_signature(source,recovered),
            'bytes_equal':recovered==source,'termination':manifest['stats']['termination'],
            'protocol_complete':manifest['stats']['protocol_complete'],'files':manifest['files']}
