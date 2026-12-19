import React,{useState} from 'react';
import {KeyRound,Check} from 'lucide-react';
import {api,ApiError,Quota} from '../api/client';
import {clearLlm,loadLlm,saveLlm} from './llmSettings';

const MODELS=['gpt-4o-mini','gpt-4o','gpt-4.1','gpt-4.1-mini'];
const mask=(k:string)=>k.length>10?k.slice(0,3)+'…'+k.slice(-4):'saved';

type Props={quota:Quota|null;usingOwn:boolean;onChange:(own:boolean)=>void};

/** Lets the user generate with their own OpenAI key and model instead of CaseLab's. */
export default function LlmSettingsPanel({quota,usingOwn,onChange}:Props){
 const saved=loadLlm();
 const [apiKey,setApiKey]=useState(saved?.apiKey||''),[model,setModel]=useState(saved?.model||''),[remember,setRemember]=useState(!!saved?.remembered);
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[ok,setOk]=useState(''),[wantOwn,setWantOwn]=useState(usingOwn);
 const defaultOk=quota?.defaultAvailable!==false;
 const own=wantOwn||!defaultOk;

 function useDefault(){clearLlm();setApiKey('');setModel('');setError('');setOk('');setWantOwn(false);onChange(false)}
 async function saveAndTest(){
  setBusy(true);setError('');setOk('');
  saveLlm({apiKey,model},remember);
  try{
   const r=await api.checkLlm();
   setOk('Key verified for '+r.model+'.');onChange(true);
  }catch(e){
   clearLlm();onChange(false);
   setError(e instanceof ApiError?e.message:'Could not verify the key. Please try again.');
  }finally{setBusy(false)}
 }

 return <section className="panel ai-provider">
  <h3><KeyRound size={17}/> AI provider</h3>
  <label className="choice"><input type="radio" name="provider" checked={!own} disabled={!defaultOk} onChange={useDefault}/>
   <span><strong>Use CaseLab's AI</strong>{quota?.defaultModel&&<> ({quota.defaultModel})</>}<br/><span className="hint">{defaultOk?`Free, limited to ${quota?.limit??'a few'} generations per day.`:'Not available on this server. Add your own key.'}</span></span></label>
  <label className="choice"><input type="radio" name="provider" checked={own} onChange={()=>setWantOwn(true)}/>
   <span><strong>Use my own OpenAI API key</strong><br/><span className="hint">No daily limit; usage is billed to your OpenAI account.</span></span></label>
  {own&&<div className="fields">
   <label>OpenAI API key<input type="password" autoComplete="off" spellCheck={false} value={apiKey} onChange={e=>setApiKey(e.target.value)} placeholder="sk-…"/></label>
   <label>Model<input type="text" list="llm-models" autoComplete="off" spellCheck={false} value={model} onChange={e=>setModel(e.target.value)} placeholder={`Default: ${quota?.defaultModel||'gpt-4o-mini'}`}/></label>
   <datalist id="llm-models">{MODELS.map(m=><option key={m} value={m}/>)}</datalist>
   <label className="remember"><input type="checkbox" checked={remember} onChange={e=>setRemember(e.target.checked)}/> Remember on this device (otherwise it is forgotten when you close this tab)</label>
   <p className="hint">Your key stays in this browser. It is sent over HTTPS with each AI request so CaseLab can call OpenAI on your behalf, and it is never stored or logged on our servers.</p>
   <div className="actions">
    <button className="btn primary" disabled={busy||apiKey.trim().length<20} onClick={saveAndTest}><Check size={16}/> {busy?'Checking…':'Save & test'}</button>
    {usingOwn&&<button className="btn secondary" disabled={busy} onClick={useDefault}>Remove key</button>}
    {usingOwn&&!ok&&!error&&<span className="ok">Using your key ({mask(loadLlm()?.apiKey||'')}){loadLlm()?.model?', model '+loadLlm()?.model:''}.</span>}
    {ok&&<span className="ok">{ok}</span>}
   </div>
   {error&&<p className="error" role="alert">{error}</p>}
  </div>}
 </section>;
}
