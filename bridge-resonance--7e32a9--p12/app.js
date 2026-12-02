'use strict';
const $=id=>document.getElementById(id);
const initial={version:1,pitches:[196,293.66],coupling:.22,loss:.995,events:Bridge.presets};
let phrase=Bridge.validate(initial);
let result,context,source,analyser;
let generation=0;
let lastPluck=0;
const phraseTitle='Phrase waveforms';
const status=message=>{$('status').textContent=message;};
function draw(sound=result,title=phraseTitle) {
    const canvas=$('scope');
    const width=canvas.width,height=canvas.height;
    const paint=canvas.getContext('2d');
    paint.clearRect(0,0,width,height);
    for (const [index, color] of ['#e5bb74','#95d7be'].entries()) {
        const zero=height*(index===0?.25:.75);
        paint.strokeStyle='#34483d';
        paint.beginPath();
        paint.moveTo(0,zero); paint.lineTo(width,zero); paint.stroke();
        paint.strokeStyle=color;
        paint.lineWidth=1.5;
        paint.beginPath();
        const wave=sound.channels[index];
        for (let x=0;x<width;x++) {
            let lo=0,hi=0;
            const first=Math.floor(x*wave.length/width),end=Math.floor((x+1)*wave.length/width);
            for(let i=first;i<end;i++){lo=Math.min(lo,wave[i]);hi=Math.max(hi,wave[i]);}
            paint.moveTo(x,zero-height*.22*hi);
            paint.lineTo(x,zero-height*.22*lo);
        }
        paint.stroke();
        paint.fillStyle=color; paint.font='18px monospace';
        paint.fillText(index===0?'A':'B',13,zero-10);
    }
    const duration=sound.frames/sound.rate;
    $('instrument-title').textContent=title;
    $('duration').textContent=duration.toFixed(2)+' s';
    $('mid-time').textContent=(duration/2).toFixed(2)+' s';
    $('end-time').textContent=duration.toFixed(2)+' s';
}
function refresh() {
    result=Bridge.render(phrase);
    $('coupling-output').textContent=String(phrase.coupling);
    $('loss-output').textContent=String(phrase.loss);
    if(!source) draw();
}
function labelled(title,input) {
    const label=document.createElement('label');
    label.append(title,input);
    return label;
}
function editRows() {
    $('events').replaceChildren();
    phrase.events.forEach((event,i)=>{
        const row=document.createElement('div');
        row.className='event';
        const time=document.createElement('input');
        Object.assign(time,{type:'number',min:0,max:8,step:"any",value:event.time,required:true});
        time.addEventListener('change',()=>{
            if(!time.checkValidity()){status('Use an onset from 0 to 8 seconds.'); time.value=event.time; return;}
            event.time=time.valueAsNumber; refresh(); status('Onset updated.');
        });
        const string=document.createElement('select');
        for (const [j,label] of ['A','B'].entries()) string.add(new Option(label,j));
        string.value=event.string;
        string.addEventListener('change',()=>{event.string=Number(string.value); refresh();});
        const strength=document.createElement('input');
        Object.assign(strength,{type:'number',min:.05,max:1,step:"any",value:event.strength,required:true});
        strength.addEventListener('change',()=>{
            if(!strength.checkValidity()){status('Use a strength from 0.05 to 1.'); strength.value=event.strength; return;}
            event.strength=strength.valueAsNumber; refresh();
        });
        const remove=document.createElement('button');
        remove.textContent='Remove';
        remove.setAttribute('aria-label','Remove pluck '+(i+1));
        remove.addEventListener('click',()=>{phrase.events.splice(i,1); editRows(); refresh(); $('add').focus();});
        row.append(labelled('Onset (s)',time),labelled('String',string),labelled('Strength',strength),remove);
        $('events').append(row);
    });
    $('add').disabled=phrase.events.length>=48;
}
function fields() {
    $('pitch-a').value=phrase.pitches[0]; $('pitch-b').value=phrase.pitches[1];
    $('coupling').value=phrase.coupling; $('loss').value=phrase.loss; editRows(); refresh();
}
for (const [index,id] of ['pitch-a','pitch-b'].entries()) $(id).addEventListener('change',()=>{
    if(!$(id).checkValidity()){status('Use a frequency from 70 to 620 Hz.'); $(id).value=phrase.pitches[index]; return;}
    phrase.pitches[index]=$(id).valueAsNumber; refresh();
});
for (const id of ['coupling','loss']) $(id).addEventListener('input',()=>{
    phrase[id]=$(id).valueAsNumber; refresh();
});
$('add').addEventListener('click',()=>{
    phrase.events.push({time:Math.min(8,Math.max(...phrase.events.map(e=>e.time),-.25)+.25),string:0,strength:.7});
    editRows(); refresh(); $('events').lastElementChild.querySelector('input').focus();
});
function stop() {
    generation++;
    if(source){source.onended=null; source.stop(); source.disconnect(); source=null;}
    $('stop').disabled=true;
}
function restoreScope() {
    draw();
}
async function listen(sound,title=phraseTitle) {
    stop();
    const attempt=generation;
    try {
        context ??= new AudioContext();
        await context.resume();
        if(attempt!==generation) return;
        analyser ??= context.createAnalyser();
        analyser.disconnect();
        analyser.connect(context.destination);
        const buffer=context.createBuffer(2,sound.frames,sound.rate);
        sound.channels.forEach((channel,i)=>buffer.copyToChannel(channel,i));
        source=context.createBufferSource();
        source.buffer=buffer;
        source.connect(analyser);
        source.onended=()=>{
            source.disconnect();
            source=null;
            $('stop').disabled=true;
            restoreScope();
            status('Playback finished.');
        };
        source.start();
        draw(sound,title);
        $('stop').disabled=false;
        status('Playing '+(sound.frames/sound.rate).toFixed(2)+' seconds.');
    } catch (error) {
        if(attempt!==generation) return;
        stop();
        restoreScope();
        status('Audio playback unavailable. '+error.message);
    }
}
$('play').addEventListener('click',()=>listen(result));
$('stop').addEventListener('click',()=>{stop();restoreScope();status('Playback stopped.');});
function audition(index,disconnected=false) {
    lastPluck=index;
    const string=index===0?'A':'B';
    $('dry').textContent='Replay '+string+' disconnected';
    const coupling=disconnected?0:phrase.coupling;
    const sound=Bridge.render({...phrase,coupling,events:[{time:0,string:index,strength:.9}]});
    listen(sound,'String '+string+(coupling===0?' · disconnected':' · coupled'));
}
for (const [index,id] of ['pluck-a','pluck-b'].entries()) {
    $(id).addEventListener('click',()=>audition(index));
}
$('dry').addEventListener('click',()=>audition(lastPluck,true));
function save(data,type,name) {
    const url=URL.createObjectURL(new Blob([data],{type}));
    const link=document.createElement('a');
    link.href=url; link.download=name; link.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
    status('Downloaded '+name+'.');
}
$('wav').addEventListener('click',()=>save(Bridge.wav(result),'audio/wav','bridge-resonance.wav'));
$('save').addEventListener('click',()=>save(JSON.stringify(Bridge.validate(phrase),null,2)+'\n','application/json','bridge-phrase.json'));
$('open').addEventListener('change',async ()=>{
    const file=$('open').files[0];
    if(!file)return;
    try {
        if(file.size>65536) throw new Error('Use a phrase file no larger than 64 KiB.');
        const proposed=Bridge.validate(JSON.parse(await file.text()));
        stop();phrase=proposed;fields();status('Opened '+file.name+'.');
    } catch(error) {status('Could not open phrase. '+error.message);}
    finally{$('open').value='';}
});
fields();
