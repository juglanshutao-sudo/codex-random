(function(scope){
  let ctx, bus, timer;
  function schedule(context, target, chords) {
    const now=context.currentTime+0.035, beat=0.58;
    chords.forEach((notes,chord)=>notes.forEach((note,voice)=>{
      const tone=context.createOscillator(), env=context.createGain();
      tone.type=voice===0?'triangle':'sine';
      tone.frequency.value=440*2**((note-69)/12);
      const start=now+chord*beat;
      env.gain.setValueAtTime(0,start);
      env.gain.linearRampToValueAtTime(0.10,start+0.025);
      env.gain.exponentialRampToValueAtTime(0.008,start+0.48);
      env.gain.linearRampToValueAtTime(0,start+0.55);
      tone.connect(env);env.connect(target);tone.start(start);tone.stop(start+0.56);
      tone.onended=()=>{tone.disconnect();env.disconnect();};
    }));
    return 1000*(chords.length*beat+0.05);
  }
  function stop(){clearTimeout(timer);if(bus){bus.disconnect();bus=null;}}
  async function play(chords,done){
    stop();
    if(!ctx)ctx=new AudioContext();
    await ctx.resume();
    bus=ctx.createGain();bus.connect(ctx.destination);
    timer=setTimeout(done,schedule(ctx,bus,chords));
  }
  scope.FerryAudio={schedule,play,stop};
})(globalThis);
