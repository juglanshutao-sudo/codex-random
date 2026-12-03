window.captureInfo=[];
const original=AudioNode.prototype.connect;
AudioNode.prototype.connect=function(...args){
 const result=original.apply(this,args);
 if(this instanceof AudioBufferSourceNode && args[0]===this.context.destination){
   window.captureInfo.push({state:this.context.state,time:this.context.currentTime,duration:this.buffer.duration});
   if(!window.recStream){
    window.recStream=this.context.createMediaStreamDestination();
    window.recorder=new MediaRecorder(window.recStream.stream);
    window.chunks=[];window.recorder.ondataavailable=e=>window.chunks.push(e.data);
    window.recorder.start(200);
   }
   if(window.recorder.state==='recording') original.call(this,window.recStream);
 }
 return result;
};
// Used by the archival replay test to verify which exact stored voices were emitted.
const sourceStart=AudioBufferSourceNode.prototype.start;
window.playedSignatures=[];
window.voiceSignature=data=>Array.from({length:32},(_,k)=>Math.round(data[123+k*91]*1e6)).join(',');
AudioBufferSourceNode.prototype.start=function(...args){
 window.playedSignatures.push(voiceSignature(this.buffer.getChannelData(0)));
 return sourceStart.apply(this,args);
};
