// Four successive pitch bands identify N / E / S / W. Echo delay encodes range.
export function pulseBuffer(distances, rate) {
  const band=0.7;
  const samples=new Float32Array(Math.ceil((4*band+.18)*rate));
  function strike(at,hz,level) {
    const length=Math.floor(.12*rate), start=Math.round(at*rate);
    for(let i=0;i<length;i++) {
      const t=i/rate;
      const envelope=(1-Math.exp(-t*430))*Math.exp(-t*43);
      samples[start+i]+=level*envelope*Math.sin(2*Math.PI*hz*t);
    }
  }
  distances.forEach((d,i)=>{
    const at=i*band;
    const hz=[740,620,510,410][i];
    strike(at,hz,.30);
    strike(at+.07+d*.039,hz,.23);
  });
  return samples;
}

let context,source;
export function silence() {
  if(source) { source.stop();source=null; }
}
export async function playEcho(distances) {
  silence();
  context??=new AudioContext();
  if(context.state!=='running') await context.resume();
  const samples=pulseBuffer(distances,context.sampleRate);
  const buffer=context.createBuffer(1,samples.length,context.sampleRate);
  buffer.copyToChannel(samples,0);
  source=context.createBufferSource(); source.buffer=buffer;
  source.connect(context.destination);source.start();
}
