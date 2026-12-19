// Optional bring-your-own OpenAI credentials. They live only in this browser and are sent with
// AI requests (never saved server-side). Default: this tab only. "Remember" keeps them on this device.
const KEY='caselab-llm';
export type LlmSettings={apiKey:string;model:string};

function read(store:Storage|undefined):LlmSettings|null{
 try{
  const raw=store?.getItem(KEY);if(!raw)return null;
  const v=JSON.parse(raw);
  return typeof v?.apiKey==='string'&&v.apiKey?{apiKey:v.apiKey,model:typeof v.model==='string'?v.model:''}:null;
 }catch{return null}
}
const session=()=>{try{return window.sessionStorage}catch{return undefined}};
const local=()=>{try{return window.localStorage}catch{return undefined}};

export function loadLlm():(LlmSettings&{remembered:boolean})|null{
 const l=read(local());if(l)return {...l,remembered:true};
 const s=read(session());return s?{...s,remembered:false}:null;
}
export function saveLlm(v:LlmSettings,remember:boolean){
 clearLlm();
 (remember?local():session())?.setItem(KEY,JSON.stringify({apiKey:v.apiKey.trim(),model:v.model.trim()}));
}
export function clearLlm(){try{session()?.removeItem(KEY);local()?.removeItem(KEY)}catch{/* storage unavailable */}}

/** Headers added to AI requests when the user chose their own key. */
export function llmHeaders():Record<string,string>{
 const s=loadLlm();if(!s)return {};
 const h:Record<string,string>={'X-LLM-Key':s.apiKey};
 if(s.model)h['X-LLM-Model']=s.model;
 return h;
}
