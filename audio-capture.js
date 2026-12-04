class KenFilmPCM extends AudioWorkletProcessor{
 constructor(){super();this.enabled=false;this.buffer=new Float32Array(Math.round(sampleRate*6));this.index=0;this.port.onmessage=e=>{this.enabled=e.data==='start';this.index=0}}
 process(inputs){if(!this.enabled)return true;const channels=inputs[0];if(!channels?.length)return true;const n=channels[0].length;for(let i=0;i<n;i++){let x=0;for(const c of channels)x+=c[i]||0;this.buffer[this.index++]=x/channels.length;if(this.index===this.buffer.length){const pcm=this.buffer;this.port.postMessage({samples:pcm,rate:sampleRate},[pcm.buffer]);this.buffer=new Float32Array(Math.round(sampleRate*6));this.index=0}}return true}
}
registerProcessor('kenfilm-pcm',KenFilmPCM);