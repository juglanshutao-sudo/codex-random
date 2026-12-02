"""Durable full-duration comparison media, exact pair checkpoints and verification."""
from pathlib import Path
import csv,hashlib,json,subprocess,time
import numpy as np
from PIL import Image,ImageDraw
from .comparison import Pair,METHODS,validate_study,structure
from .core import Fluid
from .render import plate,print_edition,contact_sheet,font
from .score import canonical,score_hash

ORIGINAL_SCORE='646f14665930cdb224d65ccdf6a6b71748a0d059d756c23f979de12117438959'


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def source_binding():
    root=Path(__file__).resolve().parents[1]
    names=['tidal/core.py','tidal/score.py','tidal/checkpoint.py','tidal/transport.py','tidal/comparison.py','tidal/comparison_render.py','tidal/render.py','tidal/__main__.py','requirements.txt']
    return {name:sha(root/name) for name in names}


def comparison_plate(pair):
    page=Image.new('RGB',(1920,1080),(246,243,233));draw=ImageDraw.Draw(page)
    ink=(35,52,52);muted=(87,101,96)
    draw.text((64,44),'潮痕三联 / 同一流场，两种输运',font=font(37,True),fill=ink)
    draw.text((66,111),'ONE EVOLVED FLOW  /  IDENTICAL SOURCES  /  72-SECOND MATERIAL STUDY',font=font(16),fill=muted)
    for i,sim in enumerate(pair.fields):
        x=64+i*928
        draw.text((x,195),('BOUNDED MACCORMACK','CONSERVATIVE FCT')[i],font=font(21),fill=ink)
        page.paste(plate(sim,(864,486)),(x,238))
        draw.line((x,753,x+864,753),fill=(194,194,179),width=1)
        draw.text((x,775),('半拉格朗日 / 局部浓度限幅','有限体积 / 共享面通量')[i],font=font(23,True),fill=ink)
        ledger=pair.ledger[sim.cfg.dye_scheme]
        actual=float(sim.dye.sum(dtype=np.float64))*pair.area
        expected=sum(ledger['expected']);source=max(sum(ledger['deposited']),1e-30)
        err=(actual-expected)/source*100
        draw.text((x,831),f'Mass residual / deposited: {err:+.5f} %',font=font(19),fill=muted)
        draw.text((x,868),f'Concentration peak: {float(sim.dye.max()):.3f}',font=font(19),fill=muted)
    chapter=min(2,pair.frame//576)
    draw.text((64,981),f'{("I","II","III")[chapter]}  /  {pair.control.score["chapters"][chapter]["english"]}',font=font(21),fill=ink)
    draw.text((1590,981),f'{pair.frame/24:05.2f} / 72.00 s',font=font(21),fill=ink)
    return page


def _encode(path,log):
    command=['ffmpeg','-hide_banner','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','-','-an','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-threads','2',str(path)]
    return subprocess.Popen(command,stdin=subprocess.PIPE,stderr=log),command


def render_comparison(study,score,output,segment_budget=None):
    validate_study(study,score)
    if segment_budget is not None and segment_budget<1:raise ValueError('segment-budget must be positive.')
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    for name in ('segments','checkpoints','prints','matched-plates','frames'):(output/name).mkdir(exist_ok=True)
    binding=source_binding();signature={'study':study,'score_sha256':score_hash(score),'source_binding':binding,'encoding':'libx264-medium-crf18-yuv420p'}
    fingerprint=hashlib.sha256(canonical(signature).encode()).hexdigest()
    final_path=output/'comparison-report.json'
    if final_path.exists():
        final=json.loads(final_path.read_text())
        if final['fingerprint']!=fingerprint:raise ValueError('Completed comparison belongs to a different frozen source/study; choose a new output directory.')
        if all((output/name).exists() and sha(output/name)==h for name,h in final['movies_sha256'].items()):return final
    parts=[];new_parts=0;pair=None
    for start in range(0,1728,288):
        end=start+288;stem=f'{start:04d}-{end:04d}';part=output/'segments'/f'{stem}.json';state=output/'checkpoints'/f'pair-{end:04d}.npz'
        movies={kind:output/'segments'/f'{kind}-{stem}.mp4' for kind in ('comparison','conservative')}
        if part.exists():
            record=json.loads(part.read_text())
            if record['fingerprint']!=fingerprint:raise ValueError('Segment source/study differs from this command.')
            if sha(state)!=record['checkpoint_sha256'] or any(not movies[k].exists() or sha(movies[k])!=record['movie_sha256'][k] for k in movies):
                raise ValueError('Completed segment artifact checksum mismatch; preserve evidence and use a fresh output directory.')
            if parts and parts[-1]['final_physical_sha256']!=record['initial_physical_sha256']:
                raise ValueError('Comparison segments are not a continuous physical trajectory.')
            parts.append(record)
            continue
        if segment_budget is not None and new_parts>=segment_budget:
            return {'status':'render_pending','completed_frames':start,'target_frames':1728,'complete_segments':len(parts),'fingerprint':fingerprint}
        pair=Pair.load(output/'checkpoints'/f'pair-{start:04d}.npz') if start else Pair(study,score)
        initial=pair.physical_hash();timer=time.perf_counter();structural={}
        logs={k:(output/'segments'/f'{k}-{stem}.log').open('w') for k in movies}
        encoders={};commands={}
        for k in movies:encoders[k],commands[k]=_encode(movies[k],logs[k])
        csv_path=output/'segments'/f'{stem}.csv';trace=csv_path.open('w',newline='');writer=None
        try:
            while pair.frame<end:
                rows=pair.step()
                if writer is None:writer=csv.DictWriter(trace,fieldnames=rows[0].keys());writer.writeheader()
                writer.writerows(rows)
                encoders['conservative'].stdin.write(plate(pair.conservative,(1920,1080),labels=True).tobytes())
                encoders['comparison'].stdin.write(comparison_plate(pair).tobytes())
                if pair.frame in (480,1008,1512):
                    i=(480,1008,1512).index(pair.frame)
                    print_edition(pair.conservative,output/'prints'/f'{i+1:02d}-{("separation","exchange","afterimage")[i]}.png',i)
                    for sim,name in zip(pair.fields,('control','conservative')):
                        plate(sim,(1440,810)).save(output/'matched-plates'/f'{i+1:02d}-{name}.png',optimize=True)
                if pair.frame in (480,1008,1512,1728):
                    structural[str(pair.frame)]={sim.cfg.dye_scheme:structure(sim) for sim in pair.fields}
                if pair.frame%48==0:
                    trace.flush()
                    print(f'V3 {pair.frame}/1728; segment {time.perf_counter()-timer:.1f}s; FCT residual={rows[1]["residual_blue"]+rows[1]["residual_ochre"]:.3g}',flush=True)
        finally:
            trace.close()
            for process in encoders.values():
                if process.stdin:process.stdin.close()
            for process in encoders.values():process.wait()
            for log in logs.values():log.close()
        if any(p.returncode for p in encoders.values()):raise RuntimeError('Comparison FFmpeg segment failed; see segment logs.')
        counts={}
        for k,path in movies.items():
            probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,nb_read_frames','-of','json',str(path)],text=True))
            assert int(probe['streams'][0]['nb_read_frames'])==288
            counts[k]=probe
        historical=None
        if study['nx']==320 and study['ny']==180 and score_hash(score)==ORIGINAL_SCORE:
            old=Fluid.load(Path(__file__).resolve().parents[1]/'outputs/master/checkpoints'/f'frame-{end:04d}.npz')
            historical={key:bool(np.array_equal(getattr(pair.control,key),getattr(old,key))) for key in ('u','v','p')}
            assert all(historical.values()),'Controlled comparison changed the original evolved velocity/pressure.'
        pair.save(state)
        record={'fingerprint':fingerprint,'start_frame':start,'end_frame':end,'frames':288,
                'initial_physical_sha256':initial,'final_physical_sha256':pair.physical_hash(),
                'complete_pair_sha256':pair.state_hash(),'checkpoint_sha256':sha(state),
                'movie_sha256':{k:sha(path) for k,path in movies.items()},'movie_bytes':{k:p.stat().st_size for k,p in movies.items()},
                'ffprobe':counts,'encoder_commands':commands,'wall_seconds':time.perf_counter()-timer,
                'ledger':pair.ledger,'max_fine_divergence':pair.max_fine_divergence,'max_scalar_cfl':pair.max_scalar_cfl,
                'flow_chain':pair.flow_chain,'historical_v1_velocity_pressure_array_equality':historical,'structure':structural}
        part.write_text(json.dumps(record,indent=2)+'\n');parts.append(record);new_parts+=1
    if pair is None or pair.frame!=1728:pair=Pair.load(output/'checkpoints/pair-1728.npz')
    joined={};join_commands={}
    for kind,name in (('comparison','transport-comparison.mp4'),('conservative','tidemarks-conservative.mp4')):
        playlist=output/'segments'/f'{kind}-concat.txt'
        playlist.write_text(''.join(f"file '{kind}-{r['start_frame']:04d}-{r['end_frame']:04d}.mp4'\n" for r in parts))
        command=['ffmpeg','-xerror','-v','error','-y','-f','concat','-safe','1','-i',str(playlist),'-c','copy','-movflags','+faststart',str(output/name)]
        subprocess.run(command,check=True,capture_output=True);joined[name]=sha(output/name);join_commands[name]=command
    rows=[]
    for r in parts:
        with (output/'segments'/f"{r['start_frame']:04d}-{r['end_frame']:04d}.csv").open() as f:rows.extend(csv.DictReader(f))
    with (output/'mass-ledger.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    report={**signature,'fingerprint':fingerprint,'frames':1728,'seconds':72,'movies_sha256':joined,
            'movie_bytes':{name:(output/name).stat().st_size for name in joined},'concat_commands':join_commands,
            'wall_seconds':sum(r['wall_seconds'] for r in parts),'final_ledger':pair.ledger,
            'final_physical_sha256':pair.physical_hash(),'final_complete_pair_sha256':pair.state_hash(),
            'flow_chain':pair.flow_chain,'max_fine_divergence':pair.max_fine_divergence,'max_scalar_cfl':pair.max_scalar_cfl,
            'parts':parts,'structure':{k:v for p in parts for k,v in p['structure'].items()},
            'historical_v1_media_modified':False,'owner_selection':'pending actual visual inspection'}
    final_path.write_text(json.dumps(report,indent=2)+'\n')
    (output/'verification.json').write_text(json.dumps(verify_comparison(output),indent=2)+'\n')
    return report


def verify_comparison(output):
    output=Path(output);report=json.loads((output/'comparison-report.json').read_text())
    checks={};seconds=[1,8,16,23,25,32,40,47,49,56,64,71]
    for name,kind in (('transport-comparison.mp4','comparison'),('tidemarks-conservative.mp4','conservative')):
        movie=output/name
        assert sha(movie)==report['movies_sha256'][name]
        probe_command=['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]
        probe=json.loads(subprocess.check_output(probe_command,text=True))
        decode_command=['ffmpeg','-xerror','-v','error','-i',str(movie),'-f','null','-']
        decoded=subprocess.run(decode_command,capture_output=True,text=True)
        streams=probe['streams'];assert len(streams)==1 and streams[0]['codec_type']=='video'
        assert int(streams[0]['nb_read_frames'])==1728 and streams[0]['r_frame_rate']=='24/1'
        assert (streams[0]['width'],streams[0]['height'])==(1920,1080)
        assert abs(float(probe['format']['duration'])-72)<1e-6
        assert decoded.returncode==0 and not decoded.stderr.strip()
        selection='+'.join(f'eq(n\\,{int(t*24)-1})' for t in seconds)
        extraction=['ffmpeg','-xerror','-v','error','-y','-i',str(movie),'-vf',f'select={selection},scale=960:540','-fps_mode','vfr','-q:v','2',str(output/'frames'/f'{kind}-%02d.jpg')]
        subprocess.run(extraction,check=True,capture_output=True)
        paths=[{'path':str(output/'frames'/f'{kind}-{i:02d}.jpg'),'seconds':t} for i,t in enumerate(seconds,1)]
        contact_sheet(paths,output/f'{kind}-contact-sheet.png',title=f'潮痕三联 / {kind.upper()} / V3')
        boundaries=['ffmpeg','-xerror','-v','error','-y','-i',str(movie),'-vf','select=eq(n\\,0)+eq(n\\,1727)','-fps_mode','vfr',str(output/'frames'/f'{kind}-boundary-%02d.png')]
        subprocess.run(boundaries,check=True,capture_output=True)
        checks[name]={'ffprobe_command':probe_command,'ffprobe':probe,'full_decode_command':decode_command,'full_decode_returncode':decoded.returncode,'full_decode_stderr':decoded.stderr,'frame_extraction_command':extraction,'boundary_extraction_command':boundaries,'sha256':sha(movie)}
    print_sizes={}
    preview=Image.new('RGB',(2600,680),(246,243,233));draw=ImageDraw.Draw(preview)
    draw.text((40,24),'潮痕三联 / CONSERVATIVE PRINT STUDY',font=font(28,True),fill=(35,52,52))
    for i,path in enumerate(sorted((output/'prints').glob('*.png'))):
        with Image.open(path) as im:
            im.load();assert im.size==(4200,2800)
            print_sizes[path.name]={'size':list(im.size),'dpi':im.info.get('dpi')}
            preview.paste(im.resize((840,560),Image.Resampling.LANCZOS),(40+840*i,88))
    assert len(print_sizes)==3
    preview.save(output/'conservative-print-preview.png',optimize=True)
    matched=Image.new('RGB',(2048,1950),(246,243,233));d=ImageDraw.Draw(matched)
    d.text((40,26),'SAME SCORE / MATCHED PRINT STATES / V3',font=font(30),fill=(35,52,52))
    for r,t in enumerate((20,42,63)):
        for c,kind in enumerate(('control','conservative')):
            x=40+c*1008;y=110+r*600
            d.text((x,y),f'{t:02d}.00 s / {kind.upper()}',font=font(22),fill=(35,52,52))
            with Image.open(output/'matched-plates'/f'{r+1:02d}-{kind}.png') as im:matched.paste(im.resize((960,540),Image.Resampling.LANCZOS),(x,y+40))
    matched.save(output/'matched-print-sheet.png',optimize=True)
    with (output/'mass-ledger.csv').open() as f:rows=list(csv.DictReader(f))
    assert len(rows)==3456
    summary={}
    for method in METHODS:
        selected=[r for r in rows if r['method']==method]
        assert [int(r['frame']) for r in selected]==list(range(1,1729))
        assert all(float(r['closed_face_max'])==0 and float(r['dye_min'])>=-1e-12 and float(r['dye_max'])<=4+1e-12 for r in selected)
        assert max(float(r['projected_divergence_linf']) for r in selected)<1e-8
        ratios=[abs(float(r['residual_blue'])+float(r['residual_ochre']))/max(float(r['deposited_blue'])+float(r['deposited_ochre']),1e-30) for r in selected]
        last=selected[-1]
        summary[method]={'max_total_relative_mass_residual':max(ratios),'final_total_relative_mass_residual':ratios[-1],
                         'final_signed_total_mass_residual':float(last['residual_blue'])+float(last['residual_ochre']),
                         'final_mass':float(last['mass_blue'])+float(last['mass_ochre']),
                         'final_expected_mass':float(last['expected_blue'])+float(last['expected_ochre']),
                         'deposited_mass':float(last['deposited_blue'])+float(last['deposited_ochre']),
                         'transport_seconds':float(last['transport_seconds']),'scalar_subcycles':int(last['scalar_subcycles'])}
    assert summary['fct-mc-ssp2']['max_total_relative_mass_residual']<1e-9
    assert all(a['final_physical_sha256']==b['initial_physical_sha256'] for a,b in zip(report['parts'],report['parts'][1:]))
    _plots(output,rows,report)
    result={'movies':checks,'prints':print_sizes,'rows':len(rows),'contiguous_both_methods':True,'continuous_pair_state_chain':True,
            'mass_summary':summary,'same_original_flow_at_all_six_boundaries':all(all(p['historical_v1_velocity_pressure_array_equality'].values()) for p in report['parts'] if p['historical_v1_velocity_pressure_array_equality'] is not None),
            'sample_seconds':seconds,'playback_performed':False}
    (output/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def _plots(output,rows,report):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(11,7),layout='constrained',sharex=True)
    for method,colour in zip(METHODS,('#ac6b2e','#156b7c')):
        selected=[r for r in rows if r['method']==method];t=[float(r['seconds']) for r in selected]
        err=[100*(float(r['residual_blue'])+float(r['residual_ochre']))/max(float(r['deposited_blue'])+float(r['deposited_ochre']),1e-30) for r in selected]
        axes[0].plot(t,err,color=colour,label=method,lw=1.5)
        axes[1].plot(t,[float(r['mass_blue'])+float(r['mass_ochre']) for r in selected],color=colour,label=method,lw=1.5)
    selected=[r for r in rows if r['method']==METHODS[0]]
    axes[1].plot(t,[float(r['expected_blue'])+float(r['expected_ochre']) for r in selected],color='#56615b',ls='--',label='Source/decay ledger',lw=1.2)
    axes[0].set_ylabel('Signed mass residual / deposited (%)');axes[1].set_ylabel('Total scalar mass');axes[1].set_xlabel('Film time (seconds; model clock = 0.38 x film clock)')
    for ax in axes:
        ax.axvline(24,color='#777777',alpha=.25);ax.axvline(48,color='#777777',alpha=.25)
        ax.grid(alpha=.15);ax.legend(fontsize=8)
    fig.suptitle('Conservation is measured independently of transport; no mass rescaling')
    fig.savefig(output/'mass-balance.png',dpi=170);plt.close(fig)
