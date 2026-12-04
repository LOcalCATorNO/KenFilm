import { pipeline, env } from 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1';
env.allowLocalModels=false;
env.useBrowserCache=true;
env.backends.onnx.wasm.numThreads=1;
let asrPromise, translationPromise;
const progress=(p)=>{if(p.status==='progress'||p.status==='initiate')self.postMessage({kind:'progress',file:p.file||'',progress:p.progress||0})};
function recognizer(){return asrPromise??=pipeline('automatic-speech-recognition','Xenova/whisper-tiny',{device:'wasm',dtype:'q8',progress_callback:progress}).catch(e=>{asrPromise=null;throw e})}
function translator(){return translationPromise??=pipeline('translation','Xenova/opus-mt-en-ru',{device:'wasm',dtype:'q8',progress_callback:progress}).catch(e=>{translationPromise=null;throw e})}
function resample(data,rate){if(rate===16000)return data;const ratio=rate/16000, out=new Float32Array(Math.floor(data.length/ratio));for(let i=0;i<out.length;i++){const a=Math.floor(i*ratio),b=Math.min(data.length,Math.max(a+1,Math.floor((i+1)*ratio)));let sum=0;for(let j=a;j<b;j++)sum+=data[j];out[i]=sum/(b-a)}return out}
self.onmessage=async({data:m})=>{
 try{
  if(m.kind==='warmup'){await recognizer();if(m.target==='ru'&&m.lang!=='ru')await translator();self.postMessage({kind:'ready',generation:m.generation});return}
  if(m.kind!=='audio')return;
  const audio=resample(m.samples,m.rate);let sq=0;for(const x of audio)sq+=x*x;
  if(Math.sqrt(sq/Math.max(1,audio.length))<.003){self.postMessage({kind:'result',generation:m.generation,id:m.id,cues:[]});return}
  const asr=await recognizer();
  const native=m.target==='ru'&&m.lang==='ru';
  const options={task:native?'transcribe':'translate',return_timestamps:true};
  if(m.lang==='ru'||m.lang==='en')options.language=m.lang==='ru'?'russian':'english';
  const result=await asr(audio,options),duration=audio.length/16000;
  const chunks=Array.isArray(result.chunks)?result.chunks:[];
  let cues=chunks.map(c=>({start:Math.max(0,Number(c.timestamp?.[0])||0),end:c.timestamp?.[1]==null?duration:Math.min(duration,Number(c.timestamp[1])),text:String(c.text||'').trim()})).filter(c=>c.text&&c.end>c.start);
  if(m.target==='ru'&&!native&&cues.length){const translate=await translator();for(const cue of cues){const out=await translate(cue.text,{max_new_tokens:128});cue.text=out[0]?.translation_text||''}cues=cues.filter(c=>c.text)}
  self.postMessage({kind:'result',generation:m.generation,id:m.id,cues:cues.map(c=>({start:m.start+c.start*m.speed,end:m.start+c.end*m.speed,text:c.text}))});
 }catch(e){self.postMessage({kind:'error',generation:m.generation,id:m.id,message:String(e.message||e)})}
};